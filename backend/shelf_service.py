"""Temporary drag-and-drop File Shelf persisted to data/shelf.json."""

from __future__ import annotations

import json
import os
import subprocess
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024.0:.1f} KB"
    if num_bytes < 1024 * 1024 * 1024:
        return f"{num_bytes / (1024.0 ** 2):.1f} MB"
    return f"{num_bytes / (1024.0 ** 3):.2f} GB"


class ShelfService:
    """Manages temporary file tray items for drag-in / drag-out workflows."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.shelf_file = self.data_dir / "shelf.json"
        self._items: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if not self.shelf_file.exists():
            return []
        try:
            raw = json.loads(self.shelf_file.read_text(encoding="utf-8"))
            return raw if isinstance(raw, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _save(self) -> None:
        self.shelf_file.write_text(
            json.dumps(self._items, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def _enrich(self, item: dict[str, Any]) -> dict[str, Any]:
        p = Path(item["path"])
        exists = p.exists()
        is_dir = p.is_dir() if exists else False
        size_bytes = p.stat().st_size if (exists and not is_dir) else 0
        ext = "DIR" if is_dir else (p.suffix.lstrip(".").upper()[:5] or "FILE")
        return {
            "id": item["id"],
            "name": p.name or item["name"],
            "path": str(p),
            "ext": ext,
            "is_dir": is_dir,
            "exists": exists,
            "size_bytes": size_bytes,
            "size_label": "Folder" if is_dir else (_format_size(size_bytes) if exists else "Missing"),
            "added_at": item.get("added_at", ""),
        }

    def list_items(self) -> list[dict[str, Any]]:
        return [self._enrich(it) for it in self._items]

    def add_files(self, paths: list[str]) -> list[dict[str, Any]]:
        existing_paths = {os.path.normcase(os.path.abspath(it["path"])) for it in self._items}
        added: list[dict[str, Any]] = []
        now = datetime.now().strftime("%H:%M")

        for raw_path in paths:
            cleaned = (raw_path or "").strip()
            if not cleaned:
                continue
            resolved = str(Path(cleaned).resolve())
            norm_key = os.path.normcase(resolved)
            if not Path(resolved).exists() or norm_key in existing_paths:
                continue
            existing_paths.add(norm_key)
            entry = {
                "id": uuid.uuid4().hex[:8],
                "name": Path(resolved).name,
                "path": resolved,
                "added_at": now,
            }
            self._items.insert(0, entry)
            added.append(self._enrich(entry))

        if added:
            self._items = self._items[:24]
            self._save()
        return added

    def remove_item(self, item_id: str) -> bool:
        before = len(self._items)
        self._items = [it for it in self._items if it["id"] != item_id]
        if len(self._items) != before:
            self._save()
            return True
        return False

    def clear(self) -> None:
        self._items = []
        self._save()

    def _find(self, item_id: str) -> dict[str, Any] | None:
        for it in self._items:
            if it["id"] == item_id:
                return it
        return None

    def open_item(self, item_id: str) -> bool:
        it = self._find(item_id)
        if not it or not Path(it["path"]).exists():
            return False
        os.startfile(it["path"])
        return True

    def reveal_item(self, item_id: str) -> bool:
        it = self._find(item_id)
        if not it or not Path(it["path"]).exists():
            return False
        subprocess.Popen(["explorer", f"/select,{it['path']}"])
        return True
