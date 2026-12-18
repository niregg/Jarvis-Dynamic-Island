"""Native Live Video & Image Wallpaper Engine Service for Cyber Island (Zero MLWapp Dependency)."""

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

logger = logging.getLogger("cyber_island.live_wallpaper")

_VIDEO_EXTS = frozenset({".mp4", ".webm", ".mov", ".mkv", ".m4v"})
_IMAGE_EXTS = frozenset({".gif", ".jpg", ".jpeg", ".png", ".webp"})
_SUPPORTED_EXTS = _VIDEO_EXTS | _IMAGE_EXTS
_FIT_MODES = frozenset({"cover", "contain", "fill"})

_GWL_STYLE = -16
_GWL_EXSTYLE = -20
_WS_POPUP = 0x80000000
_WS_CAPTION = 0x00C00000
_WS_THICKFRAME = 0x00040000
_WS_MINIMIZEBOX = 0x00020000
_WS_MAXIMIZEBOX = 0x00010000
_WS_SYSMENU = 0x00080000
_WS_FRAME_STRIP = _WS_POPUP | _WS_CAPTION | _WS_THICKFRAME | _WS_SYSMENU | _WS_MINIMIZEBOX | _WS_MAXIMIZEBOX
_WS_CHILD = 0x40000000
_WS_CLIPSIBLINGS = 0x04000000
_WS_CLIPCHILDREN = 0x02000000
_WS_EX_TOOLWINDOW = 0x00000080
_WS_EX_NOACTIVATE = 0x08000000
_WS_EX_APPWINDOW = 0x00040000
_WS_EX_EDGE_STRIP = 0x00060301  # WS_EX_DLGMODALFRAME | WS_EX_WINDOWEDGE | WS_EX_CLIENTEDGE | WS_EX_STATICEDGE | APPWINDOW

_SWP_NOSIZE = 0x0001
_SWP_NOMOVE = 0x0002
_SWP_NOZORDER = 0x0004
_SWP_NOACTIVATE = 0x0010
_SWP_FRAMECHANGED = 0x0020
_SWP_SHOWWINDOW = 0x0040

_SPI_SETDESKWALLPAPER = 0x0014
_SPI_GETDESKWALLPAPER = 0x0073
_SPIF_SENDCHANGE = 0x02

_IGNORED_CLASSES = frozenset({
    "Progman",
    "WorkerW",
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "Windows.UI.Core.CoreWindow",
})

_DEFAULT_STATE: dict[str, Any] = {
    "enabled": True,
    "startup_enabled": True,
    "active_path": "",
    "custom_paths": [],
    "speed": 0.7,
    "volume": 35,
    "muted": True,
    "fit": "cover",
    "pos_x": 50,
    "pos_y": 50,
    "dim": 0,
    "pause_on_fullscreen": True,
    "pause_on_battery": True,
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


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def _clamp_int(val: Any, lo: int, hi: int, default: int) -> int:
    try:
        return max(lo, min(hi, int(round(float(val)))))
    except (TypeError, ValueError):
        return default


def _clamp_float(val: Any, lo: float, hi: float, default: float) -> float:
    try:
        return round(max(lo, min(hi, float(val))), 2)
    except (TypeError, ValueError):
        return default


def _clean_media_name(path: Path) -> str:
    stem = path.stem
    for prefix in ("mylivewallpapers.com-", "mylivewallpapers-com-"):
        if stem.lower().startswith(prefix):
            stem = stem[len(prefix):]
            break
    return stem.replace("-", " ").replace("_", " ").strip() or path.name


class LiveWallpaperService:
    """Manages local live wallpapers, playback settings, WorkerW attachment, and smart pause detection."""

    def __init__(self, wallpapers_dir: Path, data_dir: Path, native_exe: Path | None = None) -> None:
        self.wallpapers_dir = Path(wallpapers_dir)
        self.wallpapers_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = Path(data_dir) / "wallpaper_state.json"
        if native_exe is None:
            native_exe = Path(__file__).resolve().parent.parent / "native" / "wallpaper" / "CyberWallpaper.exe"
        self.native_exe = Path(native_exe)

        self._lock = threading.RLock()
        self._revision = 1
        self._stop_event = threading.Event()
        self._watcher_thread: threading.Thread | None = None
        self._last_reg_tuple: tuple[Any, ...] | None = None

        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        self._setup_win32()

        self._state = self._load_or_init_state()

    def _setup_win32(self) -> None:
        u = self._user32
        u.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        u.FindWindowW.restype = wintypes.HWND
        u.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
        u.FindWindowExW.restype = wintypes.HWND
        u.SendMessageTimeoutW.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
            wintypes.UINT, wintypes.UINT, ctypes.POINTER(wintypes.DWORD),
        ]
        u.SendMessageTimeoutW.restype = ctypes.c_ssize_t
        u.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
        u.SetParent.restype = wintypes.HWND
        u.GetParent.argtypes = [wintypes.HWND]
        u.GetParent.restype = wintypes.HWND
        u.IsWindow.argtypes = [wintypes.HWND]
        u.IsWindow.restype = wintypes.BOOL
        u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        u.GetWindowLongW.restype = ctypes.c_long
        u.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        u.SetWindowLongW.restype = ctypes.c_long
        u.SetWindowPos.argtypes = [
            wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, wintypes.UINT,
        ]
        u.SetWindowPos.restype = wintypes.BOOL
        u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u.GetWindowRect.restype = wintypes.BOOL
        u.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
        u.MonitorFromPoint.restype = wintypes.HANDLE
        u.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_MONITORINFO)]
        u.GetMonitorInfoW.restype = wintypes.BOOL
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        u.IsWindowVisible.restype = wintypes.BOOL
        u.IsIconic.argtypes = [wintypes.HWND]
        u.IsIconic.restype = wintypes.BOOL
        u.IsZoomed.argtypes = [wintypes.HWND]
        u.IsZoomed.restype = wintypes.BOOL
        u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetClassNameW.restype = ctypes.c_int
        u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowTextW.restype = ctypes.c_int
        u.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
        u.SystemParametersInfoW.restype = wintypes.BOOL
        u.InvalidateRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT), wintypes.BOOL]
        u.InvalidateRect.restype = wintypes.BOOL

        self._dwmapi.DwmGetWindowAttribute.argtypes = [
            wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
        ]
        self._dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long

        self._k32.GetSystemPowerStatus.argtypes = [ctypes.POINTER(_SYSTEM_POWER_STATUS)]
        self._k32.GetSystemPowerStatus.restype = wintypes.BOOL
        self._k32.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        self._k32.OpenMutexW.restype = wintypes.HANDLE
        self._k32.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        self._k32.OpenEventW.restype = wintypes.HANDLE
        self._k32.SetEvent.argtypes = [wintypes.HANDLE]
        self._k32.SetEvent.restype = wintypes.BOOL
        self._k32.CloseHandle.argtypes = [wintypes.HANDLE]
        self._k32.CloseHandle.restype = wintypes.BOOL

    def _try_import_legacy_mlwapp(self, state: dict[str, Any]) -> None:
        """One-time migration of active wallpaper & settings from HKCU\\Software\\mylivewallpapers."""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\mylivewallpapers\MLWapp2") as root_k:
                # Enumerate Video\<monitor> entries looking for valid media paths
                try:
                    with winreg.OpenKey(root_k, "Video") as vid_k:
                        idx = 0
                        while True:
                            try:
                                sub_name = winreg.EnumKey(vid_k, idx)
                                idx += 1
                            except OSError:
                                break
                            if sub_name == "0":
                                continue
                            with winreg.OpenKey(vid_k, sub_name) as mon_k:
                                try:
                                    path_val, _ = winreg.QueryValueEx(mon_k, "Path")
                                except OSError:
                                    continue
                                candidate = str(path_val or "").strip()
                                if not candidate or not Path(candidate).is_file():
                                    continue
                                state["active_path"] = candidate
                                for reg_name, fn in (
                                    ("Speed", lambda v: state.__setitem__("speed", _clamp_float(float(v) / 100.0, 0.25, 2.0, 0.7))),
                                    ("Volume", lambda v: state.__setitem__("volume", _clamp_int(v, 0, 100, 35))),
                                    ("PosX", lambda v: state.__setitem__("pos_x", _clamp_int(v, 0, 100, 50))),
                                    ("PosY", lambda v: state.__setitem__("pos_y", _clamp_int(v, 0, 100, 50))),
                                    ("BlackOverlay", lambda v: state.__setitem__("dim", _clamp_int(v, 0, 80, 0))),
                                    ("VideoSize", lambda v: state.__setitem__("fit", {0: "cover", 1: "contain", 2: "fill"}.get(int(v), "cover"))),
                                ):
                                    try:
                                        val, _ = winreg.QueryValueEx(mon_k, reg_name)
                                        fn(val)
                                    except (OSError, ValueError, TypeError):
                                        pass
                                if "BOE" in sub_name.upper():
                                    break
                except OSError:
                    pass
        except OSError:
            pass

    def _load_or_init_state(self) -> dict[str, Any]:
        state = json.loads(json.dumps(_DEFAULT_STATE))
        if self.state_file.is_file():
            try:
                loaded = json.loads(self.state_file.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    state["enabled"] = bool(loaded.get("enabled", True))
                    state["startup_enabled"] = bool(loaded.get("startup_enabled", True))
                    state["active_path"] = str(loaded.get("active_path") or "")
                    custom = loaded.get("custom_paths")
                    state["custom_paths"] = [str(p) for p in custom] if isinstance(custom, list) else []
                    state["speed"] = _clamp_float(loaded.get("speed"), 0.25, 2.0, 0.7)
                    state["volume"] = _clamp_int(loaded.get("volume"), 0, 100, 35)
                    state["muted"] = bool(loaded.get("muted", True))
                    fit = str(loaded.get("fit") or "cover").lower()
                    state["fit"] = fit if fit in _FIT_MODES else "cover"
                    state["pos_x"] = _clamp_int(loaded.get("pos_x"), 0, 100, 50)
                    state["pos_y"] = _clamp_int(loaded.get("pos_y"), 0, 100, 50)
                    state["dim"] = _clamp_int(loaded.get("dim"), 0, 80, 0)
                    state["pause_on_fullscreen"] = bool(loaded.get("pause_on_fullscreen", True))
                    state["pause_on_battery"] = bool(loaded.get("pause_on_battery", True))
                    return state
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("Failed reading %s, resetting defaults: %s", self.state_file, exc)
        else:
            self._try_import_legacy_mlwapp(state)
            self._save_state_unlocked(state)
        return state

    def _save_state_unlocked(self, state: dict[str, Any]) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.state_file)

    def _discover_items_unlocked(self) -> list[dict[str, Any]]:
        seen: set[str] = set()
        items: list[dict[str, Any]] = []
        active_norm = str(Path(self._state["active_path"]).resolve()).lower() if self._state["active_path"] else ""
        custom_set = {str(Path(p).resolve()).lower() for p in self._state.get("custom_paths", []) if p}

        def _add_candidate(p: Path, source: str) -> None:
            if not p.is_file() or p.suffix.lower() not in _SUPPORTED_EXTS:
                return
            try:
                resolved = p.resolve()
            except OSError:
                resolved = p
            norm = str(resolved).lower()
            if norm in seen:
                return
            seen.add(norm)
            ext = resolved.suffix.lower()
            items.append({
                "path": str(resolved),
                "file_url": resolved.as_uri(),
                "name": _clean_media_name(resolved),
                "filename": resolved.name,
                "ext": ext.lstrip(".").upper(),
                "media_type": "video" if ext in _VIDEO_EXTS else "image",
                "source": source,
                "active": norm == active_norm,
                "removable": norm in custom_set and source == "custom",
            })

        if self._state["active_path"]:
            _add_candidate(Path(self._state["active_path"]), "active")

        for p_str in self._state.get("custom_paths", []):
            if p_str:
                _add_candidate(Path(p_str), "custom")

        if self.wallpapers_dir.exists():
            for entry in sorted(self.wallpapers_dir.iterdir(), key=lambda p: p.name.lower()):
                _add_candidate(entry, "library")

        downloads = Path.home() / "Downloads"
        if downloads.exists():
            for entry in sorted(downloads.iterdir(), key=lambda p: p.name.lower()):
                if entry.name.lower().startswith("mylivewallpapers"):
                    _add_candidate(entry, "mlwapp")

        for sub in (Path.home() / "Videos" / "Wallpapers", Path.home() / "Pictures" / "Wallpapers"):
            if sub.exists():
                for entry in sorted(sub.iterdir(), key=lambda p: p.name.lower()):
                    _add_candidate(entry, "library")

        # Fallback: pick first available wallpaper if none active yet
        if items and not active_norm:
            self._state["active_path"] = items[0]["path"]
            items[0]["active"] = True
            self._save_state_unlocked(self._state)

        return items

    def _find_workerw(self) -> int:
        progman = self._user32.FindWindowW("Progman", None)
        if not progman:
            return 0
        res = wintypes.DWORD(0)
        self._user32.SendMessageTimeoutW(progman, 0x052C, 0x0000000D, 0x00000001, 0, 1000, ctypes.byref(res))

        workerw = 0
        enum_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _enum_cb(top_hwnd: int, _lp: int) -> bool:
            nonlocal workerw
            if self._user32.FindWindowExW(top_hwnd, 0, "SHELLDLL_DefView", None):
                candidate = self._user32.FindWindowExW(0, top_hwnd, "WorkerW", None)
                if candidate:
                    workerw = int(candidate)
                    return False
            return True

        self._user32.EnumWindows(enum_type(_enum_cb), 0)
        if not workerw:
            # Windows 11 24H2 fallback: WorkerW can reside directly as a child of Progman
            child_w = self._user32.FindWindowExW(progman, 0, "WorkerW", None)
            if child_w:
                workerw = int(child_w)
        return workerw

    def attach_hwnd(self, hwnd: int) -> dict[str, Any]:
        if not hwnd:
            return {"ok": False, "error": "HWND wallpaper kosong."}
        workerw = self._find_workerw()
        if not workerw:
            return {"ok": False, "error": "WorkerW desktop layer tidak ditemukan."}

        self._user32.SetParent(hwnd, workerw)

        style = self._user32.GetWindowLongW(hwnd, _GWL_STYLE)
        style = (style & ~_WS_FRAME_STRIP) | _WS_CHILD | _WS_CLIPSIBLINGS | _WS_CLIPCHILDREN
        self._user32.SetWindowLongW(hwnd, _GWL_STYLE, style)

        ex_style = self._user32.GetWindowLongW(hwnd, _GWL_EXSTYLE)
        ex_style = (ex_style | _WS_EX_TOOLWINDOW | _WS_EX_NOACTIVATE) & ~_WS_EX_EDGE_STRIP
        self._user32.SetWindowLongW(hwnd, _GWL_EXSTYLE, ex_style)

        wrc = wintypes.RECT()
        self._user32.GetWindowRect(workerw, ctypes.byref(wrc))

        mon = self._user32.MonitorFromPoint(wintypes.POINT(0, 0), 1)
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if mon and self._user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
            x = mi.rcMonitor.left - wrc.left
            y = mi.rcMonitor.top - wrc.top
            w = mi.rcMonitor.right - mi.rcMonitor.left
            h = mi.rcMonitor.bottom - mi.rcMonitor.top
        else:
            x, y = 0, 0
            w = max(800, wrc.right - wrc.left)
            h = max(600, wrc.bottom - wrc.top)

        self._user32.SetWindowPos(
            hwnd,
            0,
            x,
            y,
            w,
            h,
            _SWP_NOACTIVATE | _SWP_FRAMECHANGED | _SWP_SHOWWINDOW,
        )
        return {"ok": True, "workerw": workerw, "rect": [x, y, w, h]}

    def refresh_desktop_wallpaper(self) -> dict[str, Any]:
        buf = ctypes.create_unicode_buffer(260)
        if self._user32.SystemParametersInfoW(_SPI_GETDESKWALLPAPER, 260, buf, 0) and buf.value:
            self._user32.SystemParametersInfoW(_SPI_SETDESKWALLPAPER, 0, buf.value, _SPIF_SENDCHANGE)
        progman = self._user32.FindWindowW("Progman", None)
        if progman:
            self._user32.InvalidateRect(progman, None, True)
        workerw = self._find_workerw()
        if workerw:
            self._user32.InvalidateRect(workerw, None, True)
        return {"ok": True, "wallpaper": buf.value}

    def _should_pause_unlocked(self) -> tuple[bool, str]:
        if not self._state.get("enabled", True):
            return True, "disabled"

        if self._state.get("pause_on_battery", True):
            sps = _SYSTEM_POWER_STATUS()
            if self._k32.GetSystemPowerStatus(ctypes.byref(sps)) and sps.SystemStatusFlag == 1:
                return True, "battery"

        if not self._state.get("pause_on_fullscreen", True):
            return False, ""

        mon = self._user32.MonitorFromPoint(wintypes.POINT(0, 0), 1)
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if not mon or not self._user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
            return False, ""
        mon_w = max(1, mi.rcMonitor.right - mi.rcMonitor.left)
        mon_h = max(1, mi.rcMonitor.bottom - mi.rcMonitor.top)

        paused = False
        enum_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _check_win(hwnd: int, _lp: int) -> bool:
            nonlocal paused
            if not self._user32.IsWindowVisible(hwnd) or self._user32.IsIconic(hwnd):
                return True
            ex = self._user32.GetWindowLongW(hwnd, _GWL_EXSTYLE)
            if ex & _WS_EX_TOOLWINDOW:
                return True
            cls_buf = ctypes.create_unicode_buffer(64)
            self._user32.GetClassNameW(hwnd, cls_buf, 64)
            if cls_buf.value in _IGNORED_CLASSES:
                return True

            cloaked = wintypes.DWORD(0)
            if (
                self._dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) == 0
                and cloaked.value != 0
            ):
                return True

            title_buf = ctypes.create_unicode_buffer(96)
            self._user32.GetWindowTextW(hwnd, title_buf, 96)
            title = title_buf.value
            if not title or title.endswith("Skin") or title in {"Cyber Island", "Cyber Island Live Wallpaper"}:
                return True

            if self._user32.IsZoomed(hwnd):
                paused = True
                return False

            rc = wintypes.RECT()
            if self._user32.GetWindowRect(hwnd, ctypes.byref(rc)):
                w = rc.right - rc.left
                h = rc.bottom - rc.top
                if w >= mon_w * 0.96 and h >= mon_h * 0.94:
                    paused = True
                    return False
            return True

        self._user32.EnumWindows(enum_type(_check_win), 0)
        return (True, "fullscreen") if paused else (False, "")

    def _is_attached_to_workerw(self, hwnd: int) -> bool:
        if not hwnd or not self._user32.IsWindow(hwnd):
            return False
        parent = int(self._user32.GetParent(hwnd) or 0)
        if not parent or not self._user32.IsWindow(parent):
            return False
        cls_buf = ctypes.create_unicode_buffer(64)
        self._user32.GetClassNameW(parent, cls_buf, 64)
        return cls_buf.value == "WorkerW"

    def get_runtime(self, hwnd: int = 0) -> dict[str, Any]:
        with self._lock:
            active_str = str(self._state.get("active_path") or "")
            active_file = Path(active_str) if active_str else None
            exists = bool(active_file and active_file.is_file())
            if not exists:
                items = self._discover_items_unlocked()
                active_str = self._state.get("active_path") or ""
                active_file = Path(active_str) if active_str else None
                exists = bool(active_file and active_file.is_file())

            paused, pause_reason = self._should_pause_unlocked()
            ext = active_file.suffix.lower() if active_file else ""
            attached = self._is_attached_to_workerw(hwnd) if hwnd else True
            native_active = self.is_native_available() and self._is_native_alive()
            return {
                "enabled": bool(self._state["enabled"]) and exists,
                "has_media": exists,
                "attached": attached,
                "native_active": native_active,
                "active_path": str(active_file) if exists and active_file else "",
                "file_url": active_file.resolve().as_uri() if exists and active_file else "",
                "media_type": "video" if ext in _VIDEO_EXTS else ("image" if ext in _IMAGE_EXTS else "none"),
                "paused": paused,
                "pause_reason": pause_reason,
                "speed": self._state["speed"],
                "volume": self._state["volume"],
                "muted": bool(self._state["muted"]),
                "fit": self._state["fit"],
                "pos_x": self._state["pos_x"],
                "pos_y": self._state["pos_y"],
                "dim": self._state["dim"],
                "revision": self._revision,
            }

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            items = self._discover_items_unlocked()
            runtime = self.get_runtime()
            return {
                "wallpapers_dir": str(self.wallpapers_dir),
                "enabled": bool(self._state["enabled"]),
                "startup_enabled": bool(self._state["startup_enabled"]),
                "active_path": runtime["active_path"],
                "media_type": runtime["media_type"],
                "paused": runtime["paused"],
                "pause_reason": runtime["pause_reason"],
                "speed": self._state["speed"],
                "volume": self._state["volume"],
                "muted": bool(self._state["muted"]),
                "fit": self._state["fit"],
                "pos_x": self._state["pos_x"],
                "pos_y": self._state["pos_y"],
                "dim": self._state["dim"],
                "pause_on_fullscreen": bool(self._state["pause_on_fullscreen"]),
                "pause_on_battery": bool(self._state["pause_on_battery"]),
                "items": items,
            }

    def update(self, patch: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(patch, dict):
            return {"ok": False, "error": "Payload wallpaper tidak valid."}
        with self._lock:
            if "enabled" in patch:
                self._state["enabled"] = bool(patch["enabled"])
            if "startup_enabled" in patch:
                self._state["startup_enabled"] = bool(patch["startup_enabled"])
            if "active_path" in patch and patch["active_path"]:
                cand = Path(str(patch["active_path"]).strip())
                if cand.is_file() and cand.suffix.lower() in _SUPPORTED_EXTS:
                    self._state["active_path"] = str(cand.resolve())
            if "speed" in patch and patch["speed"] is not None:
                self._state["speed"] = _clamp_float(patch["speed"], 0.25, 2.0, self._state["speed"])
            if "volume" in patch and patch["volume"] is not None:
                self._state["volume"] = _clamp_int(patch["volume"], 0, 100, self._state["volume"])
            if "muted" in patch:
                self._state["muted"] = bool(patch["muted"])
            if patch.get("fit") in _FIT_MODES:
                self._state["fit"] = str(patch["fit"])
            if "pos_x" in patch and patch["pos_x"] is not None:
                self._state["pos_x"] = _clamp_int(patch["pos_x"], 0, 100, self._state["pos_x"])
            if "pos_y" in patch and patch["pos_y"] is not None:
                self._state["pos_y"] = _clamp_int(patch["pos_y"], 0, 100, self._state["pos_y"])
            if "dim" in patch and patch["dim"] is not None:
                self._state["dim"] = _clamp_int(patch["dim"], 0, 80, self._state["dim"])
            if "pause_on_fullscreen" in patch:
                self._state["pause_on_fullscreen"] = bool(patch["pause_on_fullscreen"])
            if "pause_on_battery" in patch:
                self._state["pause_on_battery"] = bool(patch["pause_on_battery"])

            self._revision += 1
            self._save_state_unlocked(self._state)
            self._sync_native_unlocked()
            return {"ok": True, "status": self.get_status()}

    def add_media(self, path_str: str, activate: bool = True) -> dict[str, Any]:
        cand = Path(str(path_str or "").strip())
        if not cand.is_file() or cand.suffix.lower() not in _SUPPORTED_EXTS:
            return {"ok": False, "error": "File tidak ditemukan atau format belum didukung (.mp4/.webm/.mov/.mkv/.gif/.png/.jpg/.webp)."}

        resolved = str(cand.resolve())
        with self._lock:
            customs = list(self._state.get("custom_paths", []))
            if not any(str(Path(p).resolve()).lower() == resolved.lower() for p in customs if p):
                customs.append(resolved)
                self._state["custom_paths"] = customs
            if activate:
                self._state["active_path"] = resolved
                self._state["enabled"] = True
            self._revision += 1
            self._save_state_unlocked(self._state)
            self._sync_native_unlocked()
            return {"ok": True, "status": self.get_status()}

    def remove_media(self, path_str: str) -> dict[str, Any]:
        target_norm = str(Path(path_str).resolve()).lower() if path_str else ""
        with self._lock:
            self._state["custom_paths"] = [
                p for p in self._state.get("custom_paths", [])
                if p and str(Path(p).resolve()).lower() != target_norm
            ]
            if self._state.get("active_path") and str(Path(self._state["active_path"]).resolve()).lower() == target_norm:
                self._state["active_path"] = ""
            self._revision += 1
            self._save_state_unlocked(self._state)
            self._sync_native_unlocked()
            return {"ok": True, "status": self.get_status()}

    def is_native_available(self) -> bool:
        return self.native_exe.is_file()

    def _is_native_alive(self) -> bool:
        h = self._k32.OpenMutexW(0x00100000, False, r"Local\CyberIslandWallpaperAlive")
        if h:
            self._k32.CloseHandle(h)
            return True
        return False

    def _pulse_native_event(self, event_name: str) -> bool:
        h = self._k32.OpenEventW(0x001F0003, False, event_name)
        if not h:
            return False
        try:
            return bool(self._k32.SetEvent(h))
        finally:
            self._k32.CloseHandle(h)

    def _write_native_registry_unlocked(self, paused: bool) -> None:
        fit_map = {"cover": 0, "contain": 1, "fill": 2}
        active_path = str(self._state.get("active_path") or "")
        enabled = 1 if (self._state.get("enabled") and active_path and Path(active_path).is_file()) else 0
        payload = (
            enabled,
            1 if paused else 0,
            1 if self._state.get("muted", True) else 0,
            int(self._state.get("volume", 35)),
            int(round(float(self._state.get("speed", 0.7)) * 100)),
            fit_map.get(str(self._state.get("fit", "cover")), 0),
            int(self._state.get("pos_x", 50)),
            int(self._state.get("pos_y", 50)),
            int(self._state.get("dim", 0)),
            active_path,
        )
        if payload == self._last_reg_tuple:
            return
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, r"Software\CyberIsland\Wallpaper", 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "Enabled", 0, winreg.REG_DWORD, payload[0])
            winreg.SetValueEx(key, "Paused", 0, winreg.REG_DWORD, payload[1])
            winreg.SetValueEx(key, "Muted", 0, winreg.REG_DWORD, payload[2])
            winreg.SetValueEx(key, "Volume", 0, winreg.REG_DWORD, payload[3])
            winreg.SetValueEx(key, "SpeedX100", 0, winreg.REG_DWORD, payload[4])
            winreg.SetValueEx(key, "Fit", 0, winreg.REG_DWORD, payload[5])
            winreg.SetValueEx(key, "PosX", 0, winreg.REG_DWORD, payload[6])
            winreg.SetValueEx(key, "PosY", 0, winreg.REG_DWORD, payload[7])
            winreg.SetValueEx(key, "Dim", 0, winreg.REG_DWORD, payload[8])
            winreg.SetValueEx(key, "MediaPath", 0, winreg.REG_SZ, payload[9])
        self._last_reg_tuple = payload
        self._pulse_native_event(r"Local\CyberIslandWallpaperSync")

    def _launch_native_process_unlocked(self) -> None:
        if self._is_native_alive():
            return
        try:
            subprocess.Popen(
                [str(self.native_exe)],
                cwd=str(self.native_exe.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as exc:
            logger.warning("Failed launching CyberWallpaper.exe: %s", exc)

    def _sync_native_unlocked(self) -> None:
        if not self.is_native_available():
            return
        paused, _ = self._should_pause_unlocked()
        self._write_native_registry_unlocked(paused)
        if self._state.get("enabled") and self._state.get("active_path"):
            self._launch_native_process_unlocked()
            if not self._watcher_thread or not self._watcher_thread.is_alive():
                self._stop_event.clear()
                self._watcher_thread = threading.Thread(
                    target=self._native_watcher_loop,
                    name="cyber_wallpaper_watcher",
                    daemon=True,
                )
                self._watcher_thread.start()
        elif self._is_native_alive():
            self._pulse_native_event(r"Local\CyberIslandWallpaperQuit")

    def _native_watcher_loop(self) -> None:
        last_launch_ts = 0.0
        while not self._stop_event.is_set():
            with self._lock:
                if not self._state.get("enabled") or not self.is_native_available():
                    break
                paused, _ = self._should_pause_unlocked()
                self._write_native_registry_unlocked(paused)
                if self._state.get("active_path") and not self._is_native_alive():
                    now = time.monotonic()
                    if now - last_launch_ts >= 2.0:
                        last_launch_ts = now
                        self._launch_native_process_unlocked()
            self._stop_event.wait(0.6)

    def stop(self) -> None:
        self._stop_event.set()
        if self._watcher_thread and self._watcher_thread.is_alive():
            self._watcher_thread.join(timeout=1.5)
        self._watcher_thread = None
        if self._is_native_alive():
            self._pulse_native_event(r"Local\CyberIslandWallpaperQuit")

    def on_boot(self) -> None:
        with self._lock:
            if not self._state.get("startup_enabled", True) and self._state.get("enabled"):
                self._state["enabled"] = False
                self._revision += 1
                self._save_state_unlocked(self._state)
            self._sync_native_unlocked()

    def open_wallpapers_folder(self) -> dict[str, Any]:
        self.wallpapers_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(self.wallpapers_dir))
            return {"ok": True, "path": str(self.wallpapers_dir)}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
