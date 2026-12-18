"""Hardware telemetry (NVML RTX 3050, CPU/RAM/Net sparklines), Win32 Windows, Volume & App Launcher."""

from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any

import psutil


class SystemMonitor:
    """Monitors CPU, RAM, Network, NVML GPU, Win32 open apps, and Windows master audio."""

    def __init__(self, history_len: int = 40, tray_boost_svc: Any = None) -> None:
        self.last_net = psutil.net_io_counters()
        self.last_time = time.time()
        self.tray_boost_svc = tray_boost_svc
        self.cpu_history: deque[float] = deque([0.0] * history_len, maxlen=history_len)
        self.down_history: deque[float] = deque([0.0] * history_len, maxlen=history_len)
        self.up_history: deque[float] = deque([0.0] * history_len, maxlen=history_len)

        self._nvml_lock = threading.Lock()
        self._nvml = None
        self._gpu_handle = None
        self._gpu_name = "NVIDIA GPU"
        self._last_gpu_temp: int | None = None
        self._gpu_cache: tuple[float, dict[str, Any]] | None = None
        self._init_nvml()

        self._last_active_ts: dict[int, float] = {}
        self._last_user_fg_hwnd: int = 0
        psutil.cpu_percent(interval=None)

    def _init_nvml(self) -> None:
        try:
            import pynvml

            pynvml.nvmlInit()
            if pynvml.nvmlDeviceGetCount() > 0:
                handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                raw_name = pynvml.nvmlDeviceGetName(handle)
                self._gpu_name = (
                    raw_name.decode("utf-8", errors="replace")
                    if isinstance(raw_name, bytes)
                    else str(raw_name)
                )
                self._gpu_handle = handle
                self._nvml = pynvml
        except Exception:
            self._nvml = None
            self._gpu_handle = None

    def shutdown(self) -> None:
        with self._nvml_lock:
            if self._nvml is not None:
                try:
                    self._nvml.nvmlShutdown()
                except Exception:
                    pass
                self._nvml = None
                self._gpu_handle = None

    def get_gpu_stats(self, min_interval: float = 1.5) -> dict[str, Any]:
        now = time.monotonic()
        if self._gpu_cache is not None:
            cached_ts, cached_val = self._gpu_cache
            ttl = max(min_interval, 6.0 if cached_val.get("sleeping") else min_interval)
            if (now - cached_ts) < ttl:
                return cached_val

        with self._nvml_lock:
            if self._nvml is None or self._gpu_handle is None:
                self._init_nvml()
            if self._nvml is None or self._gpu_handle is None:
                return {
                    "available": False,
                    "sleeping": False,
                    "name": "No NVIDIA GPU",
                    "temp": 0,
                    "usage": 0,
                    "mem_used_mb": 0,
                    "mem_total_mb": 0,
                    "power_w": 0.0,
                }

            temp: int | None = None
            try:
                temp = int(
                    self._nvml.nvmlDeviceGetTemperature(
                        self._gpu_handle, self._nvml.NVML_TEMPERATURE_GPU
                    )
                )
            except Exception:
                try:
                    self._gpu_handle = self._nvml.nvmlDeviceGetHandleByIndex(0)
                    temp = int(
                        self._nvml.nvmlDeviceGetTemperature(
                            self._gpu_handle, self._nvml.NVML_TEMPERATURE_GPU
                        )
                    )
                except Exception:
                    temp = None

            if temp is None:
                res = {
                    "available": True,
                    "sleeping": True,
                    "name": self._gpu_name,
                    "temp": self._last_gpu_temp or 0,
                    "usage": 0,
                    "mem_used_mb": 0,
                    "mem_total_mb": 0,
                    "power_w": 0.0,
                }
                self._gpu_cache = (now, res)
                return res

            self._last_gpu_temp = temp

            usage = 0
            try:
                util = self._nvml.nvmlDeviceGetUtilizationRates(self._gpu_handle)
                usage = int(util.gpu)
            except Exception:
                usage = 0

            mem_used_mb = 0
            mem_total_mb = 0
            try:
                mem = self._nvml.nvmlDeviceGetMemoryInfo(self._gpu_handle)
                mem_used_mb = round(mem.used / (1024 * 1024))
                mem_total_mb = round(mem.total / (1024 * 1024))
            except Exception:
                pass

            power_w = 0.0
            try:
                power_w = round(
                    self._nvml.nvmlDeviceGetPowerUsage(self._gpu_handle) / 1000.0, 1
                )
            except Exception:
                power_w = 0.0

            res = {
                "available": True,
                "sleeping": False,
                "name": self._gpu_name,
                "temp": temp,
                "usage": usage,
                "mem_used_mb": mem_used_mb,
                "mem_total_mb": mem_total_mb,
                "power_w": power_w,
            }
            self._gpu_cache = (now, res)
            return res

    def get_metrics(self, gpu_min_interval: float = 1.5) -> dict[str, Any]:
        now = time.time()
        dt = max(now - self.last_time, 0.1)
        current_net = psutil.net_io_counters()

        down_speed = max(
            0.0, (current_net.bytes_recv - self.last_net.bytes_recv) / dt / 1024.0
        )
        up_speed = max(
            0.0, (current_net.bytes_sent - self.last_net.bytes_sent) / dt / 1024.0
        )

        self.last_net = current_net
        self.last_time = now

        cpu_percent = round(float(psutil.cpu_percent(interval=None)), 1)
        ram = psutil.virtual_memory()
        gpu = self.get_gpu_stats(min_interval=gpu_min_interval)

        self.cpu_history.append(cpu_percent)
        self.down_history.append(round(down_speed, 1))
        self.up_history.append(round(up_speed, 1))

        return {
            "cpu": {
                "usage": cpu_percent,
                "cores": psutil.cpu_count(logical=False) or 0,
                "threads": psutil.cpu_count(logical=True) or 0,
                "history": list(self.cpu_history),
            },
            "ram": {
                "usage": round(float(ram.percent), 1),
                "used_gb": round(ram.used / (1024**3), 1),
                "total_gb": round(ram.total / (1024**3), 1),
            },
            "gpu": gpu,
            "network": {
                "down_kbps": round(down_speed, 1),
                "up_kbps": round(up_speed, 1),
                "total_down_mb": round(current_net.bytes_recv / (1024**2), 1),
                "total_up_mb": round(current_net.bytes_sent / (1024**2), 1),
                "down_history": list(self.down_history),
                "up_history": list(self.up_history),
            },
        }

    def get_recent_apps(self, limit: int = 10) -> list[dict[str, Any]]:
        """Return real visible desktop windows ordered by recent foreground activity."""
        import win32con
        import win32gui
        import win32process

        fg_hwnd = win32gui.GetForegroundWindow()
        now = time.time()
        ignored_titles = {"Program Manager", "Cyber Island", "Windows Input Experience"}
        if fg_hwnd:
            fg_title = (win32gui.GetWindowText(fg_hwnd) or "").strip()
            if fg_title and fg_title not in ignored_titles:
                self._last_user_fg_hwnd = fg_hwnd
                self._last_active_ts[fg_hwnd] = now

        active_hwnd = self._last_user_fg_hwnd or fg_hwnd
        apps: list[dict[str, Any]] = []
        seen_pids: set[int] = set()

        def _enum_cb(hwnd: int, _: Any) -> bool:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            if win32gui.GetWindow(hwnd, win32con.GW_OWNER) != 0:
                return True
            ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
            if ex_style & win32con.WS_EX_TOOLWINDOW:
                return True
            title = (win32gui.GetWindowText(hwnd) or "").strip()
            if not title or title in ignored_titles:
                return True

            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
            except Exception:
                return True
            if pid <= 0 or pid in seen_pids:
                return True
            seen_pids.add(pid)

            app_name = "App"
            ram_mb = 0.0
            try:
                proc = psutil.Process(pid)
                app_name = proc.name().removesuffix(".exe").removesuffix(".EXE")
                if app_name.lower() in {"applicationframehost", "textinputhost", "shellexperiencehost"}:
                    return True
                ram_mb = round(proc.memory_info().rss / (1024**2), 1)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

            apps.append(
                {
                    "hwnd": int(hwnd),
                    "pid": int(pid),
                    "app_name": app_name,
                    "title": title[:72],
                    "ram_mb": ram_mb,
                    "is_active": hwnd == active_hwnd,
                    "last_active": self._last_active_ts.get(hwnd, 0.0),
                }
            )
            return True

        try:
            win32gui.EnumWindows(_enum_cb, None)
        except Exception:
            return []

        apps.sort(
            key=lambda item: (
                1 if item["is_active"] else 0,
                item["last_active"],
                item["ram_mb"],
            ),
            reverse=True,
        )
        for item in apps:
            item.pop("last_active", None)
        return apps[:limit]

    def focus_window(self, hwnd: int) -> bool:
        """Restore and bring a target Win32 window to the foreground."""
        import win32api
        import win32con
        import win32gui
        import win32process

        if not hwnd or not win32gui.IsWindow(hwnd):
            return False

        try:
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            else:
                win32gui.ShowWindow(hwnd, win32con.SW_SHOW)

            fg_hwnd = win32gui.GetForegroundWindow()
            cur_tid = win32api.GetCurrentThreadId()
            fg_tid, _ = (
                win32process.GetWindowThreadProcessId(fg_hwnd)
                if fg_hwnd
                else (0, 0)
            )
            attached = False
            if fg_tid and fg_tid != cur_tid:
                try:
                    win32process.AttachThreadInput(fg_tid, cur_tid, True)
                    attached = True
                except Exception:
                    attached = False
            try:
                win32gui.BringWindowToTop(hwnd)
                win32gui.SetForegroundWindow(hwnd)
            finally:
                if attached:
                    try:
                        win32process.AttachThreadInput(fg_tid, cur_tid, False)
                    except Exception:
                        pass
            self._last_active_ts[hwnd] = time.time()
            return True
        except Exception:
            return False

    def get_active_window_info(self) -> dict[str, str]:
        """Return app name and title for the current non-Cyber-Island foreground window."""
        import win32gui
        import win32process

        ignored_titles = {"Program Manager", "Cyber Island", "Windows Input Experience"}
        try:
            fg_hwnd = win32gui.GetForegroundWindow()
            title = (win32gui.GetWindowText(fg_hwnd) or "").strip() if fg_hwnd else ""
            if (not title or title in ignored_titles) and self._last_user_fg_hwnd:
                if win32gui.IsWindow(self._last_user_fg_hwnd):
                    fg_hwnd = self._last_user_fg_hwnd
                    title = (win32gui.GetWindowText(fg_hwnd) or "").strip()
            if not fg_hwnd or not title or title in ignored_titles:
                return {"app_name": "", "title": ""}

            app_name = ""
            try:
                _, pid = win32process.GetWindowThreadProcessId(fg_hwnd)
                if pid > 0:
                    app_name = psutil.Process(pid).name().removesuffix(".exe").removesuffix(".EXE")
            except Exception:
                app_name = ""
            return {"app_name": app_name, "title": title[:90]}
        except Exception:
            return {"app_name": "", "title": ""}

    def is_fullscreen_active(self) -> bool:
        """Detect whether the current non-Cyber-Island foreground window covers its entire monitor."""
        import win32api
        import win32gui

        ignored = {"Program Manager", "Cyber Island", "Windows Input Experience", ""}
        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd or not win32gui.IsWindowVisible(hwnd):
                return False
            title = (win32gui.GetWindowText(hwnd) or "").strip()
            if title in ignored:
                return False
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            mon = win32api.MonitorFromWindow(hwnd, 2)
            mon_rect = win32api.GetMonitorInfo(mon)["Monitor"]
            return (
                left <= mon_rect[0] + 2
                and top <= mon_rect[1] + 2
                and right >= mon_rect[2] - 2
                and bottom >= mon_rect[3] - 2
            )
        except Exception:
            return False

    def quick_action(self, action: str) -> dict[str, Any]:
        """Execute safe built-in Windows quick actions without shell injection."""
        act = (action or "").strip().lower()
        try:
            if act == "screenshot":
                os.startfile("ms-screenclip:")
                return {"ok": True, "action": act}
            if act == "sound_settings":
                os.startfile("ms-settings:sound")
                return {"ok": True, "action": act}
            if act == "display_settings":
                os.startfile("ms-settings:display")
                return {"ok": True, "action": act}
            if act == "taskmgr":
                return self.open_app("taskmgr")
            if act == "lock":
                ok = bool(ctypes.windll.user32.LockWorkStation())
                return {"ok": ok, "action": act}
            if act == "tray_boost":
                if self.tray_boost_svc is None:
                    return {"ok": False, "action": act, "error": "TrayBoostService belum siap."}
                return self.tray_boost_svc.run_boost()
            return {"ok": False, "error": f"Aksi cepat tidak dikenal: {action}"}
        except Exception as exc:
            return {"ok": False, "action": act, "error": str(exc)}

    def _get_endpoint_volume(self):
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        devices = AudioUtilities.GetSpeakers()
        if hasattr(devices, "EndpointVolume"):
            return devices.EndpointVolume
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return interface.QueryInterface(IAudioEndpointVolume)

    def _co_init_mta(self) -> bool:
        """Initialize COM in MTA mode to stay compatible with WinRT async calls."""
        import sys

        if not hasattr(sys, "coinit_flags"):
            sys.coinit_flags = 0  # COINIT_MULTITHREADED before first import comtypes
        import comtypes

        try:
            comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
            return True
        except OSError:
            return False

    def get_audio_peak(self) -> float:
        """Read live Windows Core Audio master output peak amplitude (0.0..1.0)."""
        initialized = self._co_init_mta()
        import comtypes
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioMeterInformation

        try:
            dev = AudioUtilities.GetSpeakers()
            raw_dev = getattr(dev, "_dev", dev)
            iface = raw_dev.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None)
            meter = iface.QueryInterface(IAudioMeterInformation)
            peak = float(meter.GetPeakValue())
            return round(max(0.0, min(1.0, peak)), 3)
        except Exception:
            return 0.0
        finally:
            if initialized:
                comtypes.CoUninitialize()

    def get_volume(self) -> dict[str, Any]:
        initialized = self._co_init_mta()
        import comtypes
        try:
            vol = self._get_endpoint_volume()
            level = round(float(vol.GetMasterVolumeLevelScalar()) * 100)
            muted = bool(vol.GetMute())
            return {"ok": True, "level": level, "muted": muted}
        except Exception as exc:
            return {"ok": False, "level": 0, "muted": False, "error": str(exc)}
        finally:
            if initialized:
                comtypes.CoUninitialize()

    def set_volume(
        self, level: int | None = None, mute_toggle: bool = False, mute: bool | None = None
    ) -> dict[str, Any]:
        initialized = self._co_init_mta()
        import comtypes
        try:
            vol = self._get_endpoint_volume()
            if level is not None:
                clamped = max(0, min(100, int(level)))
                vol.SetMasterVolumeLevelScalar(clamped / 100.0, None)
                if clamped > 0 and mute is None and not mute_toggle:
                    vol.SetMute(0, None)
            if mute is not None:
                vol.SetMute(1 if mute else 0, None)
            elif mute_toggle:
                current_mute = bool(vol.GetMute())
                vol.SetMute(0 if current_mute else 1, None)

            return {
                "ok": True,
                "level": round(float(vol.GetMasterVolumeLevelScalar()) * 100),
                "muted": bool(vol.GetMute()),
            }
        except Exception as exc:
            return {"ok": False, "level": 0, "muted": False, "error": str(exc)}
        finally:
            if initialized:
                comtypes.CoUninitialize()

    def get_audio_sessions(self) -> list[dict[str, Any]]:
        """List active Windows per-application audio sessions for the mixer."""
        initialized = self._co_init_mta()
        import comtypes
        from pycaw.pycaw import AudioUtilities

        ignored = {"audiodg.exe", "cyber-island.exe", "system"}
        grouped: dict[str, dict[str, Any]] = {}
        try:
            for sess in AudioUtilities.GetAllSessions():
                proc = getattr(sess, "Process", None)
                vol = getattr(sess, "SimpleAudioVolume", None)
                if proc is None or vol is None:
                    continue
                try:
                    proc_name = proc.name()
                except Exception:
                    continue
                key = proc_name.lower()
                if not key or key in ignored:
                    continue
                level = round(float(vol.GetMasterVolume()) * 100)
                muted = bool(vol.GetMute())
                if key not in grouped:
                    grouped[key] = {
                        "process": proc_name,
                        "app_name": proc_name.removesuffix(".exe").removesuffix(".EXE"),
                        "level": level,
                        "muted": muted,
                    }
            return sorted(grouped.values(), key=lambda item: item["app_name"].lower())[:8]
        except Exception:
            return []
        finally:
            if initialized:
                comtypes.CoUninitialize()

    def set_app_volume(
        self,
        process_name: str,
        level: int | None = None,
        mute_toggle: bool = False,
        mute: bool | None = None,
    ) -> dict[str, Any]:
        """Set volume (0-100) or mute state for a specific Windows process audio session."""
        target = (process_name or "").strip().lower()
        if not target:
            return {"ok": False, "error": "Nama proses kosong."}

        initialized = self._co_init_mta()
        import comtypes
        from pycaw.pycaw import AudioUtilities

        matched = 0
        last_level = 0
        last_muted = False
        try:
            for sess in AudioUtilities.GetAllSessions():
                proc = getattr(sess, "Process", None)
                vol = getattr(sess, "SimpleAudioVolume", None)
                if proc is None or vol is None:
                    continue
                try:
                    pname = proc.name()
                except Exception:
                    continue
                if pname.lower() != target:
                    continue

                matched += 1
                if level is not None:
                    clamped = max(0, min(100, int(level)))
                    vol.SetMasterVolume(clamped / 100.0, None)
                    if clamped > 0 and mute is None and not mute_toggle:
                        vol.SetMute(0, None)
                if mute is not None:
                    vol.SetMute(1 if mute else 0, None)
                elif mute_toggle:
                    cur_mute = bool(vol.GetMute())
                    vol.SetMute(0 if cur_mute else 1, None)

                last_level = round(float(vol.GetMasterVolume()) * 100)
                last_muted = bool(vol.GetMute())

            if matched == 0:
                return {"ok": False, "error": f"Sesi audio '{process_name}' tidak ditemukan."}
            return {
                "ok": True,
                "process": process_name,
                "level": last_level,
                "muted": last_muted,
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        finally:
            if initialized:
                comtypes.CoUninitialize()

    def open_app(self, app_name: str) -> dict[str, Any]:
        """Launch a curated desktop application safely without shell injection."""
        key = (app_name or "").strip().lower()
        aliases = {
            "kalkulator": "calc",
            "calculator": "calc",
            "file explorer": "explorer",
            "files": "explorer",
            "browser": "edge",
            "vs code": "code",
            "vscode": "code",
            "davinci": "resolve",
            "davinci resolve": "resolve",
            "task manager": "taskmgr",
            "terminal": "wt",
        }
        key = aliases.get(key, key)

        exe_map: dict[str, list[str]] = {
            "notepad": ["notepad.exe"],
            "calc": ["calc.exe"],
            "explorer": ["explorer.exe"],
            "cmd": ["cmd.exe"],
            "powershell": ["powershell.exe"],
            "taskmgr": ["taskmgr.exe"],
            "wt": ["wt.exe"],
            "code": ["code"],
            "chrome": [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            ],
            "edge": [
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            ],
            "spotify": [
                os.path.expandvars(r"%APPDATA%\Spotify\Spotify.exe"),
            ],
            "discord": [
                os.path.expandvars(r"%LOCALAPPDATA%\Discord\Update.exe"),
            ],
            "blender": [
                r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
                r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
            ],
            "resolve": [
                r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe",
            ],
        }

        uri_map = {
            "settings": "ms-settings:",
            "spotify": "spotify:",
        }

        candidates = exe_map.get(key, [])
        for candidate in candidates:
            if Path(candidate).exists() or shutil.which(candidate):
                args = (
                    [candidate, "--processStart", "Discord.exe"]
                    if key == "discord"
                    else [candidate]
                )
                subprocess.Popen(args)
                return {"ok": True, "app": key, "launched": candidate}

        if key in uri_map:
            os.startfile(uri_map[key])
            return {"ok": True, "app": key, "launched": uri_map[key]}

        return {
            "ok": False,
            "app": key,
            "error": f"Aplikasi '{app_name}' tidak ditemukan di daftar peluncur aman.",
        }
