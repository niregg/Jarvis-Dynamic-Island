"""Native Show-Hidden-Icons (Tray) Manager & Boost Engine for Cyber Island (Zero FocusTray Dependency)."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import logging
import os
from pathlib import Path
import threading
import time
from typing import Any
import uuid
import winreg

import psutil

logger = logging.getLogger("cyber_island.tray_boost")

_NOTIFY_ICON_SUBKEY = r"Control Panel\NotifyIconSettings"
_WM_CLOSE = 0x0010
_WM_MOUSEMOVE = 0x0200
_GWL_EXSTYLE = -20
_WS_EX_TOOLWINDOW = 0x00000080
_SPI_SETDESKWALLPAPER = 0x0014
_SPIF_SENDCHANGE = 0x02

_EXCLUDED_NON_TRAY_PROCESSES = frozenset({
    "conhost",
    "cmd",
    "powershell",
    "pwsh",
    "node",
    "python",
    "pythonw",
    "agy",
    "crashpad_handler",
    "cefviewwing",
    "ollama",
    "antigravity ide",
    "code",
    "devenv",
    "dotnet",
    "msbuild",
    "vctip",
    "servicehub.host.dotnet.x64",
    "audiodg",
    "svchost",
    "dllhost",
    "backgroundtaskhost",
    "runtimebroker",
    "sihost",
    "ctfmon",
    "dwm",
    "taskhostw",
    "searchhost",
    "startmenuexperiencehost",
    "shellexperiencehost",
    "textinputhost",
    "widgetservice",
    "widgets",
    "crossdeviceservice",
    "phoneexperiencehost",
    "yourphoneappproxyhost",
    "photos",
    "tabtip",
    "antigravity",
    "language_server",
    "studio64",
    "studio64 - copy",
    "focustray",
})

_KNOWN_TRAY_PROCESSES = frozenset({
    "adobecollabsync",
    "ccxprocess",
    "jusched",
    "jucheck",
    "nahimicnotifsys",
    "onedrive",
    "steam",
    "epicgameslauncher",
    "riotclientservices",
    "vgtray",
    "idman",
    "sharex",
    "everything",
    "dropbox",
    "discord",
    "spotify",
    "honeygain",
    "translucenttb",
    "rainmeter",
    "roundedtb",
    "mlwapp",
    "mumunxmain",
    "ollama app",
    "focustray",
})

_HARD_SYSTEM_PROCESSES = frozenset({
    "explorer",
    "securityhealthsystray",
    "securityhealthservice",
    "msmpeng",
    "shellexperiencehost",
    "searchhost",
    "startmenuexperiencehost",
    "textinputhost",
    "ctfmon",
    "dwm",
    "sihost",
    "taskhostw",
    "runtimebroker",
    "applicationframehost",
    "systemsettings",
    "rtkauduservice64",
    "rtkngui64",
    "ravbg64",
    "wavesvc64",
    "fmservice64",
    "nvcontainer",
    "igfxtray",
    "igfxem",
    "igfxsrvc",
    "oneapp.igcc.winservice",
    "amdrsserv",
    "syntpenh",
    "etdctrl",
    "audiodg",
})

_SOFT_PROTECTED_PROCESSES = frozenset({
    "vgtray",
    "lenovovantage",
    "lenovoutility",
    "nahimicnotifsys",
    "nahimic3",
})

_DESKTOP_OVERLAY_PROCESSES = frozenset({
    "mlwapp",
    "wallpaper32",
    "wallpaper64",
    "lively",
    "rainmeter",
    "translucenttb",
    "roundedtb",
})


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


def evaluate_tray_protection(
    process_name: str,
    exe_path: str,
    pid: int,
    has_active_window: bool,
    current_pid: int | None = None,
    windows_dir: str | None = None,
) -> tuple[bool, bool, str]:
    """Return (is_system_locked, default_protected, reason) matching FocusTray safety rules."""
    cur_pid = current_pid if current_pid is not None else os.getpid()
    if pid == cur_pid:
        return True, True, "Cyber Island (Current App)"

    stem = (process_name or "").removesuffix(".exe").lower()
    if stem in _HARD_SYSTEM_PROCESSES:
        return True, True, "Essential OS / Driver"

    norm = (exe_path or "").strip()
    win_root = (windows_dir or os.environ.get("SystemRoot", r"C:\Windows")).rstrip("\\/")
    norm_lower = norm.lower()
    if norm_lower:
        if norm_lower.startswith(win_root.lower()):
            return True, True, "Windows Core Component"
        file_stem = Path(norm).stem.lower()
        if file_stem in _HARD_SYSTEM_PROCESSES:
            return True, True, "Essential Hardware Driver"
        if "\\driverstore\\" in norm_lower:
            return True, True, "Windows Driver Store"
        if "\\cyber-island\\" in norm_lower:
            return True, True, "Cyber Island (Self-Protected)"

    if stem in _SOFT_PROTECTED_PROCESSES:
        return False, True, "Protected (Anti-Cheat / OEM Utility)"

    if has_active_window:
        return False, True, "Dilindungi (Sedang dipakai di layar)"

    return False, False, "Safe to close"


class TrayBoostService:
    """Inspects overflow/tray apps, manages per-app protections, closes background bloat, and cleans ghost icons."""

    def __init__(self, data_dir: Path) -> None:
        self.state_file = Path(data_dir) / "tray_boost_state.json"
        self._lock = threading.RLock()
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        self._ole32 = ctypes.WinDLL("ole32", use_last_error=True)
        self._dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        self._setup_win32()
        self._overrides: dict[str, bool] = self._load_overrides()

    def _setup_win32(self) -> None:
        u = self._user32
        u.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        u.FindWindowW.restype = wintypes.HWND
        u.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
        u.FindWindowExW.restype = wintypes.HWND
        u.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u.GetClientRect.restype = wintypes.BOOL
        u.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.SendMessageW.restype = ctypes.c_ssize_t
        u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.PostMessageW.restype = wintypes.BOOL
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        u.IsWindowVisible.restype = wintypes.BOOL
        u.IsIconic.argtypes = [wintypes.HWND]
        u.IsIconic.restype = wintypes.BOOL
        u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        u.GetWindowLongW.restype = ctypes.c_long
        u.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        u.GetWindowTextLengthW.restype = ctypes.c_int
        u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u.GetWindowThreadProcessId.restype = wintypes.DWORD
        u.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
        u.SystemParametersInfoW.restype = wintypes.BOOL

        self._shell32.SHGetKnownFolderPath.argtypes = [
            ctypes.POINTER(_GUID), wintypes.DWORD, wintypes.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)
        ]
        self._shell32.SHGetKnownFolderPath.restype = ctypes.c_long
        self._ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
        self._ole32.CoTaskMemFree.restype = None
        self._dwmapi.DwmGetWindowAttribute.argtypes = [
            wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
        ]
        self._dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long

        self._kernel32.ProcessIdToSessionId.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        self._kernel32.ProcessIdToSessionId.restype = wintypes.BOOL

    def _get_session_id(self, pid: int) -> int:
        sid = wintypes.DWORD(0)
        if self._kernel32.ProcessIdToSessionId(pid, ctypes.byref(sid)):
            return int(sid.value)
        return -1

    def _load_overrides(self) -> dict[str, bool]:
        if not self.state_file.is_file():
            return {}
        try:
            raw = json.loads(self.state_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("protected"), dict):
                return {str(k).lower(): bool(v) for k, v in raw["protected"].items()}
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Failed reading %s: %s", self.state_file, exc)
        return {}

    def _save_overrides_unlocked(self) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps({"protected": self._overrides}, indent=2), encoding="utf-8")
        tmp.replace(self.state_file)

    def _resolve_known_folder_path(self, raw_path: str) -> str:
        text = str(raw_path or "").strip().strip('"')
        if not text:
            return ""
        if not text.startswith("{"):
            return os.path.expandvars(text)
        close_idx = text.find("}")
        if close_idx <= 1:
            return text
        guid_str = text[: close_idx + 1]
        try:
            uid = uuid.UUID(guid_str)
        except ValueError:
            return text

        guid_obj = _GUID.from_buffer_copy(uid.bytes_le)
        ptr = ctypes.c_wchar_p()
        try:
            hr = self._shell32.SHGetKnownFolderPath(ctypes.byref(guid_obj), 0, None, ctypes.byref(ptr))
            if hr == 0 and ptr.value:
                rest = text[close_idx + 1 :].lstrip("\\/")
                return str(Path(ptr.value) / rest) if rest else str(ptr.value)
        finally:
            if ptr:
                self._ole32.CoTaskMemFree(ptr)
        return text

    def _load_notify_icon_settings(self) -> dict[str, tuple[str, str, bool]]:
        by_path: dict[str, tuple[str, str, bool]] = {}
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _NOTIFY_ICON_SUBKEY) as root:
                idx = 0
                while True:
                    try:
                        sub_name = winreg.EnumKey(root, idx)
                        idx += 1
                    except OSError:
                        break
                    try:
                        with winreg.OpenKey(root, sub_name) as sub:
                            raw_exe, _ = winreg.QueryValueEx(sub, "ExecutablePath")
                            resolved = self._resolve_known_folder_path(str(raw_exe or ""))
                            if not resolved:
                                continue
                            tooltip = ""
                            try:
                                tip_val, _ = winreg.QueryValueEx(sub, "InitialTooltip")
                                tooltip = str(tip_val or "").strip()
                            except OSError:
                                pass
                            is_promoted = False
                            try:
                                prom_val, _ = winreg.QueryValueEx(sub, "IsPromoted")
                                is_promoted = int(prom_val or 0) == 1
                            except (OSError, ValueError, TypeError):
                                pass
                            key = resolved.lower()
                            if key not in by_path:
                                by_path[key] = (resolved, tooltip, is_promoted)
                    except OSError:
                        continue
        except OSError:
            pass
        return by_path

    def _get_pids_with_visible_windows(self) -> set[int]:
        visible_pids: set[int] = set()
        enum_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _cb(hwnd: int, _lp: int) -> bool:
            # Count any visible or taskbar-minimized app window (hidden-to-tray windows have IsWindowVisible=False)
            if not self._user32.IsWindowVisible(hwnd):
                return True
            if self._user32.GetWindowLongW(hwnd, _GWL_EXSTYLE) & _WS_EX_TOOLWINDOW:
                return True
            cloaked = wintypes.DWORD(0)
            if (
                self._dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) == 0
                and cloaked.value != 0
            ):
                return True
            if self._user32.GetWindowTextLengthW(hwnd) <= 0:
                return True
            pid = wintypes.DWORD(0)
            self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value:
                visible_pids.add(int(pid.value))
            return True

        self._user32.EnumWindows(enum_type(_cb), 0)
        return visible_pids

    def list_tray_apps(self) -> dict[str, Any]:
        notify_map = self._load_notify_icon_settings()
        notify_by_filename: dict[str, tuple[str, str, bool]] = {
            Path(v[0]).name.lower(): v for v in notify_map.values() if v[0]
        }
        visible_pids = self._get_pids_with_visible_windows()
        cur_sid = self._get_session_id(os.getpid())

        grouped: dict[str, dict[str, Any]] = {}
        for proc in psutil.process_iter(["pid", "name", "exe", "memory_info"]):
            try:
                info = proc.info
                pid = int(info["pid"])
                sid = self._get_session_id(pid)
                if sid <= 0 or (cur_sid > 0 and sid != cur_sid):
                    continue
                exe = str(info.get("exe") or "").strip()
                if not exe or not Path(exe).is_file():
                    continue
                pname = str(info.get("name") or Path(exe).name)
                pstem = pname.removesuffix(".exe").lower()
                if pstem in _EXCLUDED_NON_TRAY_PROCESSES:
                    continue
                exe_low = exe.lower()
                fname_low = Path(exe).name.lower()

                entry = notify_map.get(exe_low) or notify_by_filename.get(fname_low)
                is_known = pstem in _KNOWN_TRAY_PROCESSES
                if entry is None and not is_known:
                    continue

                has_win = (pstem not in _DESKTOP_OVERLAY_PROCESSES) and (pid in visible_pids)
                mem = info.get("memory_info")
                ram_mb = float(mem.rss) / (1024.0 * 1024.0) if mem else 0.0
                tooltip = entry[1] if entry else ""
                is_promoted = entry[2] if entry else False

                bucket = grouped.get(exe_low)
                if bucket is None:
                    disp = self._resolve_display_name(tooltip, pstem, exe)
                    grouped[exe_low] = {
                        "pid": pid,
                        "pids": [pid],
                        "process_name": pstem,
                        "display_name": disp,
                        "exe_path": exe,
                        "key": exe_low,
                        "ram_mb": ram_mb,
                        "is_overflow": not is_promoted,
                        "has_visible_window": has_win,
                    }
                else:
                    bucket["pids"].append(pid)
                    bucket["ram_mb"] += ram_mb
                    bucket["has_visible_window"] = bucket["has_visible_window"] or has_win
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, OSError):
                continue

        max_ram = max([b["ram_mb"] for b in grouped.values()] or [1.0])
        items: list[dict[str, Any]] = []
        with self._lock:
            for b in grouped.values():
                sys_locked, default_prot, reason = evaluate_tray_protection(
                    b["process_name"],
                    b["exe_path"],
                    b["pid"],
                    b["has_visible_window"],
                )
                if sys_locked:
                    protected = True
                elif b["key"] in self._overrides:
                    protected = self._overrides[b["key"]]
                    if protected and reason == "Safe to close":
                        reason = "Dilindungi oleh pengguna"
                else:
                    protected = default_prot

                ram_rounded = round(b["ram_mb"], 1)
                bar_pct = round(max(6.0, min(100.0, (b["ram_mb"] / max_ram) * 100.0)), 1)
                items.append({
                    "key": b["key"],
                    "pid": b["pid"],
                    "process_name": b["process_name"],
                    "display_name": b["display_name"],
                    "exe_path": b["exe_path"],
                    "memory_mb": ram_rounded,
                    "ram_pct": bar_pct,
                    "has_visible_window": b["has_visible_window"],
                    "is_overflow_hidden": b["is_overflow"],
                    "is_system_locked": sys_locked,
                    "is_protected": protected,
                    "can_close": not sys_locked and not protected,
                    "protection_reason": reason,
                })

        items.sort(key=lambda i: (i["is_system_locked"] or i["is_protected"], -i["memory_mb"], i["display_name"].lower()))
        safe_items = [i for i in items if i["can_close"]]
        return {
            "items": items,
            "total_count": len(items),
            "safe_count": len(safe_items),
            "safe_ram_mb": round(sum(i["memory_mb"] for i in safe_items), 1),
        }

    def _resolve_display_name(self, tooltip: str, stem: str, exe_path: str) -> str:
        fixed = {
            "explorer": "Windows Explorer",
            "securityhealthsystray": "Windows Security",
            "electron": "Cyber Island",
        }
        if stem in fixed:
            return fixed[stem]
        if tooltip:
            first_line = tooltip.splitlines()[0].strip()
            if 2 <= len(first_line) <= 44:
                return first_line
        file_stem = Path(exe_path).stem
        return file_stem or stem

    def set_protected(self, key: str, protected: bool) -> dict[str, Any]:
        norm = str(key or "").strip().lower()
        if not norm:
            return {"ok": False, "error": "Key aplikasi kosong."}
        with self._lock:
            self._overrides[norm] = bool(protected)
            self._save_overrides_unlocked()
        return {"ok": True, "key": norm, "protected": bool(protected), **self.list_tray_apps()}

    def refresh_system_tray(self) -> None:
        """Sweep WM_MOUSEMOVE across overflow/tray containers so exited icons clear immediately."""
        def _sweep(hwnd: int) -> None:
            if not hwnd:
                return
            rc = wintypes.RECT()
            if not self._user32.GetClientRect(hwnd, ctypes.byref(rc)):
                return
            w = rc.right - rc.left
            h = rc.bottom - rc.top
            if w <= 0 or h <= 0:
                return
            for y in range(4, h, 8):
                for x in range(4, w, 8):
                    lp = (y << 16) | (x & 0xFFFF)
                    self._user32.SendMessageW(hwnd, _WM_MOUSEMOVE, 0, lp)

        shell_tray = self._user32.FindWindowW("Shell_TrayWnd", None)
        if shell_tray:
            tray_notify = self._user32.FindWindowExW(shell_tray, 0, "TrayNotifyWnd", None)
            if tray_notify:
                sys_pager = self._user32.FindWindowExW(tray_notify, 0, "SysPager", None)
                tb = (
                    self._user32.FindWindowExW(sys_pager, 0, "ToolbarWindow32", None)
                    if sys_pager
                    else self._user32.FindWindowExW(tray_notify, 0, "ToolbarWindow32", None)
                )
                _sweep(tb)

        overflow = self._user32.FindWindowW("NotifyIconOverflowWindow", None)
        if overflow:
            _sweep(self._user32.FindWindowExW(overflow, 0, "ToolbarWindow32", None))

        xaml_overflow = self._user32.FindWindowW("TopLevelWindowForOverflowXamlIsland", None)
        if xaml_overflow:
            bridge = self._user32.FindWindowExW(
                xaml_overflow, 0, "Windows.UI.Composition.DesktopWindowContentBridge", None
            )
            _sweep(bridge or xaml_overflow)

    def _restore_desktop_wallpaper(self) -> None:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as k:
                path_val, _ = winreg.QueryValueEx(k, "Wallpaper")
                wp = str(path_val or "")
                if wp and Path(wp).is_file():
                    self._user32.SystemParametersInfoW(_SPI_SETDESKWALLPAPER, 0, wp, _SPIF_SENDCHANGE)
        except OSError:
            pass

    def _close_target_processes(self, exe_path: str, process_name: str, refresh_ui: bool = True) -> tuple[bool, float, str | None]:
        target_exe_low = str(exe_path or "").strip().lower()
        target_stem = (process_name or "").removesuffix(".exe").lower()

        targets: list[psutil.Process] = []
        freed_mb = 0.0
        for proc in psutil.process_iter(["pid", "name", "exe", "memory_info"]):
            try:
                pexe = str(proc.info.get("exe") or "").strip().lower()
                pstem = str(proc.info.get("name") or "").removesuffix(".exe").lower()
                if target_exe_low:
                    match = (pexe == target_exe_low)
                else:
                    match = (pstem == target_stem)
                if not match:
                    continue
                if proc.pid == os.getpid() or "\\cyber-island\\" in pexe:
                    continue
                mem = proc.info.get("memory_info")
                if mem:
                    freed_mb += float(mem.rss) / (1024.0 * 1024.0)
                targets.append(proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
                continue

        if not targets:
            return True, 0.0, None

        target_pids = {p.pid for p in targets}
        enum_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _post_close_cb(hwnd: int, _lp: int) -> bool:
            pid = wintypes.DWORD(0)
            self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if int(pid.value) in target_pids:
                self._user32.PostMessageW(hwnd, _WM_CLOSE, 0, 0)
            return True

        self._user32.EnumWindows(enum_type(_post_close_cb), 0)
        time.sleep(0.35)

        access_denied = False
        for proc in targets:
            try:
                if proc.is_running():
                    proc.terminate()
            except psutil.NoSuchProcess:
                pass
            except psutil.AccessDenied:
                access_denied = True

        _, alive = psutil.wait_procs(targets, timeout=0.6)
        for proc in alive:
            try:
                proc.kill()
            except psutil.NoSuchProcess:
                pass
            except psutil.AccessDenied:
                access_denied = True

        if access_denied and len(alive) == len(targets):
            return False, 0.0, "Akses ditolak — aplikasi membutuhkan izin Administrator."

        if refresh_ui:
            self.refresh_system_tray()
            if target_stem in _DESKTOP_OVERLAY_PROCESSES:
                self._restore_desktop_wallpaper()

        return True, round(freed_mb, 1), None

    def close_tray_app(self, key_or_name: str, exe_path: str = "") -> dict[str, Any]:
        snapshot = self.list_tray_apps()
        norm_key = str(key_or_name or "").strip().lower()
        target = next(
            (i for i in snapshot["items"] if i["key"] == norm_key or i["process_name"] == norm_key),
            None,
        )
        if not target:
            return {"ok": False, "error": "Aplikasi tray tidak ditemukan."}
        if target["is_system_locked"] or target["is_protected"]:
            return {"ok": False, "error": "Aplikasi ini dilindungi dan tidak bisa ditutup."}

        ok, freed, err = self._close_target_processes(target["exe_path"], target["process_name"], refresh_ui=True)
        if not ok:
            return {"ok": False, "error": err or "Gagal menutup aplikasi."}
        return {
            "ok": True,
            "closed_name": target["display_name"],
            "freed_mb": freed,
            **self.list_tray_apps(),
        }

    def run_boost(self) -> dict[str, Any]:
        snapshot = self.list_tray_apps()
        safe_targets = [i for i in snapshot["items"] if i["can_close"]]
        closed_count = 0
        freed_total = 0.0
        closed_names: list[str] = []
        closed_overlays = False

        for item in safe_targets:
            ok, freed, _ = self._close_target_processes(item["exe_path"], item["process_name"], refresh_ui=False)
            if ok:
                closed_count += 1
                freed_total += freed if freed > 0 else float(item["memory_mb"])
                closed_names.append(item["display_name"])
                if item["process_name"] in _DESKTOP_OVERLAY_PROCESSES:
                    closed_overlays = True

        if closed_count > 0:
            self.refresh_system_tray()
            if closed_overlays:
                self._restore_desktop_wallpaper()

        freed_total = round(freed_total, 1)
        msg = (
            f"Tray Boost: {closed_count} app ditutup (~{freed_total:.1f} MB RAM dibebaskan)."
            if closed_count > 0
            else "Tray sudah bersih — tidak ada hidden icon aman yang perlu ditutup."
        )
        return {
            "ok": True,
            "action": "tray_boost",
            "closed": closed_count,
            "freed_mb": freed_total,
            "closed_apps": closed_names,
            "message": msg,
        }
