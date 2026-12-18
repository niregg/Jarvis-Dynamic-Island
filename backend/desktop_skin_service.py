"""Extensible Native Desktop Skin Engine Service for Cyber Island (Zero Rainmeter Dependency)."""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import threading
from pathlib import Path
from typing import Any


_GWL_EXSTYLE = -20
_WS_EX_TOOLWINDOW = 0x00000080
_WS_EX_APPWINDOW = 0x00040000
_HWND_BOTTOM = 1
_HWND_TOPMOST = -1
_HWND_NOTOPMOST = -2
_SWP_NOMOVE = 0x0002
_SWP_NOSIZE = 0x0001
_SWP_NOACTIVATE = 0x0010


class DesktopSkinService:
    """Discovers user skins under skins/ and manages their runtime state & desktop placement."""

    def __init__(self, skins_dir: Path, data_dir: Path) -> None:
        self.skins_dir = Path(skins_dir)
        self.skins_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = Path(data_dir) / "skins_state.json"
        self._lock = threading.Lock()
        self._state: dict[str, Any] = self._load_state()

    def _load_state(self) -> dict[str, Any]:
        if not self.state_file.exists():
            return {"skins": {}}
        try:
            raw = json.loads(self.state_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("skins"), dict):
                return raw
        except (OSError, json.JSONDecodeError):
            pass
        return {"skins": {}}

    def _save_state(self) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(
            json.dumps(self._state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def list_skins(self) -> dict[str, Any]:
        discovered: list[dict[str, Any]] = []
        if not self.skins_dir.exists():
            return {"skins_dir": str(self.skins_dir), "skins": []}

        with self._lock:
            saved_map = self._state.setdefault("skins", {})
            dirty = False

            for folder in sorted(self.skins_dir.iterdir(), key=lambda p: p.name.lower()):
                if not folder.is_dir() or folder.name.startswith(".") or folder.name.startswith("_"):
                    continue
                manifest_path = folder / "skin.json"
                if not manifest_path.exists():
                    continue
                try:
                    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue

                skin_id = str(manifest.get("id") or folder.name).strip()
                entry = str(manifest.get("entry") or "index.html").strip()
                entry_path = folder / entry
                if not entry_path.exists():
                    continue

                defaults = {
                    "active": bool(manifest.get("default_active", False)),
                    "x": int(manifest.get("default_x", 48)),
                    "y": int(manifest.get("default_y", 54)),
                    "scale": float(manifest.get("default_scale", 1.0)),
                    "opacity": float(manifest.get("default_opacity", 1.0)),
                    "click_through": bool(manifest.get("default_click_through", False)),
                    "always_on_top": bool(manifest.get("default_always_on_top", False)),
                    "text_color": str(manifest.get("default_text_color", "#ffffff")),
                    "accent_color": str(manifest.get("default_accent_color", "#38bdf8")),
                    "clock_format": str(manifest.get("default_clock_format", "24h")),
                    "clock_font": str(manifest.get("default_clock_font", "anurati")),
                    "show_seconds": bool(manifest.get("default_show_seconds", False)),
                }

                if skin_id not in saved_map or not isinstance(saved_map[skin_id], dict):
                    saved_map[skin_id] = dict(defaults)
                    dirty = True
                else:
                    for k, v in defaults.items():
                        if k not in saved_map[skin_id]:
                            saved_map[skin_id][k] = v
                            dirty = True

                cfg = saved_map[skin_id]
                discovered.append(
                    {
                        "id": skin_id,
                        "name": str(manifest.get("name") or skin_id),
                        "description": str(manifest.get("description") or ""),
                        "entry": entry,
                        "entry_path": str(entry_path),
                        "width": int(manifest.get("width", 260)),
                        "height": int(manifest.get("height", 120)),
                        "supports_clock_format": bool(manifest.get("supports_clock_format", False)),
                        "supports_colors": bool(manifest.get("supports_colors", True)),
                        "active": bool(cfg["active"]),
                        "x": int(cfg["x"]),
                        "y": int(cfg["y"]),
                        "scale": round(float(cfg["scale"]), 2),
                        "opacity": round(float(cfg["opacity"]), 2),
                        "click_through": bool(cfg["click_through"]),
                        "always_on_top": bool(cfg["always_on_top"]),
                        "text_color": str(cfg["text_color"]),
                        "accent_color": str(cfg["accent_color"]),
                        "clock_format": str(cfg["clock_format"]),
                        "clock_font": str(cfg.get("clock_font", "aquatico")),
                        "show_seconds": bool(cfg.get("show_seconds", False)),
                    }
                )

            if dirty:
                self._save_state()

        return {"skins_dir": str(self.skins_dir), "skins": discovered}

    def update_skin(self, skin_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            saved_map = self._state.setdefault("skins", {})
            if skin_id not in saved_map:
                saved_map[skin_id] = {}
            cfg = saved_map[skin_id]

            if "active" in patch:
                cfg["active"] = bool(patch["active"])
            if "x" in patch and patch["x"] is not None:
                cfg["x"] = int(round(float(patch["x"])))
            if "y" in patch and patch["y"] is not None:
                cfg["y"] = int(round(float(patch["y"])))
            if "scale" in patch and patch["scale"] is not None:
                cfg["scale"] = round(max(0.4, min(2.0, float(patch["scale"]))), 2)
            if "opacity" in patch and patch["opacity"] is not None:
                cfg["opacity"] = round(max(0.2, min(1.0, float(patch["opacity"]))), 2)
            if "click_through" in patch:
                cfg["click_through"] = bool(patch["click_through"])
            if "always_on_top" in patch:
                cfg["always_on_top"] = bool(patch["always_on_top"])
            if "text_color" in patch and patch["text_color"]:
                cfg["text_color"] = str(patch["text_color"]).strip()
            if "accent_color" in patch and patch["accent_color"]:
                cfg["accent_color"] = str(patch["accent_color"]).strip()
            if patch.get("clock_format") in ("24h", "12h"):
                cfg["clock_format"] = str(patch["clock_format"])
            if patch.get("clock_font") in ("aquatico", "quicksand", "anurati"):
                cfg["clock_font"] = str(patch["clock_font"])
            if "show_seconds" in patch:
                cfg["show_seconds"] = bool(patch["show_seconds"])

            self._save_state()
        return {"ok": True, "id": skin_id, "config": dict(cfg)}

    def apply_global_style(self, patch: dict[str, Any]) -> dict[str, Any]:
        listing = self.list_skins()
        with self._lock:
            saved_map = self._state.setdefault("skins", {})
            for skin in listing["skins"]:
                cfg = saved_map.setdefault(skin["id"], {})
                if "text_color" in patch and patch["text_color"]:
                    cfg["text_color"] = str(patch["text_color"]).strip()
                if "accent_color" in patch and patch["accent_color"]:
                    cfg["accent_color"] = str(patch["accent_color"]).strip()
                if patch.get("clock_format") in ("24h", "12h"):
                    cfg["clock_format"] = str(patch["clock_format"])
                if patch.get("clock_font") in ("aquatico", "quicksand", "anurati"):
                    cfg["clock_font"] = str(patch["clock_font"])
                if "show_seconds" in patch:
                    cfg["show_seconds"] = bool(patch["show_seconds"])
            self._save_state()
        return {"ok": True}

    def move_skin_preset(self, skin_id: str, preset: str) -> dict[str, Any]:
        listing = self.list_skins()
        target = next((s for s in listing["skins"] if s["id"] == skin_id), None)
        if not target:
            return {"ok": False, "error": "Skin tidak ditemukan."}

        sw = ctypes.windll.user32.GetSystemMetrics(0) or 1920
        sh = ctypes.windll.user32.GetSystemMetrics(1) or 1080
        w = int(target["width"] * target["scale"])
        h = int(target["height"] * target["scale"])

        coords = {
            "top_left": (48, 54),
            "top_right": (max(48, sw - w - 48), 54),
            "center": (max(48, (sw - w) // 2), max(80, (sh - h) // 2 - 40)),
            "bottom_left": (48, max(80, sh - h - 92)),
            "bottom_right": (max(48, sw - w - 48), max(80, sh - h - 92)),
        }
        x, y = coords.get(preset, (48, 54))
        return self.update_skin(skin_id, {"x": x, "y": y, "active": True})

    def pin_window_layer(self, hwnd: int, always_on_top: bool = False) -> dict[str, Any]:
        if not hwnd:
            return {"ok": False}
        try:
            user32 = ctypes.windll.user32
            ex_style = user32.GetWindowLongW(hwnd, _GWL_EXSTYLE)
            new_ex = (ex_style | _WS_EX_TOOLWINDOW) & ~_WS_EX_APPWINDOW
            user32.SetWindowLongW(hwnd, _GWL_EXSTYLE, new_ex)

            z_order = _HWND_TOPMOST if always_on_top else _HWND_BOTTOM
            user32.SetWindowPos(
                hwnd,
                z_order,
                0,
                0,
                0,
                0,
                _SWP_NOMOVE | _SWP_NOSIZE | _SWP_NOACTIVATE,
            )
            return {"ok": True, "hwnd": hwnd, "always_on_top": always_on_top}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def open_skins_folder(self) -> dict[str, Any]:
        self.skins_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(self.skins_dir))
            return {"ok": True, "path": str(self.skins_dir)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def open_recycle_bin(self) -> dict[str, Any]:
        subprocess.Popen(
            ["explorer.exe", "shell:RecycleBinFolder"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return {"ok": True}

    def run_power_action(self, action: str) -> dict[str, Any]:
        act = (action or "").strip().lower()
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if act == "sleep":
            subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], creationflags=flags)
            return {"ok": True}
        if act == "shutdown":
            subprocess.Popen(["shutdown.exe", "-s", "-t", "0"], creationflags=flags)
            return {"ok": True}
        if act == "restart":
            subprocess.Popen(["shutdown.exe", "-r", "-t", "0"], creationflags=flags)
            return {"ok": True}
        return {"ok": False, "error": "Unknown power action"}
