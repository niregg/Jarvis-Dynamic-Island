"""Persistent Quick To-Do List Manager stored in data/todos.json."""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


class TodoService:
    """Thread-safe daily task checklist controllable by UI and Jarvis."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.todos_file = self.data_dir / "todos.json"
        self._lock = threading.Lock()
        self._items: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if not self.todos_file.exists():
            return []
        try:
            raw = json.loads(self.todos_file.read_text(encoding="utf-8"))
            if not isinstance(raw, list):
                return []
            valid: list[dict[str, Any]] = []
            for it in raw:
                if isinstance(it, dict) and it.get("id") and it.get("text"):
                    valid.append(
                        {
                            "id": str(it["id"]),
                            "text": str(it["text"])[:140],
                            "done": bool(it.get("done", False)),
                            "created_at": str(it.get("created_at") or ""),
                        }
                    )
            return valid
        except (OSError, json.JSONDecodeError):
            return []

    def _save_locked(self) -> None:
        self.todos_file.write_text(
            json.dumps(self._items, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def _ordered_locked(self) -> list[dict[str, Any]]:
        pending = [dict(it) for it in self._items if not it.get("done")]
        done = [dict(it) for it in self._items if it.get("done")]
        return pending + done

    def list_items(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._ordered_locked()

    def add_item(self, text: str) -> dict[str, Any]:
        cleaned = " ".join((text or "").strip().split())[:140]
        if not cleaned:
            raise ValueError("Teks tugas tidak boleh kosong.")
        entry = {
            "id": uuid.uuid4().hex[:8],
            "text": cleaned,
            "done": False,
            "created_at": datetime.now().strftime("%H:%M"),
        }
        with self._lock:
            self._items.insert(0, entry)
            self._items = self._items[:50]
            self._save_locked()
            return dict(entry)

    def toggle_item(self, item_id: str) -> dict[str, Any] | None:
        with self._lock:
            for it in self._items:
                if it["id"] == item_id:
                    it["done"] = not bool(it.get("done", False))
                    self._save_locked()
                    return dict(it)
        return None

    def complete_by_query(self, query: str) -> dict[str, Any] | None:
        q = (query or "").strip().lower()
        if not q:
            return None
        with self._lock:
            for it in self._items:
                if not it.get("done") and q in it["text"].lower():
                    it["done"] = True
                    self._save_locked()
                    return dict(it)
        return None

    def delete_item(self, item_id: str) -> bool:
        with self._lock:
            before = len(self._items)
            self._items = [it for it in self._items if it["id"] != item_id]
            if len(self._items) != before:
                self._save_locked()
                return True
        return False

    def update_item(self, item_id: str, text: str) -> dict[str, Any] | None:
        cleaned = " ".join((text or "").strip().split())[:140]
        if not cleaned:
            raise ValueError("Teks tugas tidak boleh kosong.")
        with self._lock:
            for it in self._items:
                if it["id"] == item_id:
                    it["text"] = cleaned
                    self._save_locked()
                    return dict(it)
        return None

    def clear_completed(self) -> int:
        with self._lock:
            before = len(self._items)
            self._items = [it for it in self._items if not it.get("done")]
            removed = before - len(self._items)
            if removed > 0:
                self._save_locked()
            return removed
