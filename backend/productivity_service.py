"""Fase 5 Productivity Services: Omni-Search, DropZone Actions, Spatial Window Orchestrator,
Focus Analytics & Wellbeing, and Local Wi-Fi/LAN Cross-Device Bridge."""

from __future__ import annotations

import ast
import base64
import html
import io
import json
import math
import operator
import os
import re
import secrets
import shutil
import socket
import sqlite3
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from vision_rag_service import ocr_image_file

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARYOPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_SAFE_MATH_FUNCS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "abs": abs,
    "round": round,
}
_SAFE_MATH_CONSTS = {"pi": math.pi, "e": math.e}

_UNIT_CONVERSIONS: dict[tuple[str, str], tuple[str, Any]] = {
    ("km", "mi"): ("mi", lambda v: v * 0.621371),
    ("mi", "km"): ("km", lambda v: v / 0.621371),
    ("m", "ft"): ("ft", lambda v: v * 3.28084),
    ("ft", "m"): ("m", lambda v: v / 3.28084),
    ("cm", "in"): ("in", lambda v: v / 2.54),
    ("in", "cm"): ("cm", lambda v: v * 2.54),
    ("kg", "lb"): ("lb", lambda v: v * 2.20462),
    ("lb", "kg"): ("kg", lambda v: v / 2.20462),
    ("c", "f"): ("°F", lambda v: (v * 9.0 / 5.0) + 32.0),
    ("f", "c"): ("°C", lambda v: (v - 32.0) * 5.0 / 9.0),
    ("mb", "gb"): ("GB", lambda v: v / 1024.0),
    ("gb", "mb"): ("MB", lambda v: v * 1024.0),
    ("gb", "tb"): ("TB", lambda v: v / 1024.0),
    ("tb", "gb"): ("GB", lambda v: v * 1024.0),
}

# Approximate baseline rates vs IDR for offline instant conversion
_FX_RATES_IDR: dict[str, float] = {
    "idr": 1.0,
    "usd": 15850.0,
    "eur": 17150.0,
    "sgd": 11850.0,
    "myr": 3580.0,
    "jpy": 105.0,
    "gbp": 20100.0,
}

_BUILTIN_EMOJIS = [
    ("rocket", "🚀", "Rocket launch / deploy"),
    ("fire", "🔥", "Fire / hot"),
    ("check", "✅", "Done / verified"),
    ("warn", "⚠️", "Warning"),
    ("sparkles", "✨", "Sparkles / polish"),
    ("bug", "🐛", "Bug report"),
    ("pin", "📌", "Pinned note"),
    ("lock", "🔒", "Locked / secure"),
    ("mic", "🎙️", "Microphone"),
    ("music", "🎵", "Music note"),
    ("coffee", "☕", "Break / coffee"),
    ("brain", "🧠", "Focus / AI"),
]

_DEFAULT_SNIPPETS = [
    {"id": "snip_email", "trigger": "/sig", "label": "Salam Akademik", "text": "Terima kasih atas perhatian dan arahannya."},
    {"id": "snip_git", "trigger": "/fix", "label": "Conventional Commit", "text": "fix(core): resolve edge case and add regression test"},
]

_SKIP_SEARCH_DIRS = {".venv", "venv", "node_modules", ".git", "__pycache__", "$RECYCLE.BIN", "Windows", "ProgramData"}
_CONVERT_RE = re.compile(
    r"^\s*([-+]?\d+(?:[.,]\d+)?)\s*([a-zA-Z]+)\s+(?:to|ke|in|=)\s+([a-zA-Z]+)\s*$",
    re.IGNORECASE,
)


def _eval_math_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_math_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id.lower() in _SAFE_MATH_CONSTS:
        return _SAFE_MATH_CONSTS[node.id.lower()]
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARYOPS:
        return float(_ALLOWED_UNARYOPS[type(node.op)](_eval_math_node(node.operand)))
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        right = _eval_math_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("Eksponen terlalu besar")
        return float(_ALLOWED_BINOPS[type(node.op)](_eval_math_node(node.left), right))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = _SAFE_MATH_FUNCS.get(node.func.id.lower())
        if fn is None or node.keywords:
            raise ValueError("Fungsi tidak diizinkan")
        args = [_eval_math_node(a) for a in node.args]
        return float(fn(*args))
    raise ValueError("Ekspresi matematika tidak valid")


class OmniSearchService:
    """Instant calculator, unit/FX converter, snippets/emoji, file search, and screen eyedropper."""

    def __init__(self, data_dir: Path, search_roots: list[Path] | None = None) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.snippets_path = self.data_dir / "snippets.json"
        self._lock = threading.Lock()
        self._snippets: list[dict[str, str]] = self._load_snippets()
        if search_roots is not None:
            self.search_roots = [Path(p) for p in search_roots]
        else:
            home = Path.home()
            candidates = [
                home / "Desktop",
                home / "Documents",
                home / "Downloads",
                Path("D:/Project-Maker"),
            ]
            self.search_roots = [p for p in candidates if p.exists()]

    def _load_snippets(self) -> list[dict[str, str]]:
        if self.snippets_path.exists():
            try:
                raw = json.loads(self.snippets_path.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    return [item for item in raw if isinstance(item, dict)]
            except (OSError, json.JSONDecodeError):
                pass
        return list(_DEFAULT_SNIPPETS)

    def _save_snippets(self) -> None:
        self.snippets_path.write_text(json.dumps(self._snippets, ensure_ascii=False, indent=2), encoding="utf-8")

    def list_snippets(self) -> list[dict[str, str]]:
        with self._lock:
            return list(self._snippets)

    def add_snippet(self, trigger: str, label: str, text: str) -> dict[str, Any]:
        trig = (trigger or "").strip() or f"/s{int(time.time()) % 1000}"
        if not trig.startswith("/"):
            trig = "/" + trig
        item = {
            "id": uuid.uuid4().hex[:8],
            "trigger": trig[:24],
            "label": (label or trig).strip()[:48],
            "text": (text or "").strip()[:500],
        }
        if not item["text"]:
            return {"ok": False, "error": "Isi snippet tidak boleh kosong."}
        with self._lock:
            self._snippets.insert(0, item)
            self._save_snippets()
        return {"ok": True, "item": item}

    def delete_snippet(self, snippet_id: str) -> bool:
        with self._lock:
            before = len(self._snippets)
            self._snippets = [s for s in self._snippets if s.get("id") != snippet_id]
            if len(self._snippets) != before:
                self._save_snippets()
                return True
        return False

    def _try_math(self, query: str) -> dict[str, Any] | None:
        expr = (query or "").strip()
        if expr.startswith("="):
            expr = expr[1:].strip()
        if not expr or not any(ch in expr for ch in "+-*/%^()"):
            if not any(expr.lower().startswith(fn + "(") for fn in _SAFE_MATH_FUNCS):
                return None
        expr = expr.replace("^", "**")
        try:
            tree = ast.parse(expr, mode="eval")
            value = _eval_math_node(tree)
            if not math.isfinite(value):
                return None
            formatted = f"{int(value)}" if abs(value - round(value)) < 1e-9 else f"{value:.6f}".rstrip("0").rstrip(".")
            return {
                "kind": "math",
                "title": f"= {formatted}",
                "subtitle": f"Kalkulator: {query.strip()}",
                "copy_text": formatted,
            }
        except Exception:
            return None

    def _try_convert(self, query: str) -> dict[str, Any] | None:
        m = _CONVERT_RE.match(query or "")
        if not m:
            return None
        raw_val, src_u, dst_u = m.groups()
        val = float(raw_val.replace(",", "."))
        src = src_u.lower()
        dst = dst_u.lower()
        if (src, dst) in _UNIT_CONVERSIONS:
            unit_lbl, fn = _UNIT_CONVERSIONS[(src, dst)]
            out = float(fn(val))
            formatted = f"{out:,.4f}".rstrip("0").rstrip(".")
            return {
                "kind": "convert",
                "title": f"{formatted} {unit_lbl}",
                "subtitle": f"Konversi satuan ({raw_val} {src_u} -> {unit_lbl})",
                "copy_text": formatted,
            }
        if src in _FX_RATES_IDR and dst in _FX_RATES_IDR:
            idr_amount = val * _FX_RATES_IDR[src]
            converted = idr_amount / _FX_RATES_IDR[dst]
            formatted = f"{converted:,.2f}"
            return {
                "kind": "currency",
                "title": f"{formatted} {dst.upper()}",
                "subtitle": f"Kurs estimasi offline ({raw_val} {src.upper()} -> {dst.upper()})",
                "copy_text": formatted,
            }
        return None

    def _search_files(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        needle = (query or "").strip().lower()
        if len(needle) < 2:
            return []
        hits: list[dict[str, Any]] = []
        deadline = time.monotonic() + 0.18
        for root in self.search_roots:
            if not root.exists():
                continue
            root_depth = len(root.parts)
            for current_dir, dirnames, filenames in os.walk(root):
                if time.monotonic() > deadline or len(hits) >= limit:
                    break
                cur_path = Path(current_dir)
                if len(cur_path.parts) - root_depth >= 3:
                    dirnames[:] = []
                else:
                    dirnames[:] = [d for d in dirnames if d not in _SKIP_SEARCH_DIRS and not d.startswith(".")]
                for fname in filenames:
                    if needle in fname.lower():
                        full = cur_path / fname
                        hits.append(
                            {
                                "kind": "file",
                                "title": fname,
                                "subtitle": str(full),
                                "path": str(full),
                                "copy_text": str(full),
                            }
                        )
                        if len(hits) >= limit:
                            break
        return hits

    def search(self, query: str) -> dict[str, Any]:
        q = (query or "").strip()
        results: list[dict[str, Any]] = []

        math_hit = self._try_math(q)
        if math_hit:
            results.append(math_hit)

        conv_hit = self._try_convert(q)
        if conv_hit:
            results.append(conv_hit)

        ql = q.lower()
        now = datetime.now()
        dynamic_built_ins = [
            ("/date", "Tanggal Hari Ini", now.strftime("%Y-%m-%d")),
            ("/time", "Waktu Sekarang", now.strftime("%H:%M:%S")),
            ("/uuid", "Generate UUID4", str(uuid.uuid4())),
        ]
        for trig, lbl, val in dynamic_built_ins:
            if not ql or trig.startswith(ql) or ql in lbl.lower():
                results.append(
                    {
                        "kind": "snippet",
                        "title": f"{trig} -> {val}",
                        "subtitle": lbl,
                        "copy_text": val,
                    }
                )

        with self._lock:
            snips = list(self._snippets)
        for s in snips:
            if not ql or ql in s["trigger"].lower() or ql in s["label"].lower() or ql in s["text"].lower():
                results.append(
                    {
                        "kind": "snippet",
                        "title": f"{s['trigger']} • {s['label']}",
                        "subtitle": s["text"][:90],
                        "copy_text": s["text"],
                    }
                )

        if not ql or ql.startswith(":") or len(ql) >= 2:
            em_q = ql.lstrip(":")
            for name, char, desc in _BUILTIN_EMOJIS:
                if not em_q or em_q in name or em_q in desc.lower():
                    results.append(
                        {
                            "kind": "emoji",
                            "title": f"{char}  :{name}:",
                            "subtitle": desc,
                            "copy_text": char,
                        }
                    )

        if len(q) >= 2 and not q.startswith("/") and not q.startswith("="):
            results.extend(self._search_files(q, limit=8))

        return {"query": q, "results": results[:18]}

    @staticmethod
    def pick_screen_color() -> dict[str, Any]:
        try:
            import win32api
            from PIL import ImageGrab

            x, y = win32api.GetCursorPos()
            shot = ImageGrab.grab(bbox=(x, y, x + 1, y + 1))
            rgb = shot.convert("RGB").getpixel((0, 0))
            hex_code = f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
            return {"ok": True, "hex": hex_code, "rgb": list(rgb), "x": x, "y": y}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}


class DropZoneActionService:
    """Contextual DropZone smart actions for Images, PDF, Audio/Video, and Text/URLs."""

    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
    MEDIA_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".mp4", ".mkv", ".mov", ".webm"}
    DOC_EXTS = {".pdf", ".md", ".txt", ".csv"}

    def __init__(self, data_dir: Path) -> None:
        self.out_dir = Path(data_dir) / "dropzone_out"
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def inspect(self, file_path: str = "", text: str = "") -> dict[str, Any]:
        raw_path = (file_path or "").strip()
        raw_text = (text or "").strip()
        if raw_path:
            p = Path(raw_path)
            ext = p.suffix.lower()
            if ext in self.IMAGE_EXTS:
                return {
                    "ok": True,
                    "category": "image",
                    "name": p.name,
                    "path": str(p),
                    "actions": [
                        {"id": "compress_webp", "label": "Kompres WebP"},
                        {"id": "convert_png", "label": "Konversi PNG"},
                        {"id": "ocr_image", "label": "Ekstrak Teks (OCR)"},
                    ],
                }
            if ext == ".pdf":
                return {
                    "ok": True,
                    "category": "pdf",
                    "name": p.name,
                    "path": str(p),
                    "actions": [
                        {"id": "extract_pdf", "label": "Ekstrak Teks"},
                        {"id": "summarize_pdf", "label": "Ringkas Cepat"},
                        {"id": "rag_index", "label": "Indeks ke RAG"},
                    ],
                }
            if ext in self.MEDIA_EXTS:
                actions = [{"id": "transcribe_whisper", "label": "Transkrip Whisper"}]
                if shutil.which("ffmpeg"):
                    actions.append({"id": "extract_mp3", "label": "Ekstrak MP3"})
                return {
                    "ok": True,
                    "category": "media",
                    "name": p.name,
                    "path": str(p),
                    "actions": actions,
                }
            if ext in self.DOC_EXTS:
                return {
                    "ok": True,
                    "category": "doc",
                    "name": p.name,
                    "path": str(p),
                    "actions": [{"id": "rag_index", "label": "Indeks ke RAG"}],
                }
        if raw_text:
            return {
                "ok": True,
                "category": "text",
                "name": raw_text[:40],
                "actions": [{"id": "generate_qr", "label": "Buat QR Code"}],
            }
        return {"ok": False, "category": "unknown", "actions": []}

    @staticmethod
    def _make_qr_data_uri(payload: str, out_path: Path) -> str:
        import qrcode

        img = qrcode.make(payload)
        img.save(out_path)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}"

    async def execute(
        self,
        action: str,
        file_path: str = "",
        text: str = "",
        rag_svc: Any = None,
        voice_svc: Any = None,
    ) -> dict[str, Any]:
        act = (action or "").strip().lower()
        if act == "generate_qr":
            payload = (text or file_path or "").strip()
            if not payload:
                return {"ok": False, "error": "Teks atau URL kosong untuk QR Code."}
            out_path = self.out_dir / f"qr_{int(time.time())}.png"
            data_uri = await asyncio_to_thread(self._make_qr_data_uri, payload, out_path)
            return {"ok": True, "action": act, "output_path": str(out_path), "qr_data_uri": data_uri}

        src = Path((file_path or "").strip())
        if not src.exists() or not src.is_file():
            return {"ok": False, "error": "File sumber tidak ditemukan."}

        if act == "ocr_image":
            res = await ocr_image_file(str(src))
            return {**res, "action": act}

        if act in {"compress_webp", "convert_png"}:
            def _convert() -> dict[str, Any]:
                from PIL import Image

                img = Image.open(src)
                if act == "compress_webp":
                    out_file = self.out_dir / f"{src.stem}_compressed.webp"
                    img.save(out_file, format="WEBP", quality=82, method=4)
                else:
                    out_file = self.out_dir / f"{src.stem}.png"
                    img.convert("RGBA").save(out_file, format="PNG")
                return {
                    "ok": True,
                    "action": act,
                    "output_path": str(out_file),
                    "size_kb": round(out_file.stat().st_size / 1024.0, 1),
                }

            return await asyncio_to_thread(_convert)

        if act in {"extract_pdf", "summarize_pdf"}:
            def _read_pdf() -> dict[str, Any]:
                from pypdf import PdfReader

                reader = PdfReader(str(src))
                pages = [pg.extract_text() or "" for pg in reader.pages[:60]]
                full_text = "\n\n".join(pages).strip()
                out_txt = self.out_dir / f"{src.stem}_extract.txt"
                out_txt.write_text(full_text, encoding="utf-8")
                preview = full_text[:1200]
                if act == "summarize_pdf":
                    sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", full_text))
                    preview = " ".join(sentences[:5])[:900]
                return {
                    "ok": True,
                    "action": act,
                    "pages": len(reader.pages),
                    "output_path": str(out_txt),
                    "text": preview,
                }

            return await asyncio_to_thread(_read_pdf)

        if act == "rag_index":
            if rag_svc is None:
                return {"ok": False, "error": "RAG service belum tersedia."}
            return await asyncio_to_thread(rag_svc.index_file, str(src))

        if act == "transcribe_whisper":
            if voice_svc is None:
                return {"ok": False, "error": "Voice service belum tersedia."}
            raw = src.read_bytes()
            res = await asyncio_to_thread(voice_svc.transcribe, raw, src.suffix or ".wav")
            return {**res, "action": act}

        if act == "extract_mp3":
            ffmpeg_bin = shutil.which("ffmpeg")
            if not ffmpeg_bin:
                return {"ok": False, "error": "FFmpeg tidak terpasang di PATH sistem."}
            out_mp3 = self.out_dir / f"{src.stem}.mp3"
            def _run_ffmpeg() -> dict[str, Any]:
                proc = subprocess.run(
                    [ffmpeg_bin, "-y", "-i", str(src), "-vn", "-acodec", "libmp3lame", "-q:a", "3", str(out_mp3)],
                    capture_output=True,
                    text=True,
                    timeout=90,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if proc.returncode != 0:
                    return {"ok": False, "error": proc.stderr[-300:] or "FFmpeg gagal."}
                return {"ok": True, "action": act, "output_path": str(out_mp3)}

            return await asyncio_to_thread(_run_ffmpeg)

        return {"ok": False, "error": f"Aksi DropZone tidak dikenal: {act}"}


async def asyncio_to_thread(fn: Any, *args: Any) -> Any:
    import asyncio

    return await asyncio.to_thread(fn, *args)


class WindowOrchestratorService:
    """Win32 Always-on-Top pin, opacity layering, and workspace layout save/restore."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.layouts_path = self.data_dir / "workspace_layouts.json"
        self._lock = threading.Lock()
        self._pinned: set[int] = set()
        self._opacities: dict[int, int] = {}
        self._layouts: dict[str, list[dict[str, Any]]] = self._load_layouts()

    def _load_layouts(self) -> dict[str, list[dict[str, Any]]]:
        if self.layouts_path.exists():
            try:
                raw = json.loads(self.layouts_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    return raw
            except (OSError, json.JSONDecodeError):
                pass
        return {}

    def _save_layouts(self) -> None:
        self.layouts_path.write_text(json.dumps(self._layouts, ensure_ascii=False, indent=2), encoding="utf-8")

    def set_always_on_top(self, hwnd: int, pinned: bool) -> dict[str, Any]:
        import win32con
        import win32gui

        target = int(hwnd)
        if not win32gui.IsWindow(target):
            return {"ok": False, "error": "Jendela tidak ditemukan."}
        z_order = win32con.HWND_TOPMOST if pinned else win32con.HWND_NOTOPMOST
        win32gui.SetWindowPos(
            target,
            z_order,
            0,
            0,
            0,
            0,
            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE,
        )
        with self._lock:
            if pinned:
                self._pinned.add(target)
            else:
                self._pinned.discard(target)
        return {"ok": True, "hwnd": target, "pinned": bool(pinned)}

    def set_window_opacity(self, hwnd: int, percent: int) -> dict[str, Any]:
        import win32api
        import win32con
        import win32gui

        target = int(hwnd)
        if not win32gui.IsWindow(target):
            return {"ok": False, "error": "Jendela tidak ditemukan."}
        pct = max(30, min(100, int(percent)))
        alpha = int(round((pct / 100.0) * 255))
        ex_style = win32gui.GetWindowLong(target, win32con.GWL_EXSTYLE)
        if not (ex_style & win32con.WS_EX_LAYERED):
            win32gui.SetWindowLong(target, win32con.GWL_EXSTYLE, ex_style | win32con.WS_EX_LAYERED)
        win32gui.SetLayeredWindowAttributes(target, win32api.RGB(0, 0, 0), alpha, win32con.LWA_ALPHA)
        with self._lock:
            self._opacities[target] = pct
        return {"ok": True, "hwnd": target, "opacity": pct}

    def get_window_flags(self, hwnd: int) -> dict[str, Any]:
        with self._lock:
            return {
                "pinned": hwnd in self._pinned,
                "opacity": self._opacities.get(hwnd, 100),
            }

    def save_layout(self, name: str, recent_apps: list[dict[str, Any]]) -> dict[str, Any]:
        import win32gui

        clean_name = re.sub(r"\s+", " ", (name or "").strip())[:36]
        if not clean_name:
            return {"ok": False, "error": "Nama layout wajib diisi."}
        entries: list[dict[str, Any]] = []
        for app in recent_apps[:8]:
            hwnd = int(app.get("hwnd") or 0)
            if not hwnd or not win32gui.IsWindow(hwnd):
                continue
            try:
                left, top, right, bottom = win32gui.GetWindowRect(hwnd)
                width = max(160, right - left)
                height = max(120, bottom - top)
                entries.append(
                    {
                        "app_name": app.get("app_name") or "",
                        "title": (app.get("title") or "")[:80],
                        "x": int(left),
                        "y": int(top),
                        "w": int(width),
                        "h": int(height),
                    }
                )
            except Exception:
                continue
        with self._lock:
            self._layouts[clean_name] = entries
            self._save_layouts()
        return {"ok": True, "name": clean_name, "count": len(entries)}

    def list_layouts(self) -> list[dict[str, Any]]:
        with self._lock:
            return [{"name": k, "windows": len(v)} for k, v in self._layouts.items()]

    def delete_layout(self, name: str) -> bool:
        with self._lock:
            if name in self._layouts:
                del self._layouts[name]
                self._save_layouts()
                return True
        return False

    def restore_layout(self, name: str, recent_apps: list[dict[str, Any]]) -> dict[str, Any]:
        import win32con
        import win32gui

        with self._lock:
            entries = list(self._layouts.get(name, []))
        if not entries:
            return {"ok": False, "error": "Layout tidak ditemukan."}

        restored = 0
        used_hwnds: set[int] = set()
        for entry in entries:
            target_app = (entry.get("app_name") or "").lower()
            matched_hwnd = 0
            for app in recent_apps:
                hwnd = int(app.get("hwnd") or 0)
                if hwnd in used_hwnds or not hwnd:
                    continue
                if (app.get("app_name") or "").lower() == target_app:
                    matched_hwnd = hwnd
                    break
            if matched_hwnd and win32gui.IsWindow(matched_hwnd):
                used_hwnds.add(matched_hwnd)
                try:
                    win32gui.ShowWindow(matched_hwnd, win32con.SW_RESTORE)
                    win32gui.SetWindowPos(
                        matched_hwnd,
                        win32con.HWND_TOP,
                        int(entry["x"]),
                        int(entry["y"]),
                        int(entry["w"]),
                        int(entry["h"]),
                        win32con.SWP_NOACTIVATE,
                    )
                    restored += 1
                except Exception:
                    continue
        return {"ok": True, "name": name, "restored": restored}


class FocusAnalyticsService:
    """SQLite screen-time tracker, daily focus score, 20-20-20 break timer, and countdowns."""

    FOCUS_HINTS = ("code", "cursor", "antigravity", "pycharm", "terminal", "powershell", "word", "obsidian", "blender", "unity", "resolve", "figma")
    DISTRACTION_HINTS = ("youtube", "netflix", "tiktok", "instagram", "steam", "valorant", "genshin", "epicgames")

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "focus_analytics.db"
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()
        self._last_tick = time.monotonic()
        self._continuous_work_sec = 0.0
        self._break_due = False

    def _ensure_conn(self) -> sqlite3.Connection:
        try:
            self.conn.execute("SELECT 1")
        except sqlite3.ProgrammingError:
            self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self._init_schema()
        return self.conn

    def _init_schema(self) -> None:
        with self._lock, self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS app_usage (
                    date TEXT NOT NULL,
                    app_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    seconds REAL NOT NULL DEFAULT 0,
                    PRIMARY KEY (date, app_name)
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS countdowns (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    target_iso TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def close(self) -> None:
        with self._lock:
            try:
                self.conn.close()
            except sqlite3.Error:
                pass

    @classmethod
    def _categorize(cls, app_name: str, title: str) -> str:
        blob = f"{app_name} {title}".lower()
        if any(k in blob for k in cls.DISTRACTION_HINTS):
            return "distraction"
        if any(k in blob for k in cls.FOCUS_HINTS):
            return "focus"
        return "neutral"

    def record_tick(self, app_name: str, title: str = "", explicit_delta: float | None = None) -> dict[str, Any] | None:
        now = time.monotonic()
        with self._lock:
            delta = float(explicit_delta) if explicit_delta is not None else min(5.0, max(0.0, now - self._last_tick))
            self._last_tick = now
            clean_app = (app_name or "").strip()
            if delta <= 0.01 or not clean_app:
                return None
            cat = self._categorize(clean_app, title)
            today = datetime.now().strftime("%Y-%m-%d")
            conn = self._ensure_conn()
            with conn:
                conn.execute(
                    """
                    INSERT INTO app_usage (date, app_name, category, seconds)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(date, app_name) DO UPDATE SET
                        seconds = app_usage.seconds + excluded.seconds,
                        category = excluded.category
                    """,
                    (today, clean_app[:64], cat, delta),
                )
            self._continuous_work_sec += delta
            if self._continuous_work_sec >= 1200.0 and not self._break_due:
                self._break_due = True
                return {
                    "kind": "break_20_20_20",
                    "title": "Istirahat Mata 20-20-20",
                    "sub": "Sudah 20 menit menatap layar — lihat objek jarak 6 meter selama 20 detik.",
                }
        return None

    def ack_break(self) -> dict[str, Any]:
        with self._lock:
            self._continuous_work_sec = 0.0
            self._break_due = False
        return {"ok": True}

    def add_countdown(self, title: str, target_iso: str) -> dict[str, Any]:
        clean_title = (title or "").strip()[:60]
        if not clean_title:
            return {"ok": False, "error": "Judul jadwal wajib diisi."}
        try:
            dt = datetime.fromisoformat(target_iso.replace("Z", "+00:00"))
        except ValueError:
            return {"ok": False, "error": "Format tanggal/waktu tidak valid (ISO)."}
        cid = uuid.uuid4().hex[:8]
        with self._lock:
            conn = self._ensure_conn()
            with conn:
                conn.execute(
                    "INSERT INTO countdowns (id, title, target_iso, created_at) VALUES (?, ?, ?, ?)",
                    (cid, clean_title, dt.isoformat(), datetime.now().isoformat(timespec="seconds")),
                )
        return {"ok": True, "id": cid}

    def delete_countdown(self, cid: str) -> bool:
        with self._lock:
            conn = self._ensure_conn()
            with conn:
                cur = conn.execute("DELETE FROM countdowns WHERE id = ?", (cid,))
                return cur.rowcount > 0

    def get_summary(self) -> dict[str, Any]:
        today = datetime.now().strftime("%Y-%m-%d")
        with self._lock:
            conn = self._ensure_conn()
            rows = conn.execute(
                "SELECT app_name, category, seconds FROM app_usage WHERE date = ? ORDER BY seconds DESC",
                (today,),
            ).fetchall()
            cd_rows = conn.execute(
                "SELECT id, title, target_iso FROM countdowns ORDER BY target_iso ASC"
            ).fetchall()
            cont_sec = self._continuous_work_sec
            break_due = self._break_due

        total_sec = sum(float(r["seconds"]) for r in rows)
        focus_sec = sum(float(r["seconds"]) for r in rows if r["category"] == "focus")
        dist_sec = sum(float(r["seconds"]) for r in rows if r["category"] == "distraction")
        if total_sec <= 0:
            score = 100
        else:
            weighted = (focus_sec + 0.5 * max(0.0, total_sec - focus_sec - dist_sec)) / total_sec
            score = max(10, min(100, int(round(weighted * 100))))

        now_local = datetime.now().astimezone()
        countdowns: list[dict[str, Any]] = []
        for r in cd_rows:
            try:
                target_dt = datetime.fromisoformat(r["target_iso"])
                if target_dt.tzinfo is None:
                    target_dt = target_dt.replace(tzinfo=now_local.tzinfo)
                rem_sec = int((target_dt - now_local).total_seconds())
            except Exception:
                rem_sec = 0
            countdowns.append(
                {
                    "id": r["id"],
                    "title": r["title"],
                    "target_iso": r["target_iso"],
                    "remaining_sec": rem_sec,
                }
            )

        return {
            "date": today,
            "total_minutes": round(total_sec / 60.0, 1),
            "focus_score": score,
            "continuous_minutes": round(cont_sec / 60.0, 1),
            "break_due": break_due,
            "top_apps": [
                {"app": r["app_name"], "category": r["category"], "minutes": round(float(r["seconds"]) / 60.0, 1)}
                for r in rows[:5]
            ],
            "countdowns": countdowns[:6],
        }


class LanBridgeService:
    """Local Wi-Fi / LAN token-gated bridge with QR generator and mobile remote UI."""

    def __init__(self, data_dir: Path, port: int = 8765) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.token_path = self.data_dir / "bridge_token.txt"
        self.port = int(port)
        self._lock = threading.Lock()
        self._token = self._load_or_create_token()

    def _load_or_create_token(self) -> str:
        if self.token_path.exists():
            tok = self.token_path.read_text(encoding="utf-8").strip()
            if len(tok) >= 12:
                return tok
        tok = secrets.token_urlsafe(12)
        self.token_path.write_text(tok, encoding="utf-8")
        return tok

    def rotate_token(self) -> str:
        with self._lock:
            self._token = secrets.token_urlsafe(12)
            self.token_path.write_text(self._token, encoding="utf-8")
            return self._token

    def verify_token(self, candidate: str) -> bool:
        with self._lock:
            return bool(candidate) and secrets.compare_digest(candidate.strip(), self._token)

    @staticmethod
    def get_lan_ip() -> str:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
        except OSError:
            return "127.0.0.1"
        finally:
            sock.close()

    def get_info(self, include_qr: bool = True) -> dict[str, Any]:
        with self._lock:
            token = self._token
        ip = self.get_lan_ip()
        url = f"http://{ip}:{self.port}/mobile?token={token}"
        payload: dict[str, Any] = {"ip": ip, "port": self.port, "token": token, "url": url}
        if include_qr:
            import qrcode

            img = qrcode.make(url)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            payload["qr_data_uri"] = f"data:image/png;base64,{b64}"
        return payload

    def render_mobile_html(self, token: str) -> str:
        safe_tok = html.escape(token, quote=True)
        return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cyber Island Remote</title>
<style>
body{{margin:0;background:#080c14;color:#f8fafc;font-family:system-ui,sans-serif;padding:18px;}}
.card{{background:#111827;border:1px solid rgba(56,242,254,.2);border-radius:16px;padding:16px;margin-bottom:14px;}}
h2{{margin:0 0 10px;font-size:15px;color:#38f2fe;letter-spacing:.04em;}}
.row{{display:flex;gap:10px;align-items:center;}}
button{{flex:1;padding:12px;border-radius:12px;border:1px solid rgba(255,255,255,.12);background:#1f2937;color:#fff;font-size:14px;font-weight:600;}}
button.primary{{background:rgba(56,242,254,.2);border-color:rgba(56,242,254,.5);color:#67e8f9;}}
textarea,input[type=range]{{width:100%;box-sizing:border-box;margin-top:8px;}}
textarea{{background:#0b1120;color:#fff;border:1px solid rgba(255,255,255,.15);border-radius:10px;padding:10px;min-height:74px;}}
.stat{{font-size:12px;color:#94a3b8;margin-top:8px;}}
</style></head><body>
<div class="card"><h2>CYBER ISLAND REMOTE</h2>
<div class="row"><button onclick="media('prev')">⏮ Prev</button><button class="primary" onclick="media('play_pause')">⏯ Play/Pause</button><button onclick="media('next')">Next ⏭</button></div>
<input id="vol" type="range" min="0" max="100" value="50" onchange="setVol(this.value)">
</div>
<div class="card"><h2>CLIPBOARD SYNC</h2>
<textarea id="clip" placeholder="Teks dari/ke PC..."></textarea>
<div class="row" style="margin-top:8px"><button onclick="pullClip()">Ambil dari PC</button><button class="primary" onclick="pushClip()">Kirim ke PC</button></div>
</div>
<div class="card"><h2>KIRIM FILE KE SHELF PC</h2>
<input id="upfile" type="file" style="width:100%;color:#cbd5e1">
<div class="row" style="margin-top:10px"><button class="primary" onclick="uploadFile()">Upload ke Shelf</button></div>
<div id="status" class="stat">Siap terhubung ke LAN PC.</div>
</div>
<script>
const TOK = "{safe_tok}";
async function api(path, opts={{}}){{
  const headers = Object.assign({{"X-Bridge-Token": TOK}}, opts.headers||{{}});
  return fetch(path, Object.assign({{}}, opts, {{headers}}));
}}
async function media(action){{
  await api('/api/bridge/media?token='+encodeURIComponent(TOK), {{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{action}})}});
  document.getElementById('status').textContent='Media: '+action;
}}
async function setVol(level){{
  await api('/api/bridge/volume?token='+encodeURIComponent(TOK), {{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{level:Number(level)}})}});
}}
async function pullClip(){{
  const r=await api('/api/bridge/clipboard?token='+encodeURIComponent(TOK)); const d=await r.json();
  document.getElementById('clip').value=d.text||'';
}}
async function pushClip(){{
  const text=document.getElementById('clip').value;
  await api('/api/bridge/clipboard?token='+encodeURIComponent(TOK), {{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{text}})}});
  document.getElementById('status').textContent='Clipboard dikirim ke PC.';
}}
async function uploadFile(){{
  const f=document.getElementById('upfile').files[0]; if(!f) return;
  const fd=new FormData(); fd.append('file', f);
  const r=await api('/api/bridge/upload?token='+encodeURIComponent(TOK), {{method:'POST',body:fd}});
  const d=await r.json(); document.getElementById('status').textContent=d.ok?('Tersimpan di Shelf: '+d.item.name):'Gagal upload';
}}
</script></body></html>"""
