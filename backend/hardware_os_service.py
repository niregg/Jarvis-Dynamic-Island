"""OS Hardware Telemetry, Privacy Indicators, Power/Brightness, USB, Culprits, Startup & Downloads."""

from __future__ import annotations

import ctypes
import os
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any

import psutil

_DRIVE_LETTER_RE = re.compile(r"^[A-Za-z]$")
_GUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_INCOMPLETE_EXTS = {".crdownload", ".tmp", ".part", ".opdownload"}
_CRITICAL_PROCESSES = {
    "system",
    "system idle process",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "services.exe",
    "lsass.exe",
    "winlogon.exe",
    "svchost.exe",
    "dwm.exe",
    "explorer.exe",
}


class HardwareOSService:
    """Monitors battery, mic/cam privacy, USB drives, disks, downloads, brightness, and power plans."""

    def __init__(self, downloads_dir: Path | None = None) -> None:
        self.downloads_dir = downloads_dir or (Path.home() / "Downloads")
        self._last_plugged: bool | None = None
        self._low_battery_warned: bool = False
        self._known_usb: set[str] = {d["mount"] for d in self.get_usb_drives()}
        self._known_downloads: set[str] = self._scan_downloads_names()
        self._brightness_cache: tuple[float, dict[str, Any]] | None = None
        self._power_cache: tuple[float, dict[str, Any]] | None = None
        self._culprits_cache: tuple[float, list[dict[str, Any]]] | None = None
        self._started_at: float = time.monotonic()
        self._self_proc = psutil.Process(os.getpid())
        self._self_proc.cpu_percent(interval=None)
        for p in psutil.process_iter():
            try:
                p.cpu_percent(interval=None)
            except Exception:
                pass

    def _scan_downloads_names(self) -> set[str]:
        if not self.downloads_dir.exists():
            return set()
        try:
            return {
                p.name
                for p in self.downloads_dir.iterdir()
                if p.is_file() and p.suffix.lower() not in _INCOMPLETE_EXTS
            }
        except OSError:
            return set()

    def get_battery_status(self) -> dict[str, Any]:
        try:
            bat = psutil.sensors_battery()
            if bat is None:
                return {"available": False, "percent": 100, "plugged": True, "secs_left": -1}
            return {
                "available": True,
                "percent": int(round(bat.percent)),
                "plugged": bool(bat.power_plugged),
                "secs_left": int(bat.secsleft) if bat.secsleft not in (None, psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN) else -1,
            }
        except Exception:
            return {"available": False, "percent": 100, "plugged": True, "secs_left": -1}

    def get_privacy_indicators(self) -> dict[str, Any]:
        """Inspect Windows CapabilityAccessManager Registry keys for active mic/webcam capture."""
        import winreg

        def _active_apps_for(cap: str) -> list[str]:
            active: list[str] = []
            base_path = rf"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\{cap}"
            for suffix in ("", r"\NonPackaged"):
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base_path + suffix) as key:
                        count, _, _ = winreg.QueryInfoKey(key)
                        for idx in range(count):
                            sub_name = winreg.EnumKey(key, idx)
                            if sub_name == "NonPackaged":
                                continue
                            try:
                                with winreg.OpenKey(key, sub_name) as sub:
                                    stop_val, _ = winreg.QueryValueEx(sub, "LastUsedTimeStop")
                                    if int(stop_val) == 0:
                                        label = sub_name.split("#")[-1].split("_")[0]
                                        label = label.removesuffix(".exe").removesuffix(".EXE")
                                        if label and label not in active:
                                            active.append(label[:28])
                            except OSError:
                                continue
                except OSError:
                    continue
            return active

        mic_apps = _active_apps_for("microphone")
        cam_apps = _active_apps_for("webcam")
        return {
            "mic_active": len(mic_apps) > 0,
            "mic_apps": mic_apps,
            "cam_active": len(cam_apps) > 0,
            "cam_apps": cam_apps,
        }

    def get_usb_drives(self) -> list[dict[str, Any]]:
        drives: list[dict[str, Any]] = []
        try:
            get_drive_type = ctypes.windll.kernel32.GetDriveTypeW
            for part in psutil.disk_partitions(all=False):
                mount = part.mountpoint
                if get_drive_type(mount) != 2:  # DRIVE_REMOVABLE
                    continue
                try:
                    usage = shutil.disk_usage(mount)
                    drives.append(
                        {
                            "drive": mount.rstrip("\\:"),
                            "mount": mount,
                            "free_gb": round(usage.free / (1024**3), 1),
                            "total_gb": round(usage.total / (1024**3), 1),
                        }
                    )
                except OSError:
                    continue
        except Exception:
            pass
        return drives

    def eject_usb_drive(self, drive_letter: str) -> dict[str, Any]:
        letter = (drive_letter or "").strip().rstrip(":\\").upper()
        if not _DRIVE_LETTER_RE.match(letter):
            return {"ok": False, "error": "Huruf drive tidak valid."}
        ps = (
            "$sh = New-Object -ComObject Shell.Application; "
            f"$it = $sh.NameSpace(17).ParseName('{letter}:'); "
            "if ($it) { $it.InvokeVerb('Eject'); Write-Output 'OK' } else { Write-Output 'MISS' }"
        )
        try:
            res = subprocess.run(
                ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=4.0,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            ok = "OK" in (res.stdout or "")
            return {"ok": ok, "drive": letter}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def get_disk_usage(self) -> list[dict[str, Any]]:
        disks: list[dict[str, Any]] = []
        for letter in ("C", "D"):
            root = f"{letter}:\\"
            if not Path(root).exists():
                continue
            try:
                u = shutil.disk_usage(root)
                free_gb = round(u.free / (1024**3), 1)
                total_gb = round(u.total / (1024**3), 1)
                used_pct = round((u.used / max(1, u.total)) * 100, 1)
                disks.append(
                    {
                        "drive": letter,
                        "free_gb": free_gb,
                        "total_gb": total_gb,
                        "used_pct": used_pct,
                        "low_warning": letter == "C" and free_gb < 15.0,
                    }
                )
            except OSError:
                continue
        return disks

    def clean_temp_files(self) -> dict[str, Any]:
        temp_dir = Path(tempfile.gettempdir())
        removed = 0
        freed_bytes = 0
        cutoff = time.time() - 3600.0
        for item in temp_dir.iterdir():
            try:
                if item.stat().st_mtime > cutoff:
                    continue
                if item.is_file():
                    sz = item.stat().st_size
                    item.unlink()
                    removed += 1
                    freed_bytes += sz
            except OSError:
                continue
        return {"ok": True, "removed": removed, "freed_mb": round(freed_bytes / (1024**2), 1)}

    def get_brightness(self) -> dict[str, Any]:
        now = time.monotonic()
        if self._brightness_cache is not None and (now - self._brightness_cache[0]) < 8.0:
            return self._brightness_cache[1]
        try:
            ps = "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty CurrentBrightness)"
            res = subprocess.run(
                ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=2.5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            txt = (res.stdout or "").strip()
            if txt.isdigit():
                val = {"available": True, "level": max(0, min(100, int(txt)))}
            else:
                val = {"available": False, "level": 80}
        except Exception:
            val = {"available": False, "level": 80}
        self._brightness_cache = (now, val)
        return val

    def set_brightness(self, level: int) -> dict[str, Any]:
        clamped = max(0, min(100, int(level)))
        ps = f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods -ErrorAction SilentlyContinue | Select-Object -First 1).WmiSetBrightness(1, {clamped})"
        try:
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=2.5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self._brightness_cache = (time.monotonic(), {"available": True, "level": clamped})
            return {"ok": True, "level": clamped}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def get_power_plans(self) -> dict[str, Any]:
        now = time.monotonic()
        if self._power_cache is not None and (now - self._power_cache[0]) < 15.0:
            return self._power_cache[1]
        plans: list[dict[str, Any]] = []
        active_guid = ""
        try:
            res = subprocess.run(
                ["powercfg", "/list"],
                capture_output=True,
                text=True,
                timeout=2.5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            for line in (res.stdout or "").splitlines():
                m = re.search(
                    r"GUID:\s*([0-9a-fA-F-]{36})\s+\(([^)]+)\)(\s*\*?)",
                    line,
                )
                if m:
                    guid = m.group(1)
                    name = m.group(2).strip()
                    is_active = "*" in m.group(3)
                    if is_active:
                        active_guid = guid
                    plans.append({"guid": guid, "name": name, "active": is_active})
        except Exception:
            pass
        val = {"active_guid": active_guid, "plans": plans}
        self._power_cache = (now, val)
        return val

    def set_power_plan(self, target: str) -> dict[str, Any]:
        plans_info = self.get_power_plans()
        cleaned = (target or "").strip()
        guid = ""
        if _GUID_RE.match(cleaned):
            guid = cleaned
        else:
            key = cleaned.lower()
            aliases = {"quiet": ("power saver", "quiet", "hemat"), "balanced": ("balanced", "seimbang"), "performance": ("high performance", "performance", "kinerja", "ultimate")}
            terms = aliases.get(key, (key,))
            for p in plans_info["plans"]:
                if any(t in p["name"].lower() for t in terms):
                    guid = p["guid"]
                    break
        if not guid:
            return {"ok": False, "error": f"Power plan '{target}' tidak ditemukan."}
        try:
            res = subprocess.run(
                ["powercfg", "/setactive", guid],
                capture_output=True,
                text=True,
                timeout=2.5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self._power_cache = None
            return {"ok": res.returncode == 0, "guid": guid}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def get_audio_devices(self) -> list[dict[str, Any]]:
        import sys

        if not hasattr(sys, "coinit_flags"):
            sys.coinit_flags = 0
        import comtypes
        from pycaw.pycaw import AudioUtilities

        initialized = False
        try:
            comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
            initialized = True
        except OSError:
            pass

        devices: list[dict[str, Any]] = []
        default_id = ""
        try:
            speaker = AudioUtilities.GetSpeakers()
            default_id = getattr(speaker, "id", "") or ""
        except Exception:
            default_id = ""
        try:
            for dev in AudioUtilities.GetAllDevices():
                did = str(getattr(dev, "id", "") or "")
                state = getattr(dev, "state", None)
                state_name = getattr(state, "name", str(state))
                if not did.startswith("{0.0.0.") or "Active" not in state_name:
                    continue
                devices.append(
                    {
                        "id": did,
                        "name": str(getattr(dev, "FriendlyName", "") or "Audio Output"),
                        "is_default": did == default_id,
                    }
                )
        except Exception:
            pass
        finally:
            if initialized:
                comtypes.CoUninitialize()
        return devices[:10]

    def set_audio_device(self, device_id: str) -> dict[str, Any]:
        """Switch Windows default playback device using Core Audio IPolicyConfig."""
        did = (device_id or "").strip()
        if not did:
            return {"ok": False, "error": "Device ID kosong."}
        import sys

        if not hasattr(sys, "coinit_flags"):
            sys.coinit_flags = 0
        import comtypes
        from comtypes import GUID, COMMETHOD, HRESULT

        class IPolicyConfig(comtypes.IUnknown):
            _iid_ = GUID("{f8679f50-850a-41cf-9c72-430f290290c8}")
            _methods_ = [
                COMMETHOD([], HRESULT, "GetMixFormat"),
                COMMETHOD([], HRESULT, "GetDeviceFormat"),
                COMMETHOD([], HRESULT, "ResetDeviceFormat"),
                COMMETHOD([], HRESULT, "SetDeviceFormat"),
                COMMETHOD([], HRESULT, "GetProcessingPeriod"),
                COMMETHOD([], HRESULT, "SetProcessingPeriod"),
                COMMETHOD([], HRESULT, "GetShareMode"),
                COMMETHOD([], HRESULT, "SetShareMode"),
                COMMETHOD([], HRESULT, "GetPropertyValue"),
                COMMETHOD([], HRESULT, "SetPropertyValue"),
                COMMETHOD([], HRESULT, "SetDefaultEndpoint", (["in"], comtypes.c_wchar_p, "wszDeviceId"), (["in"], comtypes.c_int, "role")),
                COMMETHOD([], HRESULT, "SetEndpointVisibility"),
            ]

        initialized = False
        try:
            comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
            initialized = True
        except OSError:
            pass

        try:
            clsid = GUID("{870af99c-171d-4f9e-af0d-e63df40c2bc9}")
            cfg = comtypes.CoCreateInstance(clsid, interface=IPolicyConfig)
            for role in (0, 1, 2):
                cfg.SetDefaultEndpoint(did, role)
            return {"ok": True, "device_id": did}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        finally:
            if initialized:
                comtypes.CoUninitialize()

    def get_top_culprits(self, limit: int = 3) -> list[dict[str, Any]]:
        now = time.monotonic()
        if self._culprits_cache is not None and (now - self._culprits_cache[0]) < 8.0:
            return self._culprits_cache[1][:limit]
        rows: list[dict[str, Any]] = []
        self_pid = os.getpid()
        for proc in psutil.process_iter(["pid", "name", "memory_info"]):
            try:
                pid = int(proc.info["pid"])
                if pid <= 10 or pid == self_pid:
                    continue
                name = str(proc.info["name"] or "")
                if name.lower() in _CRITICAL_PROCESSES or "cyber-island" in name.lower():
                    continue
                cpu = round(float(proc.cpu_percent(interval=None)), 1)
                mem = round(float(proc.info["memory_info"].rss) / (1024**2), 1)
                rows.append({"pid": pid, "name": name.removesuffix(".exe").removesuffix(".EXE"), "cpu": cpu, "ram_mb": mem})
            except Exception:
                continue
        rows.sort(key=lambda r: (r["cpu"] * 4.0 + r["ram_mb"] / 64.0), reverse=True)
        self._culprits_cache = (now, rows[:10])
        return rows[:limit]

    def kill_process(self, pid: int) -> dict[str, Any]:
        target_pid = int(pid)
        if target_pid <= 100 or target_pid == os.getpid():
            return {"ok": False, "error": "PID sistem dilindungi."}
        try:
            proc = psutil.Process(target_pid)
            if proc.name().lower() in _CRITICAL_PROCESSES:
                return {"ok": False, "error": f"Proses {proc.name()} dilindungi."}
            proc.terminate()
            return {"ok": True, "pid": target_pid, "name": proc.name()}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def get_startup_items(self) -> list[dict[str, Any]]:
        import winreg

        items: list[dict[str, Any]] = []
        for subkey, enabled in (
            (r"Software\Microsoft\Windows\CurrentVersion\Run", True),
            (r"Software\Microsoft\Windows\CurrentVersion\RunDisabled", False),
        ):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey) as key:
                    idx = 0
                    while True:
                        try:
                            name, val, _ = winreg.EnumValue(key, idx)
                            items.append({"name": str(name), "command": str(val)[:120], "enabled": enabled})
                            idx += 1
                        except OSError:
                            break
            except OSError:
                continue
        items.sort(key=lambda it: it["name"].lower())
        return items

    def toggle_startup_item(self, name: str, enabled: bool) -> dict[str, Any]:
        import winreg

        src = r"Software\Microsoft\Windows\CurrentVersion\RunDisabled" if enabled else r"Software\Microsoft\Windows\CurrentVersion\Run"
        dst = r"Software\Microsoft\Windows\CurrentVersion\Run" if enabled else r"Software\Microsoft\Windows\CurrentVersion\RunDisabled"
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, src, 0, winreg.KEY_READ | winreg.KEY_WRITE) as skey:
                val, reg_type = winreg.QueryValueEx(skey, name)
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, dst) as dkey:
                    winreg.SetValueEx(dkey, name, 0, reg_type, val)
                winreg.DeleteValue(skey, name)
            return {"ok": True, "name": name, "enabled": enabled}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}

    def extract_download_zip(self, zip_path: str) -> dict[str, Any]:
        p = Path(zip_path).resolve()
        if not p.exists() or p.suffix.lower() != ".zip":
            return {"ok": False, "error": "File ZIP tidak ditemukan."}
        dest = (p.parent / p.stem).resolve()
        dest.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(p, "r") as zf:
                for member in zf.infolist():
                    target = (dest / member.filename).resolve()
                    if not target.is_relative_to(dest):
                        return {"ok": False, "error": "ZIP mengandung path tidak aman."}
                zf.extractall(dest)
            os.startfile(str(dest))
            return {"ok": True, "dest": str(dest)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def delete_download_file(self, file_path: str) -> dict[str, Any]:
        p = Path(file_path).resolve()
        dl_root = self.downloads_dir.resolve()
        if not p.exists() or not p.is_relative_to(dl_root):
            return {"ok": False, "error": "Hanya file di folder Downloads yang bisa dihapus."}
        try:
            p.unlink()
            self._known_downloads.discard(p.name)
            return {"ok": True}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}

    def poll_hardware_events(self) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        bat = self.get_battery_status()
        if bat["available"]:
            plugged = bool(bat["plugged"])
            if self._last_plugged is not None and plugged != self._last_plugged:
                events.append(
                    {
                        "type": "battery",
                        "title": "Charger Terhubung" if plugged else "Daya Baterai",
                        "sub": f"{bat['percent']}% • {'Mengisi daya' if plugged else 'Mode baterai'}",
                    }
                )
            self._last_plugged = plugged
            if not plugged and bat["percent"] <= 20 and not self._low_battery_warned:
                self._low_battery_warned = True
                events.append(
                    {"type": "battery_low", "title": f"Baterai Rendah ({bat['percent']}%)", "sub": "Segera colokkan charger"}
                )
            elif plugged or bat["percent"] > 25:
                self._low_battery_warned = False

        usb_now = self.get_usb_drives()
        usb_mounts = {d["mount"] for d in usb_now}
        new_usb = usb_mounts - self._known_usb
        for d in usb_now:
            if d["mount"] in new_usb:
                events.append(
                    {
                        "type": "usb",
                        "title": f"USB Terdeteksi ({d['drive']}:)",
                        "sub": f"Kosong {d['free_gb']} / {d['total_gb']} GB",
                        "drive": d["drive"],
                        "mount": d["mount"],
                    }
                )
        self._known_usb = usb_mounts

        dl_now = self._scan_downloads_names()
        new_files = dl_now - self._known_downloads
        self._known_downloads = dl_now
        for fname in sorted(new_files)[:2]:
            fpath = self.downloads_dir / fname
            if fpath.exists():
                events.append(
                    {
                        "type": "download",
                        "title": f"Unduhan Selesai: {fname[:26]}",
                        "sub": fpath.suffix.upper().lstrip(".") or "FILE",
                        "path": str(fpath),
                        "is_zip": fpath.suffix.lower() == ".zip",
                    }
                )
        return events

    def get_self_diagnostics(self) -> dict[str, Any]:
        try:
            rss_mb = round(self._self_proc.memory_info().rss / (1024**2), 1)
            cpu_pct = round(float(self._self_proc.cpu_percent(interval=None)), 1)
        except Exception:
            rss_mb = 0.0
            cpu_pct = 0.0
        return {
            "pid": os.getpid(),
            "ram_mb": rss_mb,
            "cpu_percent": cpu_pct,
            "uptime_sec": int(time.monotonic() - self._started_at),
        }
