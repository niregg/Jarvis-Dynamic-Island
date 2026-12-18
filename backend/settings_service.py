"""Persistent Settings, Diagnostics Export & Cached Weather Service."""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any

import httpx

DEFAULT_SETTINGS: dict[str, Any] = {
    "language": "id",
    "monitor_index": 0,
    "fullscreen_autohide": True,
    "ambient_idle_mode": "off",
    "weather_city": "Jakarta",
    "mini_lyric_enabled": True,
    "presentation_mode": False,
    "lyric_offset_sec": 0.0,
    "media_kind_override": "auto",
    "preferred_media_app": "",
    "persona": "casual",
    "audio_profile": "flat",
    "mic_noise_gate": False,
    "tts_engine": "edge",
    "tts_followup": False,
    "wake_word_enabled": False,
    "roaming_enabled": False,
    "wellbeing_20_20_20": True,
    "whisper_model": "small",
    "whisper_language": "id",
    "mic_device_id": "",
    "voice_auto_stop": True,
    "ui_theme": "obsidian",
    "ui_scale": "normal",
    "ui_opacity": 0.91,
    "default_accent": "cyan",
    "ui_sounds": False,
    "ai_live_lyrics": False,
}

_ALLOWED_ENUMS: dict[str, set[str]] = {
    "language": {"id", "en", "jp"},
    "ambient_idle_mode": {"off", "weather"},
    "media_kind_override": {"auto", "music", "video"},
    "persona": {"casual", "code_reviewer", "academic", "translator", "brainstorm"},
    "audio_profile": {"flat", "vocal", "bass", "night"},
    "tts_engine": {"edge", "pyttsx3"},
    "whisper_model": {"base", "small", "medium", "large-v3-turbo"},
    "whisper_language": {"auto", "id", "en", "ja"},
    "ui_theme": {"obsidian", "oled", "slate", "light"},
    "ui_scale": {"compact", "normal", "large"},
    "default_accent": {"cyan", "indigo", "emerald", "rose", "amber"},
}


class SettingsService:
    """Thread-safe JSON-backed configuration manager for Cyber Island."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.settings_file = self.data_dir / "settings.json"
        self._lock = threading.Lock()
        self._data: dict[str, Any] = self._load()
        self._weather_cache: tuple[float, str, dict[str, Any]] | None = None

    def _load(self) -> dict[str, Any]:
        merged = dict(DEFAULT_SETTINGS)
        if not self.settings_file.exists():
            return merged
        try:
            raw = json.loads(self.settings_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key, val in raw.items():
                    if key in DEFAULT_SETTINGS:
                        merged[key] = self._coerce(key, val)
        except (OSError, json.JSONDecodeError):
            pass
        return merged

    def _coerce(self, key: str, val: Any) -> Any:
        default_val = DEFAULT_SETTINGS[key]
        if key in _ALLOWED_ENUMS:
            sval = str(val or "").strip().lower()
            return sval if sval in _ALLOWED_ENUMS[key] else default_val
        if isinstance(default_val, bool):
            return bool(val)
        if isinstance(default_val, int):
            try:
                num = int(val)
                return max(0, min(8, num)) if key == "monitor_index" else num
            except (TypeError, ValueError):
                return default_val
        if isinstance(default_val, float):
            try:
                num = float(val)
                if key == "lyric_offset_sec":
                    return round(max(-5.0, min(5.0, num)), 2)
                if key == "ui_opacity":
                    return round(max(0.70, min(0.98, num)), 2)
                return num
            except (TypeError, ValueError):
                return default_val
        return str(val or "").strip()[:64]

    def _save_locked(self) -> None:
        self.settings_file.write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def get_all(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._data)

    def update(self, patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            for key, val in (patch or {}).items():
                if key in DEFAULT_SETTINGS:
                    self._data[key] = self._coerce(key, val)
            self._save_locked()
            return dict(self._data)

    def get_weather_summary(self, city: str | None = None) -> dict[str, Any]:
        target_city = (city or self._data.get("weather_city") or "Jakarta").strip()[:48]
        now = time.monotonic()
        if self._weather_cache is not None:
            cached_at, cached_city, cached_val = self._weather_cache
            if cached_city.lower() == target_city.lower() and (now - cached_at) < 1200.0:
                return cached_val

        try:
            url = f"https://wttr.in/{urllib.parse.quote(target_city)}?format=j1"
            with httpx.Client(timeout=2.5) as client:
                resp = client.get(url)
            if resp.status_code == 200:
                curr = (resp.json().get("current_condition") or [{}])[0]
                temp_c = curr.get("temp_C")
                desc = ((curr.get("weatherDesc") or [{}])[0]).get("value") or ""
                if temp_c is not None:
                    res = {
                        "ok": True,
                        "city": target_city,
                        "temp_c": int(temp_c),
                        "desc": str(desc)[:24],
                        "label": f"{temp_c}°C",
                    }
                    self._weather_cache = (now, target_city, res)
                    return res
        except Exception:
            pass

        fallback = {"ok": False, "city": target_city, "temp_c": None, "desc": "", "label": ""}
        self._weather_cache = (now - 1080.0, target_city, fallback)
        return fallback

    def export_diagnostics(self, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        diag = {
            "settings": self.get_all(),
            "extra": extra or {},
        }
        out_path = self.data_dir / "diagnostics_latest.json"
        out_path.write_text(json.dumps(diag, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"ok": True, "path": str(out_path), "diagnostics": diag}
