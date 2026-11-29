"""Live countdown / Pomodoro timer manager for Cyber Island pill."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass
from typing import Any


@dataclass
class _TimerEntry:
    id: str
    label: str
    total_sec: int
    end_monotonic: float


class TimerManager:
    """Thread-safe active countdown timers with one-shot finish notifications."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._timers: dict[str, _TimerEntry] = {}

    def start_timer(self, label: str, seconds: int) -> dict[str, Any]:
        clamped_sec = max(1, min(int(seconds), 86400))
        cleaned_label = (label or "Timer").strip()[:32] or "Timer"
        timer_id = uuid.uuid4().hex[:8]
        entry = _TimerEntry(
            id=timer_id,
            label=cleaned_label,
            total_sec=clamped_sec,
            end_monotonic=time.monotonic() + clamped_sec,
        )
        with self._lock:
            self._timers[timer_id] = entry
        return {
            "id": entry.id,
            "label": entry.label,
            "total_sec": entry.total_sec,
            "remaining_sec": entry.total_sec,
            "progress": 0.0,
        }

    def cancel_timer(self, timer_id: str) -> bool:
        with self._lock:
            return self._timers.pop(timer_id, None) is not None

    def cancel_all(self) -> int:
        with self._lock:
            count = len(self._timers)
            self._timers.clear()
            return count

    def snapshot(self) -> dict[str, Any]:
        now = time.monotonic()
        active: list[dict[str, Any]] = []
        just_finished: list[dict[str, Any]] = []

        with self._lock:
            expired_ids: list[str] = []
            for tid, entry in self._timers.items():
                rem = entry.end_monotonic - now
                if rem <= 0:
                    expired_ids.append(tid)
                    just_finished.append(
                        {
                            "id": entry.id,
                            "label": entry.label,
                            "total_sec": entry.total_sec,
                        }
                    )
                else:
                    rem_int = int(rem) + (1 if rem - int(rem) > 0.1 else 0)
                    rem_int = min(rem_int, entry.total_sec)
                    elapsed = entry.total_sec - rem
                    progress = max(0.0, min(1.0, elapsed / max(entry.total_sec, 1)))
                    active.append(
                        {
                            "id": entry.id,
                            "label": entry.label,
                            "total_sec": entry.total_sec,
                            "remaining_sec": rem_int,
                            "progress": round(progress, 3),
                        }
                    )
            for tid in expired_ids:
                self._timers.pop(tid, None)

        active.sort(key=lambda item: item["remaining_sec"])
        return {"active": active, "just_finished": just_finished}
