"""Clipboard Vault Manager & Jarvis AI Agent (Memory, Tools, Ollama + Local Fast-Path)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Iterator

import httpx
import pyperclip

from memory_store import MemoryStore
from security_service import is_sensitive_text, mask_secret
from system_service import SystemMonitor
from timer_service import TimerManager


class ClipboardManager:
    """Thread-safe clipboard history with pinning and 1-click re-copy."""

    def __init__(self, max_history: int = 20) -> None:
        self.max_history = max_history
        self.history: list[dict[str, Any]] = []
        self.last_text = ""

    def _purge_expired(self) -> None:
        now = time.time()
        expired_texts = {
            h["text"] for h in self.history if h.get("is_secret") and now >= float(h.get("expires_at", 0))
        }
        if expired_texts:
            self.history = [
                h for h in self.history if not (h.get("is_secret") and now >= float(h.get("expires_at", 0)))
            ]
            if self.last_text in expired_texts:
                self.last_text = ""

    def check_clipboard(self) -> bool:
        self._purge_expired()
        try:
            current = pyperclip.paste()
            if not current or current == self.last_text or not current.strip():
                return False
            self.last_text = current
            is_sec, sec_label = is_sensitive_text(current)
            existing_pinned = (
                False
                if is_sec
                else any(h["text"] == current and h.get("pinned", False) for h in self.history)
            )
            self.history = [h for h in self.history if h["text"] != current]
            entry = {
                "id": uuid.uuid4().hex[:8],
                "text": current,
                "preview": (
                    mask_secret(current, sec_label)
                    if is_sec
                    else current[:140] + ("..." if len(current) > 140 else "")
                ),
                "time": time.strftime("%H:%M:%S"),
                "length": len(current),
                "pinned": existing_pinned,
                "is_secret": is_sec,
                "secret_label": sec_label,
                "expires_at": time.time() + 60.0 if is_sec else 0.0,
            }
            self.history.insert(0, entry)
            self._trim()
            return True
        except Exception:
            return False

    def _trim(self) -> None:
        pinned = [h for h in self.history if h.get("pinned")]
        unpinned = [h for h in self.history if not h.get("pinned")]
        allowed_unpinned = max(0, self.max_history - len(pinned))
        self.history = pinned + unpinned[:allowed_unpinned]

    def get_history(self) -> list[dict[str, Any]]:
        self._purge_expired()
        pinned = [h for h in self.history if h.get("pinned")]
        unpinned = [h for h in self.history if not h.get("pinned")]
        return pinned + unpinned

    def copy_back(self, item_id: str) -> bool:
        for item in self.history:
            if item["id"] == item_id:
                pyperclip.copy(item["text"])
                self.last_text = item["text"]
                return True
        return False

    def toggle_pin(self, item_id: str) -> bool:
        for item in self.history:
            if item["id"] == item_id:
                item["pinned"] = not bool(item.get("pinned", False))
                return True
        return False

    def delete(self, item_id: str) -> bool:
        before = len(self.history)
        self.history = [h for h in self.history if h["id"] != item_id]
        return len(self.history) != before

    def clear_unpinned(self) -> int:
        before = len(self.history)
        self.history = [h for h in self.history if h.get("pinned")]
        return before - len(self.history)

    def set_clipboard_text(self, text: str) -> bool:
        cleaned = (text or "").strip()
        if not cleaned:
            return False
        pyperclip.copy(cleaned)
        return self.check_clipboard() or True


_EMBED_KEYWORDS = ("embed", "bge-", "nomic-embed", "mxbai-embed", "snowflake-arctic-embed")
_MODEL_PREFERENCE = ("qwen3", "gemma4", "qwen2.5", "llama3", "phi4", "mistral", "deepseek")
_THINK_TAG_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)
_PERSONA_PROMPTS: dict[str, str] = {
    "casual": "Gaya bicara: ramah, ringkas, to-the-point dalam Bahasa Indonesia.",
    "code_reviewer": "Gaya bicara: Senior Software Engineer. Fokus pada bug, performa, keamanan, dan solusi kode konkret.",
    "academic": "Gaya bicara: Metodolog Riset Akademik. Gunakan diksi ilmiah presisi, struktur analitis ketat, dan hindari basa-basi.",
    "translator": "Gaya bicara: Penerjemah profesional (ID/EN/JP). Berikan terjemahan alami beserta nuansa singkat jika relevan.",
    "brainstorm": "Gaya bicara: Partner kreatif. Ajukan sudut pandang alternatif dan opsi ide yang actionable.",
}


def _strip_think_tags(text: str) -> str:
    cleaned = _THINK_TAG_RE.sub("", text or "")
    if "</think>" in cleaned.lower():
        idx = cleaned.lower().rfind("</think>")
        cleaned = cleaned[idx + len("</think>") :]
    return cleaned.strip()


class JarvisAgent:
    """Local desktop Jarvis powered by Ollama tool-calling + deterministic local fallback."""

    def __init__(
        self,
        memory: MemoryStore,
        system_mon: SystemMonitor,
        timers: TimerManager,
        media_control_cb: Callable[[str], dict[str, Any]] | None = None,
        clipboard_mgr: ClipboardManager | None = None,
        media_summary_cb: Callable[[], dict[str, Any]] | None = None,
        todo_svc: Any | None = None,
        rag_svc: Any | None = None,
        settings_svc: Any | None = None,
        hardware_svc: Any | None = None,
        ollama_url: str = "http://127.0.0.1:11434",
        model: str = "qwen3:8b",
    ) -> None:
        self.memory = memory
        self.system_mon = system_mon
        self.timers = timers
        self.media_control_cb = media_control_cb
        self.clipboard_mgr = clipboard_mgr
        self.media_summary_cb = media_summary_cb
        self.todo_svc = todo_svc
        self.rag_svc = rag_svc
        self.settings_svc = settings_svc
        self.hardware_svc = hardware_svc
        self.ollama_url = ollama_url.rstrip("/")
        self.model = model
        self._status_cache: tuple[float, dict[str, Any]] | None = None

    def build_briefing(self) -> dict[str, Any]:
        """Generate a deterministic local Morning Briefing or Evening Recap summary."""
        hour = time.localtime().tm_hour
        is_morning = hour < 16
        heading = "Morning Briefing" if is_morning else "Evening Recap"
        lines: list[str] = [f"=== {heading} ==="]

        if self.todo_svc is not None:
            todos = self.todo_svc.list_items()
            pending = [t for t in todos if not t.get("done")]
            done = [t for t in todos if t.get("done")]
            if is_morning:
                lines.append(f"- To-Do belum selesai: {len(pending)}")
                for t in pending[:3]:
                    lines.append(f"  • {t['text']}")
            else:
                lines.append(f"- Progres tugas hari ini: {len(done)}/{len(todos)} selesai")

        if self.hardware_svc is not None:
            disks = self.hardware_svc.get_disk_usage()
            disk_str = " | ".join(f"{d['drive']}: {d['free_gb']} GB bebas" for d in disks)
            if disk_str:
                lines.append(f"- Penyimpanan: {disk_str}")
            bat = self.hardware_svc.get_battery_status()
            if bat.get("available"):
                lines.append(
                    f"- Baterai: {bat['percent']}% ({'Charging' if bat['plugged'] else 'Battery'})"
                )

        if self.settings_svc is not None:
            city = self.settings_svc.get_all().get("weather_city", "Jakarta")
            w = self.settings_svc.get_weather_summary(city)
            if w.get("ok"):
                lines.append(f"- Cuaca {w['city']}: {w['label']} ({w['desc']})")

        return {"ok": True, "kind": "morning" if is_morning else "evening", "summary": "\n".join(lines)}

    def _build_live_context(self) -> dict[str, Any]:
        active_window = {"app_name": "", "title": ""}
        if hasattr(self.system_mon, "get_active_window_info"):
            try:
                active_window = self.system_mon.get_active_window_info()
            except Exception:
                active_window = {"app_name": "", "title": ""}

        clipboard_preview = ""
        if self.clipboard_mgr is not None:
            for item in self.clipboard_mgr.get_history():
                if not item.get("is_secret"):
                    clipboard_preview = str(item.get("text") or "")[:480]
                    break

        media = {"active": False, "title": "", "artist": "", "is_playing": False}
        if self.media_summary_cb is not None:
            try:
                media = self.media_summary_cb()
            except Exception:
                pass

        return {
            "active_window": active_window,
            "clipboard_preview": clipboard_preview,
            "media": media,
        }

    def _run_routine(self, routine: str) -> dict[str, Any]:
        key = (routine or "").strip().lower()
        actions: list[dict[str, Any]] = []
        if key == "focus":
            t = self.timers.start_timer("Mode Fokus", 25 * 60)
            actions.append({"tool": "set_timer", "result": t})
            vol = self.system_mon.set_volume(level=25)
            actions.append({"tool": "set_volume", "result": vol})
            return {
                "ok": True,
                "routine": "focus",
                "summary": "Mode Fokus aktif: timer 25 menit dimulai dan volume diturunkan ke 25%.",
                "actions": actions,
            }
        if key == "chill":
            cancelled = self.timers.cancel_all()
            actions.append({"tool": "cancel_timer", "result": {"cancelled": cancelled}})
            vol = self.system_mon.set_volume(level=65, mute=False)
            actions.append({"tool": "set_volume", "result": vol})
            if self.media_control_cb is not None:
                mres = self.media_control_cb("play")
                actions.append({"tool": "media_control", "result": mres})
            return {
                "ok": True,
                "routine": "chill",
                "summary": "Mode Santai aktif: timer dibatalkan, volume 65%, dan musik diputar.",
                "actions": actions,
            }
        if key == "meeting":
            vol = self.system_mon.set_volume(mute=True)
            actions.append({"tool": "set_volume", "result": vol})
            if self.media_control_cb is not None:
                mres = self.media_control_cb("pause")
                actions.append({"tool": "media_control", "result": mres})
            return {
                "ok": True,
                "routine": "meeting",
                "summary": "Mode Meeting aktif: audio di-mute dan musik dijeda.",
                "actions": actions,
            }
        return {"ok": False, "error": f"Rutinitas tidak dikenal: {routine}", "actions": actions}

    def _pick_best_model(self, models: list[str]) -> str | None:
        chat_models = [
            m for m in models if not any(kw in m.lower() for kw in _EMBED_KEYWORDS)
        ]
        if not chat_models:
            return None

        if self.model in chat_models:
            return self.model
        if ":" not in self.model and f"{self.model}:latest" in chat_models:
            return f"{self.model}:latest"

        for pref in _MODEL_PREFERENCE:
            for candidate in chat_models:
                if pref in candidate.lower():
                    return candidate
        return chat_models[0]

    def ollama_status(self, force: bool = False) -> dict[str, Any]:
        now = time.monotonic()
        if not force and self._status_cache is not None:
            cached_at, cached_val = self._status_cache
            if now - cached_at < 5.0:
                return cached_val

        try:
            with httpx.Client(base_url=self.ollama_url, timeout=3.5) as client:
                resp = client.get("/api/tags")
            if resp.status_code == 200:
                models = [
                    str(m["name"])
                    for m in resp.json().get("models", [])
                    if m.get("name")
                ]
                best = self._pick_best_model(models)
                if best:
                    self.model = best
                status = {
                    "online": True,
                    "active_model": best or "",
                    "models": models,
                }
                self._status_cache = (now, status)
                return status
        except Exception:
            pass

        status = {"online": False, "active_model": "", "models": []}
        self._status_cache = (now, status)
        return status

    def _try_start_ollama(self) -> bool:
        """Start local ollama.exe serve silently if installed on Windows."""
        candidates = [
            Path(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe")),
            Path(r"C:\Program Files\Ollama\ollama.exe"),
        ]
        exe_path = next((str(p) for p in candidates if p.exists()), None) or shutil.which("ollama")
        if not exe_path:
            return False

        env = os.environ.copy()
        if not env.get("OLLAMA_MODELS"):
            d_models = Path(r"D:\AI-Storage\ollama-models")
            if d_models.exists():
                env["OLLAMA_MODELS"] = str(d_models)

        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            subprocess.Popen(
                [exe_path, "serve"],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags,
            )
        except OSError:
            return False

        deadline = time.monotonic() + 3.5
        while time.monotonic() < deadline:
            time.sleep(0.35)
            if self.ollama_status(force=True)["online"]:
                return True
        return False

    def _tool_schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "memory_save",
                    "description": "Simpan fakta, profil user, atau catatan ke memori persisten.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "category": {
                                "type": "string",
                                "enum": ["user_profile", "preference", "project", "fact", "note"],
                            },
                            "content": {"type": "string"},
                            "tags": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["category", "content"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "memory_search",
                    "description": "Cari catatan memori jangka panjang.",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "set_timer",
                    "description": "Mulai countdown timer atau Pomodoro yang tampil di Dynamic Island.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "label": {"type": "string"},
                            "seconds": {"type": "integer"},
                        },
                        "required": ["label", "seconds"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "cancel_timer",
                    "description": "Batalkan semua timer aktif atau satu timer berdasarkan ID.",
                    "parameters": {
                        "type": "object",
                        "properties": {"timer_id": {"type": "string"}},
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "open_app",
                    "description": "Buka aplikasi Windows (spotify, notepad, calc, explorer, chrome, edge, code, blender, resolve, discord).",
                    "parameters": {
                        "type": "object",
                        "properties": {"app_name": {"type": "string"}},
                        "required": ["app_name"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "set_volume",
                    "description": "Atur volume master Windows (0-100) atau toggle mute.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "level": {"type": "integer"},
                            "mute_toggle": {"type": "boolean"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "media_control",
                    "description": "Kontrol pemutar musik Windows (play_pause, next, prev).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "action": {"type": "string", "enum": ["play_pause", "next", "prev"]}
                        },
                        "required": ["action"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_system_status",
                    "description": "Ambil status CPU, RAM, suhu GPU RTX 3050, dan kecepatan internet saat ini.",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_desktop_context",
                    "description": "Baca jendela aplikasi aktif, isi clipboard terbaru, dan lagu yang sedang diputar.",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "run_routine",
                    "description": "Jalankan rutinitas multi-aksi: focus (timer 25m + volume 25%), chill (volume 65% + play musik), meeting (mute + pause musik).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "routine": {"type": "string", "enum": ["focus", "chill", "meeting"]}
                        },
                        "required": ["routine"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "todo_add",
                    "description": "Tambahkan item baru ke daftar tugas (To-Do) harian.",
                    "parameters": {
                        "type": "object",
                        "properties": {"text": {"type": "string"}},
                        "required": ["text"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "todo_list",
                    "description": "Lihat semua daftar tugas (To-Do) aktif dan selesai.",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "todo_complete",
                    "description": "Tandai tugas To-Do selesai berdasarkan potongan teks judul tugas.",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "rag_search",
                    "description": "Cari isi dokumen PDF/Markdown/Teks lokal yang sudah diindeks pengguna.",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                },
            },
        ]

    def _execute_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "memory_save":
            rec = self.memory.save_memory(
                category=str(args.get("category", "note")),
                content=str(args.get("content", "")),
                tags=args.get("tags") or [],
            )
            return {"ok": True, "saved": rec}
        if name == "memory_search":
            hits = self.memory.search_memories(str(args.get("query", "")), limit=6)
            return {"ok": True, "results": hits}
        if name == "set_timer":
            t = self.timers.start_timer(
                label=str(args.get("label", "Timer")),
                seconds=int(args.get("seconds", 60)),
            )
            return {"ok": True, "timer": t}
        if name == "cancel_timer":
            tid = args.get("timer_id")
            if tid:
                return {"ok": self.timers.cancel_timer(str(tid))}
            return {"ok": True, "cancelled": self.timers.cancel_all()}
        if name == "open_app":
            return self.system_mon.open_app(str(args.get("app_name", "")))
        if name == "set_volume":
            return self.system_mon.set_volume(
                level=args.get("level"),
                mute_toggle=bool(args.get("mute_toggle", False)),
            )
        if name == "media_control":
            if self.media_control_cb is None:
                return {"ok": False, "error": "Media controller belum terpasang."}
            return self.media_control_cb(str(args.get("action", "play_pause")))
        if name == "get_system_status":
            return {"ok": True, "metrics": self.system_mon.get_metrics()}
        if name == "get_desktop_context":
            return {"ok": True, "context": self._build_live_context()}
        if name == "run_routine":
            return self._run_routine(str(args.get("routine", "")))
        if name == "todo_add":
            if self.todo_svc is None:
                return {"ok": False, "error": "To-Do service belum aktif."}
            try:
                return {"ok": True, "item": self.todo_svc.add_item(str(args.get("text", "")))}
            except ValueError as exc:
                return {"ok": False, "error": str(exc)}
        if name == "todo_list":
            if self.todo_svc is None:
                return {"ok": False, "error": "To-Do service belum aktif."}
            return {"ok": True, "items": self.todo_svc.list_items()}
        if name == "todo_complete":
            if self.todo_svc is None:
                return {"ok": False, "error": "To-Do service belum aktif."}
            item = self.todo_svc.complete_by_query(str(args.get("query", "")))
            if not item:
                return {"ok": False, "error": "Tugas tidak ditemukan."}
            return {"ok": True, "item": item}
        if name == "rag_search":
            if self.rag_svc is None:
                return {"ok": False, "error": "RAG dokumen lokal belum aktif."}
            hits = self.rag_svc.search(str(args.get("query", "")), limit=4)
            return {"ok": True, "results": hits}
        return {"ok": False, "error": f"Unknown tool: {name}"}

    def _try_local_command(self, prompt: str) -> dict[str, Any] | None:
        """Deterministic instant local commands that work with or without Ollama."""
        text = prompt.strip()
        low = text.lower()

        # 1. Pomodoro / Timer
        if re.search(r"\b(pomodoro|fokus 25)\b", low):
            t = self.timers.start_timer("Pomodoro", 25 * 60)
            return {
                "answer": f"Timer Pomodoro 25 menit dimulai (tampil di kapsul atas).",
                "actions": [{"tool": "set_timer", "result": t}],
                "mode": "local_fastpath",
            }

        timer_match = re.search(
            r"(?:set\s+)?timer\s+(\d+)\s*(detik|dtk|sec|s|menit|mnt|min|m|jam|hr|h)\b(?:\s+(.+))?",
            low,
        )
        if timer_match:
            qty = int(timer_match.group(1))
            unit = timer_match.group(2)
            label = (timer_match.group(3) or "Timer").strip()
            mult = 1
            if unit.startswith(("m",)):
                mult = 60
            elif unit.startswith(("j", "h")):
                mult = 3600
            t = self.timers.start_timer(label, qty * mult)
            return {
                "answer": f"Timer '{t['label']}' selama {qty} {unit} aktif di Dynamic Island.",
                "actions": [{"tool": "set_timer", "result": t}],
                "mode": "local_fastpath",
            }

        if re.search(r"\b(batalkan|cancel|stop|hapus)\s+timer\b", low):
            cnt = self.timers.cancel_all()
            return {
                "answer": f"{cnt} timer aktif dibatalkan." if cnt else "Tidak ada timer aktif.",
                "actions": [{"tool": "cancel_timer", "result": {"cancelled": cnt}}],
                "mode": "local_fastpath",
            }

        # 2. Volume
        if low in ("mute", "bisukan", "mute suara"):
            res = self.system_mon.set_volume(mute=True)
            return {
                "answer": "Suara Windows di-mute." if res.get("ok") else f"Gagal mute: {res.get('error')}",
                "actions": [{"tool": "set_volume", "result": res}],
                "mode": "local_fastpath",
            }
        if low in ("unmute", "nyalakan suara"):
            res = self.system_mon.set_volume(mute=False)
            return {
                "answer": f"Suara aktif kembali ({res.get('level', 0)}%).",
                "actions": [{"tool": "set_volume", "result": res}],
                "mode": "local_fastpath",
            }
        vol_match = re.search(r"\b(?:volume|vol|suara)\s+(?:ke\s+)?(\d{1,3})%?\b", low)
        if vol_match:
            lvl = max(0, min(100, int(vol_match.group(1))))
            res = self.system_mon.set_volume(level=lvl)
            return {
                "answer": f"Volume Windows diatur ke {res.get('level', lvl)}%.",
                "actions": [{"tool": "set_volume", "result": res}],
                "mode": "local_fastpath",
            }

        # 3. Media control
        if low in ("play", "pause", "play/pause", "lanjut lagu", "jeda lagu", "stop lagu"):
            res = self._execute_tool("media_control", {"action": "play_pause"})
            return {
                "answer": "Playback di-toggle." if res.get("ok") else res.get("error", "Gagal kontrol media."),
                "actions": [{"tool": "media_control", "result": res}],
                "mode": "local_fastpath",
            }
        if low in ("next", "next lagu", "lagu berikutnya", "skip"):
            res = self._execute_tool("media_control", {"action": "next"})
            return {
                "answer": "Pindah ke lagu berikutnya." if res.get("ok") else res.get("error", "Gagal next."),
                "actions": [{"tool": "media_control", "result": res}],
                "mode": "local_fastpath",
            }
        if low in ("prev", "previous", "lagu sebelumnya"):
            res = self._execute_tool("media_control", {"action": "prev"})
            return {
                "answer": "Kembali ke lagu sebelumnya." if res.get("ok") else res.get("error", "Gagal prev."),
                "actions": [{"tool": "media_control", "result": res}],
                "mode": "local_fastpath",
            }

        # 4. Open App
        open_match = re.match(r"^(?:buka|open|jalankan)\s+([a-z0-9\s._-]+)$", low)
        if open_match:
            target = open_match.group(1).strip()
            res = self.system_mon.open_app(target)
            msg = (
                f"Membuka {res['app']}."
                if res.get("ok")
                else res.get("error", f"Tidak bisa membuka {target}.")
            )
            return {
                "answer": msg,
                "actions": [{"tool": "open_app", "result": res}],
                "mode": "local_fastpath",
            }

        # 5. Memory save & search
        save_match = re.match(r"^(?:ingat|catat|simpan memori)[:\s]+(.+)$", text, re.IGNORECASE)
        if save_match:
            note_body = save_match.group(1).strip()
            rec = self.memory.save_memory("note", note_body, ["jarvis"])
            return {
                "answer": f"Tersimpan ke MEMORY.md [id:{rec['id']}]: {rec['content']}",
                "actions": [{"tool": "memory_save", "result": rec}],
                "mode": "local_fastpath",
            }

        search_match = re.match(r"^(?:cari memori|ingat apa tentang|memory)[:\s]+(.+)$", text, re.IGNORECASE)
        if search_match:
            q = search_match.group(1).strip()
            hits = self.memory.search_memories(q, limit=5)
            if not hits:
                return {
                    "answer": f"Belum ada memori yang cocok dengan '{q}'.",
                    "actions": [{"tool": "memory_search", "result": []}],
                    "mode": "local_fastpath",
                }
            lines = "\n".join(f"- [id:{h['id']}] ({h['category']}) {h['content']}" for h in hits)
            return {
                "answer": f"Hasil memori untuk '{q}':\n{lines}",
                "actions": [{"tool": "memory_search", "result": hits}],
                "mode": "local_fastpath",
            }

        # 6. Routines (multi-action) & Clipboard preview
        if low in ("mode fokus", "focus mode", "aktifin mode fokus", "aktifkan mode fokus"):
            r = self._run_routine("focus")
            return {"answer": r["summary"], "actions": r["actions"], "mode": "local_fastpath"}

        if low in ("mode santai", "chill mode", "mode musik", "aktifin mode santai"):
            r = self._run_routine("chill")
            return {"answer": r["summary"], "actions": r["actions"], "mode": "local_fastpath"}

        if low in ("mode meeting", "mode rapat", "aktifin mode meeting"):
            r = self._run_routine("meeting")
            return {"answer": r["summary"], "actions": r["actions"], "mode": "local_fastpath"}

        if low in ("cek clipboard", "isi clipboard", "baca clipboard"):
            hist = self.clipboard_mgr.get_history() if self.clipboard_mgr is not None else []
            if not hist:
                return {
                    "answer": "Clipboard vault masih kosong.",
                    "actions": [{"tool": "get_desktop_context", "result": {"clipboard_preview": ""}}],
                    "mode": "local_fastpath",
                }
            latest = str(hist[0].get("text") or "").strip()
            snippet = latest[:400] + ("..." if len(latest) > 400 else "")
            return {
                "answer": f"Isi clipboard terbaru ({len(latest)} karakter):\n{snippet}",
                "actions": [{"tool": "get_desktop_context", "result": {"clipboard_preview": snippet}}],
                "mode": "local_fastpath",
            }

        # 7. Quick To-Do List local commands
        if self.todo_svc is not None:
            add_todo = re.match(r"^(?:tambah|buat)\s+(?:tugas|todo)[:\s]+(.+)$", text, re.IGNORECASE)
            if add_todo:
                try:
                    item = self.todo_svc.add_item(add_todo.group(1))
                    return {
                        "answer": f"Tugas ditambahkan: {item['text']}",
                        "actions": [{"tool": "todo_add", "result": item}],
                        "mode": "local_fastpath",
                    }
                except ValueError as exc:
                    return {"answer": str(exc), "actions": [], "mode": "local_fastpath"}

            done_todo = re.match(
                r"^(?:selesaikan|selesai|centang|ceklist)\s+(?:tugas|todo)[:\s]+(.+)$",
                text,
                re.IGNORECASE,
            )
            if done_todo:
                item = self.todo_svc.complete_by_query(done_todo.group(1))
                if item:
                    return {
                        "answer": f"Tugas selesai ✓: {item['text']}",
                        "actions": [{"tool": "todo_complete", "result": item}],
                        "mode": "local_fastpath",
                    }
                return {
                    "answer": f"Tidak ada tugas aktif yang cocok dengan '{done_todo.group(1).strip()}'.",
                    "actions": [],
                    "mode": "local_fastpath",
                }

            if re.match(r"^(?:daftar|lihat|list|cek)\s+(?:tugas|todo)s?$", low):
                items = self.todo_svc.list_items()
                if not items:
                    return {
                        "answer": "Daftar tugas masih kosong.",
                        "actions": [{"tool": "todo_list", "result": []}],
                        "mode": "local_fastpath",
                    }
                lines = "\n".join(
                    f"- [{'x' if it.get('done') else ' '}] {it['text']}" for it in items[:15]
                )
                return {
                    "answer": f"Daftar tugas ({len(items)}):\n{lines}",
                    "actions": [{"tool": "todo_list", "result": items}],
                    "mode": "local_fastpath",
                }

        # 8. Briefing / Recap fast-path
        if low in ("briefing", "morning briefing", "rekap", "evening recap"):
            b = self.build_briefing()
            return {"answer": b["summary"], "actions": [{"tool": "briefing", "result": b}], "mode": "local_fastpath"}

        # 9. System status quick check
        if low in ("status", "status pc", "suhu", "suhu gpu", "cek sistem"):
            m = self.system_mon.get_metrics()
            gpu = m["gpu"]
            ans = (
                f"CPU {m['cpu']['usage']}% | RAM {m['ram']['used_gb']}/{m['ram']['total_gb']} GB ({m['ram']['usage']}%) | "
                f"GPU {gpu['temp']}°C ({gpu['usage']}%, VRAM {gpu['mem_used_mb']}/{gpu['mem_total_mb']} MB) | "
                f"Net ↓{m['network']['down_kbps']} KB/s ↑{m['network']['up_kbps']} KB/s"
            )
            return {
                "answer": ans,
                "actions": [{"tool": "get_system_status", "result": m}],
                "mode": "local_fastpath",
            }

        return None

    def _build_messages(self, cleaned: str, context: str = "") -> list[dict[str, Any]]:
        memory_ctx = self.memory.build_context(max_chars=2400)
        live_ctx = self._build_live_context()
        win = live_ctx.get("active_window") or {}
        media = live_ctx.get("media") or {}
        clip_snip = str(live_ctx.get("clipboard_preview") or "")[:360]
        live_lines = [
            f"- Jendela aktif: {win.get('app_name') or '-'} | {win.get('title') or '-'}",
            f"- Musik: {media.get('title') or '-'} ({media.get('artist') or '-'}) [{'Playing' if media.get('is_playing') else 'Stopped'}]",
            f"- Clipboard terbaru: {clip_snip if clip_snip else '(kosong)'}",
        ]
        persona_key = "casual"
        if self.settings_svc is not None:
            persona_key = str(self.settings_svc.get_all().get("persona") or "casual")
        persona_line = _PERSONA_PROMPTS.get(persona_key, _PERSONA_PROMPTS["casual"])

        rag_block = ""
        if self.rag_svc is not None:
            try:
                rag_hits = self.rag_svc.search(cleaned, limit=2)
                if rag_hits:
                    rag_lines = [f"- [{h['filename']}] {h['snippet'][:280]}" for h in rag_hits]
                    rag_block = "\n\n## Kutipan Dokumen Lokal (RAG)\n" + "\n".join(rag_lines)
            except Exception:
                rag_block = ""

        system_prompt = (
            "Kamu adalah Jarvis, asisten AI desktop lokal di Windows (Cyber Island).\n"
            f"{persona_line}\n"
            "Gunakan tool yang tersedia jika user meminta simpan/cari memori, set timer, "
            "buka aplikasi, atur volume, kontrol lagu, cek status hardware, baca konteks desktop, "
            "cari dokumen lokal RAG, kelola tugas to-do, atau jalankan rutinitas focus/chill/meeting.\n\n"
            "## Konteks Desktop Saat Ini\n"
            + "\n".join(live_lines)
            + f"\n\n## Memori Persisten (USER.md & MEMORY.md)\n{memory_ctx}{rag_block}"
        )
        user_msg = f"Konteks tambahan:\n{context}\n\nPermintaan: {cleaned}" if context else cleaned
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ]

    def _resolve_active_model_or_error(self) -> tuple[str | None, dict[str, Any] | None]:
        status = self.ollama_status(force=True)
        if not status["online"]:
            self._try_start_ollama()
            status = self.ollama_status(force=True)
        if not status["online"]:
            offline_msg = (
                f"Ollama belum aktif di {self.ollama_url}. "
                "Perintah cepat tetap jalan offline: `timer 5 menit`, `pomodoro`, "
                "`volume 50`, `mute`, `buka spotify`, `ingat ...`, `status pc`."
            )
            return None, {"answer": offline_msg, "actions": [], "mode": "offline", "model": ""}

        active_model = status["active_model"]
        if not active_model:
            no_model_msg = (
                "Ollama aktif, tapi belum ada model terpasang. "
                "Jalankan di PowerShell: `ollama pull qwen3:4b`"
            )
            return None, {"answer": no_model_msg, "actions": [], "mode": "offline", "model": ""}
        return active_model, None

    def _run_tool_calls_list(
        self, tool_calls: list[dict[str, Any]], messages: list[dict[str, Any]], actions: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        executed: list[dict[str, Any]] = []
        for tc in tool_calls:
            fn = tc.get("function") or {}
            tname = str(fn.get("name") or "")
            raw_args = fn.get("arguments") or {}
            if isinstance(raw_args, str):
                try:
                    args_dict = json.loads(raw_args) if raw_args.strip() else {}
                except json.JSONDecodeError:
                    args_dict = {}
            else:
                args_dict = dict(raw_args)
            res = self._execute_tool(tname, args_dict)
            act = {"tool": tname, "result": res}
            actions.append(act)
            executed.append(act)
            messages.append(
                {
                    "role": "tool",
                    "tool_name": tname,
                    "content": json.dumps(res, ensure_ascii=False),
                }
            )
        return executed

    def ask(self, prompt: str, context: str = "") -> dict[str, Any]:
        cleaned = (prompt or "").strip()
        if not cleaned:
            return {"answer": "Tulis atau ucapkan perintah terlebih dahulu.", "actions": [], "mode": "offline"}

        self.memory.append_chat("user", cleaned)

        fast = self._try_local_command(cleaned)
        if fast is not None:
            self.memory.append_chat("assistant", fast["answer"])
            return fast

        active_model, err_payload = self._resolve_active_model_or_error()
        if err_payload is not None or active_model is None:
            return err_payload or {"answer": "Ollama offline.", "actions": [], "mode": "offline", "model": ""}

        messages = self._build_messages(cleaned, context)
        actions: list[dict[str, Any]] = []
        tools: list[dict[str, Any]] | None = self._tool_schemas()
        use_think_flag = True
        timeout = httpx.Timeout(connect=5.0, read=120.0, write=15.0, pool=10.0)

        try:
            with httpx.Client(base_url=self.ollama_url, timeout=timeout) as client:
                for _ in range(4):
                    payload: dict[str, Any] = {
                        "model": active_model,
                        "messages": messages,
                        "stream": False,
                        "keep_alive": "15m",
                        "options": {"num_ctx": 4096, "temperature": 0.6},
                    }
                    if use_think_flag:
                        payload["think"] = False
                    if tools:
                        payload["tools"] = tools

                    resp = client.post("/api/chat", json=payload)
                    if resp.status_code == 400 and use_think_flag and "think" in resp.text.lower():
                        use_think_flag = False
                        payload.pop("think", None)
                        resp = client.post("/api/chat", json=payload)
                    if resp.status_code == 400 and tools and "tool" in resp.text.lower():
                        tools = None
                        payload.pop("tools", None)
                        resp = client.post("/api/chat", json=payload)

                    if resp.status_code >= 400:
                        return {
                            "answer": f"Ollama HTTP {resp.status_code}: {resp.text[:200]}",
                            "actions": actions,
                            "mode": "offline",
                            "model": active_model,
                        }
                    msg = resp.json().get("message") or {}
                    tool_calls = msg.get("tool_calls") or []
                    content = _strip_think_tags(str(msg.get("content") or ""))

                    if tool_calls:
                        messages.append(
                            {"role": "assistant", "content": content, "tool_calls": tool_calls}
                        )
                        self._run_tool_calls_list(tool_calls, messages, actions)
                        continue

                    final_answer = content or "Selesai."
                    self.memory.append_chat("assistant", final_answer)
                    return {
                        "answer": final_answer,
                        "actions": actions,
                        "mode": "ollama",
                        "model": active_model,
                    }
        except httpx.TimeoutException:
            return {
                "answer": f"Model {active_model} melebihi batas waktu respons (120s). Coba kirim pesan lebih singkat.",
                "actions": actions,
                "mode": "timeout",
                "model": active_model,
            }
        except (httpx.ConnectError, httpx.NetworkError):
            offline_msg = (
                f"Ollama belum aktif di {self.ollama_url}. "
                "Perintah cepat tetap jalan offline: `timer 5 menit`, `pomodoro`, "
                "`volume 50`, `mute`, `buka spotify`, `ingat ...`, `status pc`."
            )
            return {"answer": offline_msg, "actions": actions, "mode": "offline", "model": ""}

        return {
            "answer": "Batas iterasi tool tercapai.",
            "actions": actions,
            "mode": "ollama",
            "model": active_model,
        }

    def ask_stream(self, prompt: str, context: str = "") -> Iterator[dict[str, Any]]:
        """Stream Jarvis tokens & tool events incrementally as structured event dicts."""
        cleaned = (prompt or "").strip()
        if not cleaned:
            yield {"type": "done", "answer": "Tulis atau ucapkan perintah terlebih dahulu.", "actions": [], "mode": "offline"}
            return

        self.memory.append_chat("user", cleaned)

        fast = self._try_local_command(cleaned)
        if fast is not None:
            self.memory.append_chat("assistant", fast["answer"])
            yield {"type": "done", **fast}
            return

        active_model, err_payload = self._resolve_active_model_or_error()
        if err_payload is not None or active_model is None:
            yield {"type": "done", **(err_payload or {"answer": "Ollama offline.", "actions": [], "mode": "offline", "model": ""})}
            return

        messages = self._build_messages(cleaned, context)
        actions: list[dict[str, Any]] = []
        tools: list[dict[str, Any]] | None = self._tool_schemas()
        use_think_flag = True
        timeout = httpx.Timeout(connect=5.0, read=120.0, write=15.0, pool=10.0)

        try:
            with httpx.Client(base_url=self.ollama_url, timeout=timeout) as client:
                for _ in range(4):
                    payload: dict[str, Any] = {
                        "model": active_model,
                        "messages": messages,
                        "stream": True,
                        "keep_alive": "15m",
                        "options": {"num_ctx": 4096, "temperature": 0.6},
                    }
                    if use_think_flag:
                        payload["think"] = False
                    if tools:
                        payload["tools"] = tools

                    round_raw: list[str] = []
                    round_tools: list[dict[str, Any]] = []
                    pending = ""
                    in_think = False

                    while True:
                        should_retry = False
                        with client.stream("POST", "/api/chat", json=payload) as resp:
                            if resp.status_code == 400:
                                err_body = resp.read().decode("utf-8", errors="replace")
                                if use_think_flag and "think" in err_body.lower():
                                    use_think_flag = False
                                    payload.pop("think", None)
                                    should_retry = True
                                elif tools and "tool" in err_body.lower():
                                    tools = None
                                    payload.pop("tools", None)
                                    should_retry = True
                                else:
                                    yield {
                                        "type": "done",
                                        "answer": f"Ollama HTTP {resp.status_code}: {err_body[:200]}",
                                        "actions": actions,
                                        "mode": "offline",
                                        "model": active_model,
                                    }
                                    return
                            elif resp.status_code >= 400:
                                err_body = resp.read().decode("utf-8", errors="replace")
                                yield {
                                    "type": "done",
                                    "answer": f"Ollama HTTP {resp.status_code}: {err_body[:200]}",
                                    "actions": actions,
                                    "mode": "offline",
                                    "model": active_model,
                                }
                                return
                            else:
                                for line in resp.iter_lines():
                                    if not line:
                                        continue
                                    try:
                                        chunk = json.loads(line)
                                    except json.JSONDecodeError:
                                        continue
                                    msg = chunk.get("message") or {}
                                    if msg.get("tool_calls"):
                                        round_tools.extend(msg["tool_calls"])
                                    delta = str(msg.get("content") or "")
                                    if delta:
                                        round_raw.append(delta)
                                        pending += delta
                                        while pending:
                                            low_p = pending.lower()
                                            if in_think:
                                                end_idx = low_p.find("</think>")
                                                if end_idx >= 0:
                                                    pending = pending[end_idx + 8 :]
                                                    in_think = False
                                                    continue
                                                pending = pending[-8:] if len(pending) > 8 else pending
                                                break
                                            start_idx = low_p.find("<think>")
                                            if start_idx >= 0:
                                                if start_idx > 0:
                                                    yield {"type": "token", "text": pending[:start_idx]}
                                                pending = pending[start_idx + 7 :]
                                                in_think = True
                                                continue
                                            # Keep potential partial "<think>" suffix buffered cleanly
                                            lt_idx = low_p.rfind("<")
                                            if lt_idx >= 0 and "<think>".startswith(low_p[lt_idx:]):
                                                if lt_idx > 0:
                                                    yield {"type": "token", "text": pending[:lt_idx]}
                                                    pending = pending[lt_idx:]
                                                break
                                            yield {"type": "token", "text": pending}
                                            pending = ""
                                    if chunk.get("done") and pending and not in_think:
                                        yield {"type": "token", "text": pending}
                                        pending = ""
                        if not should_retry:
                            break

                    full_content = _strip_think_tags("".join(round_raw))
                    if round_tools:
                        messages.append(
                            {"role": "assistant", "content": full_content, "tool_calls": round_tools}
                        )
                        executed = self._run_tool_calls_list(round_tools, messages, actions)
                        for act in executed:
                            yield {"type": "tool", "tool": act["tool"], "result": act["result"]}
                        continue

                    final_answer = full_content or "Selesai."
                    self.memory.append_chat("assistant", final_answer)
                    yield {
                        "type": "done",
                        "answer": final_answer,
                        "actions": actions,
                        "mode": "ollama",
                        "model": active_model,
                    }
                    return
        except httpx.TimeoutException:
            yield {
                "type": "done",
                "answer": f"Model {active_model} melebihi batas waktu respons (120s).",
                "actions": actions,
                "mode": "timeout",
                "model": active_model,
            }
            return
        except (httpx.ConnectError, httpx.NetworkError):
            offline_msg = (
                f"Ollama belum aktif di {self.ollama_url}. "
                "Perintah cepat tetap jalan offline: `timer 5 menit`, `pomodoro`, "
                "`volume 50`, `mute`, `buka spotify`, `ingat ...`, `status pc`."
            )
            yield {"type": "done", "answer": offline_msg, "actions": actions, "mode": "offline", "model": ""}
            return

        yield {
            "type": "done",
            "answer": "Batas iterasi tool tercapai.",
            "actions": actions,
            "mode": "ollama",
            "model": active_model,
        }
