"""Native Windows 11 Taskbar Appearance Service powered by CyberTaskbarTAP.dll (zero TranslucentTB dependency)."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import logging
import os
from pathlib import Path
import subprocess
import threading
import time
from typing import Any
import winreg

logger = logging.getLogger("cyber_island.native_taskbar")

_REG_SUBKEY = r"Software\CyberIsland\Taskbar"
_ALIVE_MUTEX = r"Local\CyberIslandTaskbarTapAlive"
_SYNC_EVENT = r"Local\CyberIslandTaskbarSync"

_ACCENT_TO_INT: dict[str, int] = {
    "normal": 0,
    "opaque": 1,
    "clear": 2,
    "blur": 3,
    "acrylic": 4,
}
_VALID_ACCENTS = frozenset(_ACCENT_TO_INT.keys())
_RULE_KEYS = (
    "visible_window_appearance",
    "maximized_window_appearance",
    "start_opened_appearance",
    "search_opened_appearance",
    "task_view_opened_appearance",
    "battery_saver_appearance",
)

_IGNORED_WINDOW_CLASSES = frozenset({
    "Progman",
    "WorkerW",
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "Windows.UI.Core.CoreWindow",
    "CyberIslandSkinWindow",
})

_DEFAULT_STATE: dict[str, Any] = {
    "enabled": True,
    "startup_enabled": True,
    "desktop": {
        "accent": "clear",
        "rgb": "#000000",
        "alpha": 0,
        "show_line": False,
    },
    "rules": {
        "visible_window_appearance": {
            "enabled": False,
            "accent": "acrylic",
            "rgb": "#10141c",
            "alpha": 55,
            "show_line": True,
        },
        "maximized_window_appearance": {
            "enabled": False,
            "accent": "opaque",
            "rgb": "#0d1117",
            "alpha": 92,
            "show_line": True,
        },
        "start_opened_appearance": {
            "enabled": False,
            "accent": "acrylic",
            "rgb": "#0f141e",
            "alpha": 67,
            "show_line": False,
        },
        "search_opened_appearance": {
            "enabled": False,
            "accent": "acrylic",
            "rgb": "#0f141e",
            "alpha": 67,
            "show_line": False,
        },
        "task_view_opened_appearance": {
            "enabled": False,
            "accent": "blur",
            "rgb": "#0a0e14",
            "alpha": 43,
            "show_line": False,
        },
        "battery_saver_appearance": {
            "enabled": False,
            "accent": "opaque",
            "rgb": "#0c0f14",
            "alpha": 96,
            "show_line": False,
        },
    },
}


class _SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("SystemStatusFlag", ctypes.c_ubyte),
        ("BatteryLifeTime", wintypes.DWORD),
        ("BatteryFullLifeTime", wintypes.DWORD),
    ]


def _clamp_pct(val: Any, default: int = 0) -> int:
    try:
        return max(0, min(100, int(round(float(val)))))
    except (TypeError, ValueError):
        return default


def _normalize_rgb(raw: Any, fallback: str = "#000000") -> str:
    text = str(raw or "").strip().lstrip("#")
    if len(text) == 3 and all(c in "0123456789abcdefABCDEF" for c in text):
        text = "".join(c * 2 for c in text)
    if len(text) == 6 and all(c in "0123456789abcdefABCDEF" for c in text):
        return f"#{text.lower()}"
    return fallback


def _to_abgr(rgb_hex: str, alpha_pct: int) -> int:
    cleaned = _normalize_rgb(rgb_hex).lstrip("#")
    r = int(cleaned[0:2], 16)
    g = int(cleaned[2:4], 16)
    b = int(cleaned[4:6], 16)
    pct = _clamp_pct(alpha_pct, 0)
    a = max(0, min(255, int(round(pct * 255.0 / 100.0))))
    return (a << 24) | (b << 16) | (g << 8) | r


def _parse_legacy_hex(color_str: Any) -> tuple[str, int]:
    cleaned = str(color_str or "").strip().lstrip("#")
    if len(cleaned) == 8:
        try:
            r = int(cleaned[0:2], 16)
            g = int(cleaned[2:4], 16)
            b = int(cleaned[4:6], 16)
            a_byte = int(cleaned[6:8], 16)
            return f"#{r:02x}{g:02x}{b:02x}", _clamp_pct(a_byte * 100.0 / 255.0, 0)
        except ValueError:
            pass
    elif len(cleaned) == 6:
        return _normalize_rgb(cleaned), 0
    return "#000000", 0


class NativeTaskbarService:
    """Controls Windows 11 taskbar appearance natively via XAML TAP + SetWindowCompositionAttribute."""

    def __init__(self, data_dir: Path, native_dir: Path | None = None) -> None:
        self._data_dir = Path(data_dir)
        self._state_path = self._data_dir / "taskbar_state.json"
        if native_dir is None:
            native_dir = Path(__file__).resolve().parent.parent / "native" / "taskbar_tap"
        self._native_dir = Path(native_dir)
        self._dll_path = self._native_dir / "CyberTaskbarTAP.dll"
        self._inject_exe = self._native_dir / "CyberTaskbarInject.exe"

        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._watcher_thread: threading.Thread | None = None
        self._last_pushed: tuple[int, int, int, int] | None = None
        self._active_rule: str = "desktop"

        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        self._setup_win32_signatures()

        self._state = self._load_or_init_state()

    def _setup_win32_signatures(self) -> None:
        self._k32.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        self._k32.OpenMutexW.restype = wintypes.HANDLE
        self._k32.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        self._k32.OpenEventW.restype = wintypes.HANDLE
        self._k32.SetEvent.argtypes = [wintypes.HANDLE]
        self._k32.SetEvent.restype = wintypes.BOOL
        self._k32.CloseHandle.argtypes = [wintypes.HANDLE]
        self._k32.CloseHandle.restype = wintypes.BOOL
        self._k32.GetSystemPowerStatus.argtypes = [ctypes.POINTER(_SYSTEM_POWER_STATUS)]
        self._k32.GetSystemPowerStatus.restype = wintypes.BOOL
        self._k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self._k32.OpenProcess.restype = wintypes.HANDLE
        self._k32.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
        ]
        self._k32.QueryFullProcessImageNameW.restype = wintypes.BOOL

        self._user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        self._user32.FindWindowW.restype = wintypes.HWND
        self._user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self._user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        self._user32.GetForegroundWindow.argtypes = []
        self._user32.GetForegroundWindow.restype = wintypes.HWND
        self._user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self._user32.GetClassNameW.restype = ctypes.c_int
        self._user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self._user32.GetWindowTextW.restype = ctypes.c_int
        self._user32.IsWindowVisible.argtypes = [wintypes.HWND]
        self._user32.IsWindowVisible.restype = wintypes.BOOL
        self._user32.IsIconic.argtypes = [wintypes.HWND]
        self._user32.IsIconic.restype = wintypes.BOOL
        self._user32.IsZoomed.argtypes = [wintypes.HWND]
        self._user32.IsZoomed.restype = wintypes.BOOL
        self._user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        self._user32.GetWindowLongW.restype = ctypes.c_long
        self._user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        self._user32.GetAncestor.restype = wintypes.HWND

        self._dwmapi.DwmGetWindowAttribute.argtypes = [
            wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
        ]
        self._dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long

    def _copy_default_state(self) -> dict[str, Any]:
        return json.loads(json.dumps(_DEFAULT_STATE))

    def _try_import_legacy_ttb_settings(self, state: dict[str, Any]) -> None:
        """One-time migration of prior TranslucentTB visual preferences when first creating taskbar_state.json."""
        local_app = os.environ.get("LOCALAPPDATA", "")
        if not local_app:
            return
        candidates = sorted(Path(local_app, "Packages").glob("*TranslucentTB*"))
        for pkg in candidates:
            cfg = pkg / "LocalState" / "settings.json"
            if not cfg.is_file():
                continue
            try:
                raw = json.loads(cfg.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            desk = raw.get("desktop_appearance")
            if isinstance(desk, dict):
                acc = str(desk.get("accent") or "").strip().lower()
                if acc in _VALID_ACCENTS:
                    state["desktop"]["accent"] = acc
                rgb, alpha = _parse_legacy_hex(desk.get("color"))
                state["desktop"]["rgb"] = rgb
                state["desktop"]["alpha"] = alpha
                if "show_line" in desk:
                    state["desktop"]["show_line"] = bool(desk["show_line"])
            for rule_key in _RULE_KEYS:
                src = raw.get(rule_key)
                if not isinstance(src, dict):
                    continue
                dst = state["rules"][rule_key]
                if "enabled" in src:
                    dst["enabled"] = bool(src["enabled"])
                acc = str(src.get("accent") or "").strip().lower()
                if acc in _VALID_ACCENTS:
                    dst["accent"] = acc
                rgb, alpha = _parse_legacy_hex(src.get("color"))
                dst["rgb"] = rgb
                dst["alpha"] = alpha
                if "show_line" in src:
                    dst["show_line"] = bool(src["show_line"])
            break

    def _normalize_appearance(self, raw: Any, fallback: dict[str, Any], include_enabled: bool) -> dict[str, Any]:
        src = raw if isinstance(raw, dict) else {}
        acc = str(src.get("accent") or fallback["accent"]).strip().lower()
        if acc not in _VALID_ACCENTS:
            acc = fallback["accent"]
        out: dict[str, Any] = {
            "accent": acc,
            "rgb": _normalize_rgb(src.get("rgb"), fallback["rgb"]),
            "alpha": _clamp_pct(src.get("alpha", fallback["alpha"]), fallback["alpha"]),
            "show_line": bool(src.get("show_line", fallback["show_line"])),
        }
        if include_enabled:
            out["enabled"] = bool(src.get("enabled", fallback.get("enabled", False)))
        return out

    def _load_or_init_state(self) -> dict[str, Any]:
        state = self._copy_default_state()
        if self._state_path.is_file():
            try:
                loaded = json.loads(self._state_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    state["enabled"] = bool(loaded.get("enabled", True))
                    state["startup_enabled"] = bool(loaded.get("startup_enabled", True))
                    state["desktop"] = self._normalize_appearance(
                        loaded.get("desktop"), _DEFAULT_STATE["desktop"], include_enabled=False
                    )
                    loaded_rules = loaded.get("rules") if isinstance(loaded.get("rules"), dict) else {}
                    for key in _RULE_KEYS:
                        state["rules"][key] = self._normalize_appearance(
                            loaded_rules.get(key), _DEFAULT_STATE["rules"][key], include_enabled=True
                        )
                    return state
            except (OSError, ValueError) as exc:
                logger.warning("Failed reading %s, resetting defaults: %s", self._state_path, exc)
        else:
            self._try_import_legacy_ttb_settings(state)
            self._save_state_unlocked(state)
        return state

    def _save_state_unlocked(self, state: dict[str, Any]) -> None:
        self._data_dir.mkdir(parents=True, exist_ok=True)
        tmp = self._state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        tmp.replace(self._state_path)

    def _is_native_built(self) -> bool:
        return self._dll_path.is_file() and self._inject_exe.is_file()

    def _is_tap_alive(self) -> bool:
        h = self._k32.OpenMutexW(0x00100000, False, _ALIVE_MUTEX)
        if h:
            self._k32.CloseHandle(h)
            return True
        return False

    def _get_explorer_pid(self) -> int | None:
        hwnd = self._user32.FindWindowW("Shell_TrayWnd", None)
        if not hwnd:
            return None
        pid = wintypes.DWORD(0)
        self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return int(pid.value) if pid.value else None

    def _pulse_sync_event(self) -> bool:
        h = self._k32.OpenEventW(0x001F0003, False, _SYNC_EVENT)
        if not h:
            return False
        try:
            return bool(self._k32.SetEvent(h))
        finally:
            self._k32.CloseHandle(h)

    def _write_registry_config(self, enabled: bool, appearance: dict[str, Any]) -> tuple[int, int, int, int]:
        acc_int = _ACCENT_TO_INT.get(appearance.get("accent", "clear"), 2)
        abgr = _to_abgr(appearance.get("rgb", "#000000"), int(appearance.get("alpha", 0)))
        show_line = 1 if appearance.get("show_line") else 0
        en_int = 1 if enabled else 0

        key_tuple = (en_int, acc_int, abgr, show_line)
        if key_tuple == self._last_pushed:
            return key_tuple

        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _REG_SUBKEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "Enabled", 0, winreg.REG_DWORD, en_int)
            winreg.SetValueEx(key, "Accent", 0, winreg.REG_DWORD, acc_int)
            winreg.SetValueEx(key, "ColorABGR", 0, winreg.REG_DWORD, abgr)
            winreg.SetValueEx(key, "ShowLine", 0, winreg.REG_DWORD, show_line)

        self._last_pushed = key_tuple
        self._pulse_sync_event()
        return key_tuple

    def _ensure_tap_injected(self) -> tuple[bool, str | None]:
        if not self._is_native_built():
            return False, "Komponen native CyberTaskbarTAP.dll / CyberTaskbarInject.exe tidak ditemukan."
        if self._is_tap_alive():
            return True, None
        if not self._user32.FindWindowW("Shell_TrayWnd", None):
            return False, "Windows Explorer taskbar (Shell_TrayWnd) belum siap."

        try:
            res = subprocess.run(
                [str(self._inject_exe)],
                cwd=str(self._native_dir),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=6,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return False, f"Gagal injeksi taskbar TAP: {exc}"

        if res.returncode != 0:
            err_detail = (res.stdout or res.stderr or "").strip()
            return False, f"CyberTaskbarInject gagal (code {res.returncode}): {err_detail}"

        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if self._is_tap_alive():
                return True, None
            time.sleep(0.08)
        return False, "Injeksi selesai tetapi TAP worker tidak aktif."

    def _get_process_name(self, hwnd: int) -> str:
        pid = wintypes.DWORD(0)
        self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return ""
        hproc = self._k32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not hproc:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(260)
            size = wintypes.DWORD(260)
            if self._k32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(size)):
                return Path(buf.value).name.lower()
            return ""
        finally:
            self._k32.CloseHandle(hproc)

    def _get_window_class(self, hwnd: int) -> str:
        buf = ctypes.create_unicode_buffer(128)
        self._user32.GetClassNameW(hwnd, buf, 128)
        return buf.value

    def _get_window_title(self, hwnd: int) -> str:
        buf = ctypes.create_unicode_buffer(128)
        self._user32.GetWindowTextW(hwnd, buf, 128)
        return buf.value

    def _evaluate_active_rule_unlocked(self) -> tuple[str, dict[str, Any]]:
        rules = self._state["rules"]
        desktop = self._state["desktop"]

        fg = self._user32.GetForegroundWindow()
        if fg:
            proc_name = self._get_process_name(fg)
            cls_name = self._get_window_class(fg)
            title = self._get_window_title(fg)

            if rules["task_view_opened_appearance"]["enabled"]:
                if cls_name == "MultitaskingViewFrame" or (
                    cls_name == "Windows.UI.Core.CoreWindow" and "task view" in title.lower()
                ):
                    return "task_view_opened_appearance", rules["task_view_opened_appearance"]

            if rules["search_opened_appearance"]["enabled"]:
                if proc_name in {"searchhost.exe", "searchapp.exe", "searchui.exe"}:
                    return "search_opened_appearance", rules["search_opened_appearance"]

            if rules["start_opened_appearance"]["enabled"]:
                if proc_name in {"startmenuexperiencehost.exe", "shellexperiencehost.exe"} and (
                    cls_name == "Windows.UI.Core.CoreWindow"
                ):
                    return "start_opened_appearance", rules["start_opened_appearance"]

        if rules["maximized_window_appearance"]["enabled"] or rules["visible_window_appearance"]["enabled"]:
            found_maximized = False
            found_visible = False

            enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

            def _on_window(hwnd: int, _lp: int) -> bool:
                nonlocal found_maximized, found_visible
                if not self._user32.IsWindowVisible(hwnd) or self._user32.IsIconic(hwnd):
                    return True
                exstyle = self._user32.GetWindowLongW(hwnd, -20)
                if exstyle & 0x00000080:  # WS_EX_TOOLWINDOW
                    return True
                cls_name = self._get_window_class(hwnd)
                if cls_name in _IGNORED_WINDOW_CLASSES:
                    return True
                cloaked = wintypes.DWORD(0)
                if (
                    self._dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) == 0
                    and cloaked.value != 0
                ):
                    return True
                # Ignore Cyber Island's own transparent overlays or desktop widgets
                title = self._get_window_title(hwnd)
                if not title or title.endswith("Skin") or title in {"Cyber Island", "Cyber Island Live Wallpaper"}:
                    return True

                found_visible = True
                if self._user32.IsZoomed(hwnd):
                    found_maximized = True
                    return False
                return True

            cb = enum_proc_type(_on_window)
            self._user32.EnumWindows(cb, 0)

            if found_maximized and rules["maximized_window_appearance"]["enabled"]:
                return "maximized_window_appearance", rules["maximized_window_appearance"]
            if found_visible and rules["visible_window_appearance"]["enabled"]:
                return "visible_window_appearance", rules["visible_window_appearance"]

        if rules["battery_saver_appearance"]["enabled"]:
            sps = _SYSTEM_POWER_STATUS()
            if self._k32.GetSystemPowerStatus(ctypes.byref(sps)) and sps.SystemStatusFlag == 1:
                return "battery_saver_appearance", rules["battery_saver_appearance"]

        return "desktop", desktop

    def _start_watcher_unlocked(self) -> None:
        if self._watcher_thread and self._watcher_thread.is_alive():
            return
        self._stop_event.clear()
        self._watcher_thread = threading.Thread(
            target=self._watcher_loop,
            name="cyber_taskbar_watcher",
            daemon=True,
        )
        self._watcher_thread.start()

    def _watcher_loop(self) -> None:
        last_alive_check = 0.0
        while not self._stop_event.is_set():
            now = time.monotonic()
            with self._lock:
                enabled = bool(self._state["enabled"])
                any_rule = any(bool(self._state["rules"][k]["enabled"]) for k in _RULE_KEYS)

                if enabled:
                    if now - last_alive_check >= 1.5:
                        last_alive_check = now
                        if not self._is_tap_alive():
                            self._last_pushed = None
                            self._write_registry_config(True, self._state["desktop"])
                            self._ensure_tap_injected()

                    if any_rule:
                        rule_name, target_app = self._evaluate_active_rule_unlocked()
                        self._active_rule = rule_name
                        self._write_registry_config(True, target_app)
                    else:
                        self._active_rule = "desktop"
                        self._write_registry_config(True, self._state["desktop"])

            self._stop_event.wait(0.25 if any_rule else 1.2)

    def auto_boot(self) -> dict[str, Any]:
        """Called once on Cyber Island backend startup to apply taskbar transparency automatically."""
        with self._lock:
            if not self._state.get("startup_enabled", True):
                return self.get_status()
            return self.set_running(bool(self._state.get("enabled", True)))

    def stop(self) -> None:
        """Stops dynamic watcher and restores default Windows 11 taskbar on clean Cyber Island exit."""
        self._stop_event.set()
        thread = self._watcher_thread
        if thread and thread.is_alive():
            thread.join(timeout=2.0)
        self._watcher_thread = None

        with self._lock:
            if self._is_tap_alive():
                self._last_pushed = None
                self._write_registry_config(False, _DEFAULT_STATE["desktop"])

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            tap_alive = self._is_tap_alive()
            enabled = bool(self._state["enabled"])
            desk = self._state["desktop"]
            return {
                "installed": self._is_native_built(),
                "engine": "native_xaml_tap",
                "running": enabled and tap_alive,
                "enabled": enabled,
                "pid": self._get_explorer_pid() if tap_alive else None,
                "startup_enabled": bool(self._state["startup_enabled"]),
                "hide_tray": False,
                "active_rule": self._active_rule if (enabled and tap_alive) else "normal",
                "desktop": {
                    "accent": desk["accent"],
                    "rgb": desk["rgb"],
                    "alpha": desk["alpha"],
                    "blur_radius": 0.0,
                    "show_line": desk["show_line"],
                    "show_peek": True,
                },
                "rules": json.loads(json.dumps(self._state["rules"])),
            }

    def set_running(self, enabled: bool) -> dict[str, Any]:
        with self._lock:
            self._state["enabled"] = bool(enabled)
            self._save_state_unlocked(self._state)
            self._last_pushed = None

            if enabled:
                rule_name, target_app = self._evaluate_active_rule_unlocked()
                self._active_rule = rule_name
                self._write_registry_config(True, target_app)
                self._start_watcher_unlocked()
                ok, err = self._ensure_tap_injected()
                if not ok:
                    status = self.get_status()
                    return {"ok": False, "error": err, "status": status}
                # Push once more after initial inject so first attach picks up latest rule cleanly
                self._last_pushed = None
                self._write_registry_config(True, target_app)
            else:
                self._active_rule = "normal"
                self._write_registry_config(False, self._state["desktop"])

            status = self.get_status()
            return {"ok": True, "status": status}

    def set_startup_enabled(self, enabled: bool) -> dict[str, Any]:
        with self._lock:
            self._state["startup_enabled"] = bool(enabled)
            self._save_state_unlocked(self._state)
            status = self.get_status()
            return {"ok": True, "status": status}

    def update_settings(self, patch: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(patch, dict):
            return {"ok": False, "error": "Payload update tidak valid."}

        with self._lock:
            if "desktop" in patch and isinstance(patch["desktop"], dict):
                self._state["desktop"] = self._normalize_appearance(
                    {**self._state["desktop"], **patch["desktop"]},
                    self._state["desktop"],
                    include_enabled=False,
                )

            if "rules" in patch and isinstance(patch["rules"], dict):
                for key, val in patch["rules"].items():
                    if key in _RULE_KEYS and isinstance(val, dict):
                        self._state["rules"][key] = self._normalize_appearance(
                            {**self._state["rules"][key], **val},
                            self._state["rules"][key],
                            include_enabled=True,
                        )

            self._save_state_unlocked(self._state)

            if self._state["enabled"]:
                rule_name, target_app = self._evaluate_active_rule_unlocked()
                self._active_rule = rule_name
                self._last_pushed = None
                self._write_registry_config(True, target_app)
                self._start_watcher_unlocked()
                if not self._is_tap_alive():
                    ok, err = self._ensure_tap_injected()
                    if not ok:
                        status = self.get_status()
                        return {"ok": False, "error": err, "status": status}
            else:
                self._last_pushed = None
                self._write_registry_config(False, self._state["desktop"])

            status = self.get_status()
            return {"ok": True, "status": status}
