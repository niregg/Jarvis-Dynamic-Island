"""Fase 6 Services: Contextual App-Aware HUD, Event-Driven Automation Engine, and Plugin SDK."""

from __future__ import annotations

import json
import re
import subprocess
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

_MEETING_HINTS = ("zoom", "teams", "meet.google", "webex", "skype")
_CREATIVE_HINTS = ("blender", "davinci", "resolve", "unity", "premiere", "afterfx", "photoshop", "houdini")
_CODING_HINTS = ("code", "antigravity", "cursor", "pycharm", "idea64", "devenv", "windowsterminal", "powershell", "cmd")
_GAMING_HINTS = ("valorant", "genshin", "starrail", "cs2", "dota2", "apex", "minecraft", "eldenring", "cyberpunk", "steam_app")

_DEFAULT_MACROS = [
    {
        "id": "macro_skripsi",
        "name": "Mode Skripsi",
        "steps": [
            {"type": "power_plan", "value": "quiet"},
            {"type": "presentation_mode", "value": True},
            {"type": "notify", "value": "Mode Skripsi aktif: Power Quiet + Notifikasi Senyap."},
        ],
    },
    {
        "id": "macro_gaming",
        "name": "Mode Gaming",
        "steps": [
            {"type": "power_plan", "value": "performance"},
            {"type": "presentation_mode", "value": False},
            {"type": "notify", "value": "Mode Gaming aktif: High Performance."},
        ],
    },
]

_DEFAULT_RULES = [
    {
        "id": "rule_low_bat_quiet",
        "name": "Baterai < 20% -> Mode Quiet",
        "enabled": True,
        "trigger_type": "battery_below",
        "trigger_value": "20",
        "action_type": "power_plan",
        "action_value": "quiet",
        "cooldown_sec": 300,
    },
    {
        "id": "rule_blender_perf",
        "name": "Blender Aktif -> Mode Performa",
        "enabled": False,
        "trigger_type": "app_launch",
        "trigger_value": "blender",
        "action_type": "power_plan",
        "action_value": "performance",
        "cooldown_sec": 180,
    },
]


class ContextualHudService:
    """App-aware mode detector (Meeting, Gaming, Coding, Creative) & GPU Render Watcher."""

    def __init__(self, workspace_roots: list[Path] | None = None) -> None:
        self.workspace_roots = workspace_roots or [
            Path("D:/Project-Maker/cyber-island"),
            Path("D:/Project-Maker"),
        ]
        self._lock = threading.Lock()
        self._git_cache: tuple[float, dict[str, Any], str] | None = None
        self._git_ack_sig: str | None = None
        self._render_hot_since: float | None = None
        self._render_active = False
        self._render_cool_since: float | None = None
        self._render_app = ""

    def _get_git_status_and_sig(self, force: bool = False) -> tuple[dict[str, Any], str]:
        now = time.monotonic()
        with self._lock:
            if not force and self._git_cache is not None and (now - self._git_cache[0]) < 12.0:
                return dict(self._git_cache[1]), self._git_cache[2]

        git_info: dict[str, Any] = {"repo": "", "branch": "", "dirty_count": 0}
        git_sig = ""
        for root in self.workspace_roots:
            if not (root / ".git").exists():
                continue
            try:
                proc = subprocess.run(
                    ["git", "status", "--porcelain", "--branch"],
                    cwd=str(root),
                    capture_output=True,
                    text=True,
                    timeout=1.5,
                    creationflags=_CREATE_NO_WINDOW,
                )
                if proc.returncode == 0:
                    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
                    branch = "main"
                    dirty = 0
                    sig_parts: list[str] = []
                    for ln in lines:
                        if ln.startswith("##"):
                            branch = ln[2:].strip().split("...")[0].strip()
                            sig_parts.append(ln.strip())
                        else:
                            dirty += 1
                            sig_entry = ln
                            if dirty <= 50:
                                rel_raw = ln[3:].strip() if len(ln) > 3 else ""
                                if " -> " in rel_raw:
                                    rel_raw = rel_raw.split(" -> ", 1)[-1].strip()
                                rel_clean = rel_raw.strip('"')
                                if rel_clean:
                                    try:
                                        st = (root / rel_clean).stat()
                                        sig_entry = f"{ln}|{st.st_mtime_ns}:{st.st_size}"
                                    except OSError:
                                        sig_entry = f"{ln}|missing"
                            sig_parts.append(sig_entry)
                    git_info = {"repo": root.name, "branch": branch, "dirty_count": dirty}
                    git_sig = "\n".join(sig_parts)
                    break
            except Exception:
                continue

        with self._lock:
            self._git_cache = (now, git_info, git_sig)
        return dict(git_info), git_sig

    def _read_git_status(self, force: bool = False) -> dict[str, Any]:
        info, _ = self._get_git_status_and_sig(force=force)
        return info

    def _update_render_watcher(
        self,
        gpu_load: float,
        active_app: str,
        now_mono: float,
    ) -> tuple[str, dict[str, Any] | None]:
        event: dict[str, Any] | None = None
        with self._lock:
            if gpu_load >= 80.0:
                self._render_cool_since = None
                if self._render_hot_since is None:
                    self._render_hot_since = now_mono
                if (now_mono - self._render_hot_since) >= 6.0:
                    self._render_active = True
                    self._render_app = active_app or self._render_app or "Creative Studio"
            else:
                if not self._render_active:
                    self._render_hot_since = None
                elif gpu_load <= 5.0:
                    if self._render_cool_since is None:
                        self._render_cool_since = now_mono
                    elif (now_mono - self._render_cool_since) >= 3.0:
                        event = {
                            "kind": "render_complete",
                            "title": "Render GPU Selesai",
                            "sub": f"{self._render_app or 'Studio'} — GPU turun ke {gpu_load:.0f}%",
                        }
                        self._render_active = False
                        self._render_hot_since = None
                        self._render_cool_since = None
                else:
                    self._render_cool_since = None

            status = "rendering" if self._render_active else ("warming" if self._render_hot_since else "idle")
        return status, event

    def evaluate(
        self,
        active_app: str,
        active_title: str,
        metrics: dict[str, Any],
        privacy: dict[str, Any],
        now_monotonic: float | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        app_l = (active_app or "").lower()
        title_l = (active_title or "").lower()
        blob = f"{app_l} {title_l}"

        gpu = metrics.get("gpu") or {}
        gpu_load = float(gpu.get("load_percent") or 0.0)
        gpu_temp = gpu.get("temp_c")
        mem_used = float(gpu.get("mem_used_mb") or 0.0)
        mem_total = float(gpu.get("mem_total_mb") or 0.0)
        vram_pct = round((mem_used / mem_total) * 100.0, 1) if mem_total > 0 else 0.0
        now_m = time.monotonic() if now_monotonic is None else float(now_monotonic)

        render_status, render_event = self._update_render_watcher(gpu_load, active_app, now_m)

        mic_active = bool(privacy.get("mic_active"))
        is_meeting = mic_active or any(k in blob for k in _MEETING_HINTS)
        is_creative = any(k in blob for k in _CREATIVE_HINTS)
        is_coding = any(k in blob for k in _CODING_HINTS)
        is_gaming = any(k in blob for k in _GAMING_HINTS) or (gpu_load >= 45.0 and not is_creative)

        if is_creative:
            mode = "creative"
            badge = f"Creative • GPU {gpu_load:.0f}% ({render_status})"
            detail = f"VRAM {vram_pct:.0f}% • {gpu_temp or '--'}°C"
            actions = [{"id": "perf_mode", "label": "Perf Mode"}]
        elif is_meeting:
            mode = "meeting"
            badge = f"Meeting ({active_app or 'Mic Aktif'})"
            detail = "Mikrofon sedang digunakan" if mic_active else "Mode Rapat terdeteksi"
            actions = [{"id": "toggle_mic_mute", "label": "Mute Mic"}]
        elif is_gaming:
            mode = "gaming"
            badge = f"Gaming • {gpu_temp or '--'}°C"
            detail = f"GPU {gpu_load:.0f}% • VRAM {vram_pct:.0f}%"
            actions = [
                {"id": "perf_mode", "label": "Perf Mode"},
                {"id": "mute_discord", "label": "Mute Discord"},
            ]
        elif is_coding:
            git_info, git_sig = self._get_git_status_and_sig()
            with self._lock:
                ack_sig = self._git_ack_sig
                if ack_sig is not None and git_sig != ack_sig:
                    self._git_ack_sig = None
                    ack_sig = None

            if ack_sig is not None:
                mode = "default"
                badge = ""
                detail = ""
                actions = []
            else:
                mode = "coding"
                if git_info.get("branch"):
                    badge = f"Git: {git_info['branch']} ({git_info['dirty_count']} diubah)"
                    detail = f"Repo: {git_info['repo']}"
                else:
                    badge = f"Coding ({active_app or 'IDE'})"
                    detail = active_title[:60]
                actions = [{"id": "git_refresh", "label": "Cek Git"}]
        else:
            mode = "default"
            badge = ""
            detail = ""
            actions = []

        return (
            {
                "mode": mode,
                "active_app": active_app,
                "badge": badge,
                "detail": detail,
                "render_status": render_status,
                "gpu_load": gpu_load,
                "vram_pct": vram_pct,
                "actions": actions,
            },
            render_event,
        )

    def run_action(self, action: str, system_mon: Any = None, hardware_svc: Any = None) -> dict[str, Any]:
        act = (action or "").strip().lower()
        if act == "git_refresh":
            info, sig = self._get_git_status_and_sig(force=True)
            with self._lock:
                self._git_ack_sig = sig
            return {"ok": True, "git": info, "dismissed": True}
        if act == "perf_mode" and hardware_svc is not None:
            return hardware_svc.set_power_plan("performance")
        if act == "mute_discord" and system_mon is not None:
            sessions = system_mon.get_audio_sessions()
            for sess in sessions:
                proc = str(sess.get("process") or "")
                if "discord" in proc.lower():
                    return system_mon.set_app_mute(proc, not bool(sess.get("muted")))
            return {"ok": False, "error": "Sesi audio Discord tidak ditemukan."}
        if act == "toggle_mic_mute":
            try:
                import win32api
                import win32con

                vk_mic_mute = 0xAD  # fallback volume mute if hardware key absent; safe keybd_event not triggered blindly
                # Use pycaw audio capture endpoint mute when available
                from ctypes import POINTER, cast
                from comtypes import CLSCTX_ALL
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

                mic_dev = AudioUtilities.GetMicrophone()
                if mic_dev is None:
                    return {"ok": False, "error": "Perangkat mikrofon default tidak ditemukan."}
                iface = mic_dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                vol = cast(iface, POINTER(IAudioEndpointVolume))
                cur_mute = bool(vol.GetMute())
                vol.SetMute(int(not cur_mute), None)
                return {"ok": True, "mic_muted": not cur_mute}
            except Exception as exc:
                return {"ok": False, "error": f"Gagal mute mic: {exc}"}
        return {"ok": False, "error": f"Aksi HUD tidak dikenal: {act}"}


class AutomationEngineService:
    """Event-driven automation rules ('If This Then Island') and one-click Workflow Macros."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.data_dir / "automations.json"
        self._lock = threading.Lock()
        self._rules: list[dict[str, Any]] = []
        self._macros: list[dict[str, Any]] = []
        self._last_fired: dict[str, float] = {}
        self._wifi_cache: tuple[float, str] = (0.0, "")
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    self._rules = list(raw.get("rules") or _DEFAULT_RULES)
                    self._macros = list(raw.get("macros") or _DEFAULT_MACROS)
                    return
            except (OSError, json.JSONDecodeError):
                pass
        self._rules = [dict(r) for r in _DEFAULT_RULES]
        self._macros = [dict(m) for m in _DEFAULT_MACROS]
        self._save()

    def _save(self) -> None:
        self.path.write_text(
            json.dumps({"rules": self._rules, "macros": self._macros}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get_all(self) -> dict[str, Any]:
        with self._lock:
            return {
                "rules": [dict(r) for r in self._rules],
                "macros": [dict(m) for m in self._macros],
            }

    def add_rule(
        self,
        name: str,
        trigger_type: str,
        trigger_value: str,
        action_type: str,
        action_value: str,
    ) -> dict[str, Any]:
        clean_name = (name or "").strip()[:56]
        if not clean_name:
            return {"ok": False, "error": "Nama aturan wajib diisi."}
        rule = {
            "id": "rule_" + uuid.uuid4().hex[:6],
            "name": clean_name,
            "enabled": True,
            "trigger_type": (trigger_type or "app_launch").strip(),
            "trigger_value": (trigger_value or "").strip(),
            "action_type": (action_type or "notify").strip(),
            "action_value": (action_value or "").strip(),
            "cooldown_sec": 120,
        }
        with self._lock:
            self._rules.insert(0, rule)
            self._save()
        return {"ok": True, "rule": rule}

    def toggle_rule(self, rule_id: str, enabled: bool) -> dict[str, Any]:
        with self._lock:
            for r in self._rules:
                if r.get("id") == rule_id:
                    r["enabled"] = bool(enabled)
                    self._save()
                    return {"ok": True, "rule": dict(r)}
        return {"ok": False, "error": "Aturan tidak ditemukan."}

    def delete_rule(self, rule_id: str) -> bool:
        with self._lock:
            before = len(self._rules)
            self._rules = [r for r in self._rules if r.get("id") != rule_id]
            if len(self._rules) != before:
                self._save()
                return True
        return False

    def has_enabled_trigger(self, trigger_type: str) -> bool:
        ttype = (trigger_type or "").strip().lower()
        with self._lock:
            return any(
                r.get("enabled") and str(r.get("trigger_type") or "").strip().lower() == ttype
                for r in self._rules
            )

    def get_active_wifi_ssid(self) -> str:
        now = time.monotonic()
        with self._lock:
            if (now - self._wifi_cache[0]) < 15.0:
                return self._wifi_cache[1]
        ssid = ""
        try:
            proc = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True,
                text=True,
                timeout=1.5,
                creationflags=_CREATE_NO_WINDOW,
            )
            if proc.returncode == 0:
                m = re.search(r"^\s*SSID\s*:\s*(.+)$", proc.stdout, re.MULTILINE)
                if m:
                    ssid = m.group(1).strip()
        except Exception:
            ssid = ""
        with self._lock:
            self._wifi_cache = (now, ssid)
        return ssid

    def run_macro(self, macro_id: str, action_executor: Callable[[str, Any], dict[str, Any]]) -> dict[str, Any]:
        with self._lock:
            macro = next((dict(m) for m in self._macros if m.get("id") == macro_id), None)
        if not macro:
            return {"ok": False, "error": "Macro tidak ditemukan."}
        results = []
        for step in macro.get("steps") or []:
            res = action_executor(str(step.get("type") or ""), step.get("value"))
            results.append(res)
        return {"ok": True, "macro": macro["name"], "results": results}

    def evaluate(
        self,
        context: dict[str, Any],
        action_executor: Callable[[str, Any], dict[str, Any]],
        now_monotonic: float | None = None,
    ) -> list[dict[str, Any]]:
        now = time.monotonic() if now_monotonic is None else float(now_monotonic)
        active_app = str(context.get("active_app") or "").lower()
        battery_pct = context.get("battery_pct")
        render_done = bool(context.get("render_done"))
        wifi_ssid = str(context.get("wifi_ssid") or "").lower()

        with self._lock:
            rules = [dict(r) for r in self._rules if r.get("enabled")]

        events: list[dict[str, Any]] = []
        for rule in rules:
            rid = str(rule.get("id") or "")
            cooldown = float(rule.get("cooldown_sec") or 120)
            last = self._last_fired.get(rid, -1e9)
            if (now - last) < cooldown:
                continue

            ttype = str(rule.get("trigger_type") or "")
            tval = str(rule.get("trigger_value") or "").strip().lower()
            matched = False

            if ttype == "app_launch" and tval and tval in active_app:
                matched = True
            elif ttype == "battery_below" and battery_pct is not None:
                try:
                    if float(battery_pct) <= float(tval or 20):
                        matched = True
                except ValueError:
                    matched = False
            elif ttype == "wifi_ssid" and tval and wifi_ssid and tval in wifi_ssid:
                matched = True
            elif ttype == "render_done" and render_done:
                matched = True

            if matched:
                self._last_fired[rid] = now
                atype = str(rule.get("action_type") or "notify")
                aval = rule.get("action_value")
                action_executor(atype, aval)
                events.append(
                    {
                        "kind": "automation_fired",
                        "title": f"Otomasi: {rule.get('name')}",
                        "sub": f"Aksi {atype} -> {aval}",
                    }
                )
        return events


class PluginManagerService:
    """Manifest-driven Modular Plugin / Widget SDK loader (`cyber-island/plugins/`)."""

    def __init__(self, plugins_dir: Path, data_dir: Path) -> None:
        self.plugins_dir = Path(plugins_dir)
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = Path(data_dir) / "plugins_state.json"
        self._lock = threading.Lock()
        self._enabled_map: dict[str, bool] = self._load_state()
        self._manifests: list[dict[str, Any]] = []
        self.reload()

    def _load_state(self) -> dict[str, bool]:
        if self.state_path.exists():
            try:
                raw = json.loads(self.state_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    return {str(k): bool(v) for k, v in raw.items()}
            except (OSError, json.JSONDecodeError):
                pass
        return {}

    def _save_state(self) -> None:
        self.state_path.write_text(json.dumps(self._enabled_map, ensure_ascii=False, indent=2), encoding="utf-8")

    def reload(self) -> list[dict[str, Any]]:
        loaded: list[dict[str, Any]] = []
        if self.plugins_dir.exists():
            for child in sorted(self.plugins_dir.iterdir()):
                if not child.is_dir():
                    continue
                manifest_file = child / "manifest.json"
                if not manifest_file.exists():
                    continue
                try:
                    raw = json.loads(manifest_file.read_text(encoding="utf-8"))
                    if not isinstance(raw, dict) or not raw.get("id") or not raw.get("name"):
                        continue
                    loaded.append(raw)
                except (OSError, json.JSONDecodeError):
                    continue
        with self._lock:
            self._manifests = loaded
        return self.list_plugins()

    def toggle_plugin(self, plugin_id: str, enabled: bool) -> dict[str, Any]:
        with self._lock:
            exists = any(m.get("id") == plugin_id for m in self._manifests)
            if not exists:
                return {"ok": False, "error": "Plugin tidak ditemukan."}
            self._enabled_map[plugin_id] = bool(enabled)
            self._save_state()
        return {"ok": True, "id": plugin_id, "enabled": bool(enabled), "items": self.list_plugins()}

    def _render_widget_data(self, manifest: dict[str, Any]) -> dict[str, Any]:
        wtype = str(manifest.get("widget_type") or "static_action")
        if wtype == "world_clock":
            utc_now = datetime.now(timezone.utc)
            zones = (manifest.get("config") or {}).get("zones") or [
                {"label": "WIB", "offset_h": 7},
                {"label": "WITA", "offset_h": 8},
                {"label": "Tokyo", "offset_h": 9},
                {"label": "UTC", "offset_h": 0},
            ]
            clocks = [
                {
                    "label": z.get("label", "TZ"),
                    "time": (utc_now + timedelta(hours=float(z.get("offset_h", 0)))).strftime("%H:%M"),
                }
                for z in zones
            ]
            summary = " • ".join(f"{c['label']} {c['time']}" for c in clocks)
            return {"type": "world_clock", "summary": summary, "clocks": clocks}
        return {
            "type": wtype,
            "summary": str(manifest.get("description") or ""),
            "action": manifest.get("action"),
        }

    def list_plugins(self) -> list[dict[str, Any]]:
        with self._lock:
            manifests = list(self._manifests)
            state_map = dict(self._enabled_map)
        items: list[dict[str, Any]] = []
        for m in manifests:
            pid = str(m["id"])
            enabled = state_map.get(pid, bool(m.get("default_enabled", True)))
            items.append(
                {
                    "id": pid,
                    "name": str(m.get("name")),
                    "version": str(m.get("version") or "1.0.0"),
                    "description": str(m.get("description") or ""),
                    "enabled": enabled,
                    "widget": self._render_widget_data(m) if enabled else None,
                }
            )
        return items
