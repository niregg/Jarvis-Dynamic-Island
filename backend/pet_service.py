"""Persistent Pet Skin, Accessory & Level/XP Profile stored in data/pet_profile.json."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

SKINS: dict[str, dict[str, str]] = {
    "cyber": {"id": "cyber", "label": "Cyber Cyan"},
    "sakura": {"id": "sakura", "label": "Sakura Pink"},
    "emerald": {"id": "emerald", "label": "Emerald Mint"},
    "solar": {"id": "solar", "label": "Solar Gold"},
}

ACCESSORIES: dict[str, dict[str, Any]] = {
    "none": {"id": "none", "label": "Polos", "unlock_level": 1},
    "visor_glasses": {"id": "visor_glasses", "label": "Kacamata", "unlock_level": 1},
    "beanie": {"id": "beanie", "label": "Beanie", "unlock_level": 2},
    "crown": {"id": "crown", "label": "Mahkota", "unlock_level": 3},
    "halo": {"id": "halo", "label": "Halo", "unlock_level": 4},
}


def _compute_level_info(xp: int) -> tuple[int, int, int, float]:
    """Return (level, current_floor_xp, next_threshold_xp, progress_0_to_1)."""
    clean_xp = max(0, int(xp))
    thresholds = [0, 100, 250, 450, 700]
    if clean_xp < thresholds[-1]:
        for idx in range(len(thresholds) - 1):
            lo, hi = thresholds[idx], thresholds[idx + 1]
            if clean_xp < hi:
                lvl = idx + 1
                prog = (clean_xp - lo) / max(1, hi - lo)
                return lvl, lo, hi, round(max(0.0, min(1.0, prog)), 3)

    extra = clean_xp - thresholds[-1]
    step_idx = extra // 250
    lvl = 5 + step_idx
    lo = thresholds[-1] + step_idx * 250
    hi = lo + 250
    prog = (clean_xp - lo) / 250.0
    return lvl, lo, hi, round(max(0.0, min(1.0, prog)), 3)


class PetProfileService:
    """Thread-safe persistent companion customization & affinity level manager."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.profile_file = self.data_dir / "pet_profile.json"
        self._lock = threading.Lock()
        self._data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        default = {"xp": 0, "skin": "cyber", "accessory": "none"}
        if not self.profile_file.exists():
            return default
        try:
            raw = json.loads(self.profile_file.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return default
            xp = max(0, int(raw.get("xp", 0)))
            skin = str(raw.get("skin") or "cyber")
            if skin not in SKINS:
                skin = "cyber"
            acc = str(raw.get("accessory") or "none")
            lvl, _, _, _ = _compute_level_info(xp)
            if acc not in ACCESSORIES or ACCESSORIES[acc]["unlock_level"] > lvl:
                acc = "none"
            return {"xp": xp, "skin": skin, "accessory": acc}
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return default

    def _save_locked(self) -> None:
        self.profile_file.write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def _snapshot_locked(self) -> dict[str, Any]:
        xp = int(self._data["xp"])
        lvl, _lo, hi, prog = _compute_level_info(xp)
        unlocked = [
            acc_id for acc_id, meta in ACCESSORIES.items() if meta["unlock_level"] <= lvl
        ]
        return {
            "xp": xp,
            "level": lvl,
            "next_level_xp": hi,
            "progress": prog,
            "skin": self._data["skin"],
            "accessory": self._data["accessory"],
            "unlocked_accessories": unlocked,
            "skins": list(SKINS.values()),
            "accessories": list(ACCESSORIES.values()),
        }

    def get_profile(self) -> dict[str, Any]:
        with self._lock:
            return self._snapshot_locked()

    def add_xp(self, amount: int, reason: str = "") -> dict[str, Any]:
        gained = max(1, min(int(amount), 50))
        with self._lock:
            old_lvl, _, _, _ = _compute_level_info(int(self._data["xp"]))
            self._data["xp"] = int(self._data["xp"]) + gained
            new_lvl, _, _, _ = _compute_level_info(int(self._data["xp"]))
            self._save_locked()
            snap = self._snapshot_locked()
        return {
            "ok": True,
            "gained": gained,
            "reason": reason,
            "leveled_up": new_lvl > old_lvl,
            "profile": snap,
        }

    def update_style(
        self, skin: str | None = None, accessory: str | None = None
    ) -> dict[str, Any]:
        with self._lock:
            lvl, _, _, _ = _compute_level_info(int(self._data["xp"]))
            if skin is not None:
                clean_skin = str(skin).strip().lower()
                if clean_skin not in SKINS:
                    return {"ok": False, "error": f"Skin '{skin}' tidak tersedia."}
                self._data["skin"] = clean_skin

            if accessory is not None:
                clean_acc = str(accessory).strip().lower()
                meta = ACCESSORIES.get(clean_acc)
                if meta is None:
                    return {"ok": False, "error": f"Aksesori '{accessory}' tidak tersedia."}
                if meta["unlock_level"] > lvl:
                    return {
                        "ok": False,
                        "error": f"Aksesori '{meta['label']}' terbuka pada Lv.{meta['unlock_level']}.",
                    }
                self._data["accessory"] = clean_acc

            self._save_locked()
            snap = self._snapshot_locked()
        return {"ok": True, "profile": snap}
