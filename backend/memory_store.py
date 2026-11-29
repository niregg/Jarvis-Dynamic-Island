"""Persistent cross-session memory backed by SQLite FTS5 + USER.md & MEMORY.md."""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

VALID_CATEGORIES = ("user_profile", "fact", "preference", "project", "note")

_CATEGORY_LABELS = {
    "user_profile": "User Profile",
    "fact": "Facts",
    "preference": "Preferences",
    "project": "Projects",
    "note": "Notes",
}

_FTS_TOKEN_RE = re.compile(r"[0-9A-Za-z_]+", re.UNICODE)
_MANUAL_ID_PREFIX_RE = re.compile(r"^\[id:(\d+)\]\s*(.+)$")
_MANUAL_TAGS_SUFFIX_RE = re.compile(r"^(.*?)\s*\(tags:\s*([^)]+)\)\s*$")


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _normalize_category(category: str) -> str:
    cleaned = category.strip().lower().replace(" ", "_")
    aliases = {
        "user": "user_profile",
        "profile": "user_profile",
        "preferences": "preference",
        "pref": "preference",
        "facts": "fact",
        "projects": "project",
        "notes": "note",
    }
    cleaned = aliases.get(cleaned, cleaned)
    return cleaned if cleaned in VALID_CATEGORIES else "note"


def _build_fts_query(raw_query: str) -> str:
    tokens = _FTS_TOKEN_RE.findall(raw_query.strip())
    if not tokens:
        return ""
    seen: list[str] = []
    for tok in tokens:
        low = tok.lower()
        if low not in seen:
            seen.append(low)
    return " OR ".join(f'"{tok}"' for tok in seen[:12])


class MemoryStore:
    """SQLite WAL + FTS5 + Markdown memory engine local to cyber-island/backend/data."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "agent.db"
        self.user_md_path = self.data_dir / "USER.md"
        self.memory_md_path = self.data_dir / "MEMORY.md"

        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()
        self._import_manual_markdown_entries()
        self.sync_markdown_files()

    def _init_schema(self) -> None:
        with self.conn:
            self.conn.executescript(
                """
                PRAGMA journal_mode=WAL;
                PRAGMA foreign_keys=ON;

                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tags TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                    content,
                    category,
                    tags,
                    content='memories',
                    content_rowid='id',
                    tokenize='unicode61'
                );

                CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
                    INSERT INTO memories_fts(rowid, content, category, tags)
                    VALUES (new.id, new.content, new.category, new.tags);
                END;

                CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
                    INSERT INTO memories_fts(memories_fts, rowid, content, category, tags)
                    VALUES ('delete', old.id, old.content, old.category, old.tags);
                END;

                CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
                    INSERT INTO memories_fts(memories_fts, rowid, content, category, tags)
                    VALUES ('delete', old.id, old.content, old.category, old.tags);
                    INSERT INTO memories_fts(rowid, content, category, tags)
                    VALUES (new.id, new.content, new.category, new.tags);
                END;

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
                    content,
                    role UNINDEXED,
                    content='messages',
                    content_rowid='id',
                    tokenize='unicode61'
                );

                CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
                    INSERT INTO messages_fts(rowid, content, role)
                    VALUES (new.id, new.content, new.role);
                END;

                CREATE TRIGGER IF NOT EXISTS messages_ad AFTER DELETE ON messages BEGIN
                    INSERT INTO messages_fts(messages_fts, rowid, content, role)
                    VALUES ('delete', old.id, old.content, old.role);
                END;

                CREATE TRIGGER IF NOT EXISTS messages_au AFTER UPDATE ON messages BEGIN
                    INSERT INTO messages_fts(messages_fts, rowid, content, role)
                    VALUES ('delete', old.id, old.content, old.role);
                    INSERT INTO messages_fts(rowid, content, role)
                    VALUES (new.id, new.content, new.role);
                END;
                """
            )

    def _import_manual_markdown_entries(self) -> None:
        self._import_markdown_file(self.user_md_path, default_category="user_profile")
        self._import_markdown_file(self.memory_md_path, default_category="note")

    def _import_markdown_file(self, path: Path, default_category: str) -> None:
        if not path.exists():
            return
        current_category = default_category
        heading_map = {v.lower(): k for k, v in _CATEGORY_LABELS.items()}
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line.startswith("## "):
                heading = line[3:].strip().lower()
                if heading in heading_map:
                    current_category = heading_map[heading]
                continue
            if not line.startswith("- "):
                continue
            body = line[2:].strip()
            if not body or body.startswith("_(belum ada"):
                continue
            if _MANUAL_ID_PREFIX_RE.match(body):
                continue

            tags: list[str] = []
            tag_match = _MANUAL_TAGS_SUFFIX_RE.match(body)
            if tag_match:
                body = tag_match.group(1).strip()
                tags = [t.strip() for t in tag_match.group(2).split(",") if t.strip()]
            if body:
                self._insert_or_get_memory(current_category, body, tags)

    def _insert_or_get_memory(
        self, category: str, content: str, tags: list[str] | None = None
    ) -> tuple[dict[str, Any], bool]:
        norm_cat = _normalize_category(category)
        cleaned_content = " ".join(content.strip().split())
        if not cleaned_content:
            raise ValueError("Memory content cannot be empty.")

        norm_tags = ", ".join(
            dict.fromkeys(t.strip().lower() for t in (tags or []) if t.strip())
        )
        existing = self.conn.execute(
            """
            SELECT id, category, content, tags, created_at, updated_at
            FROM memories
            WHERE category = ? AND LOWER(content) = LOWER(?)
            LIMIT 1
            """,
            (norm_cat, cleaned_content),
        ).fetchone()

        now = _now_iso()
        if existing is not None:
            existing_dict = dict(existing)
            if norm_tags and norm_tags != existing_dict["tags"]:
                merged = ", ".join(
                    dict.fromkeys(
                        t.strip()
                        for t in (existing_dict["tags"].split(",") + norm_tags.split(","))
                        if t.strip()
                    )
                )
                with self.conn:
                    self.conn.execute(
                        "UPDATE memories SET tags = ?, updated_at = ? WHERE id = ?",
                        (merged, now, existing_dict["id"]),
                    )
                existing_dict["tags"] = merged
                existing_dict["updated_at"] = now
            return existing_dict, False

        with self.conn:
            cur = self.conn.execute(
                """
                INSERT INTO memories (category, content, tags, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (norm_cat, cleaned_content, norm_tags, now, now),
            )
            row = self.conn.execute(
                "SELECT id, category, content, tags, created_at, updated_at FROM memories WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
        return dict(row), True

    def save_memory(
        self, category: str, content: str, tags: list[str] | None = None
    ) -> dict[str, Any]:
        record, created = self._insert_or_get_memory(category, content, tags)
        self.sync_markdown_files()
        record["created"] = created
        return record

    def delete_memory(self, memory_id: int) -> bool:
        with self.conn:
            cur = self.conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        deleted = cur.rowcount > 0
        if deleted:
            self.sync_markdown_files()
        return deleted

    def list_memories(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT id, category, content, tags, created_at, updated_at
            FROM memories
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def search_memories(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        fts_query = _build_fts_query(query)
        rows: list[sqlite3.Row] = []
        if fts_query:
            try:
                rows = self.conn.execute(
                    """
                    SELECT m.id, m.category, m.content, m.tags, m.created_at, m.updated_at,
                           bm25(memories_fts) AS rank
                    FROM memories_fts
                    JOIN memories m ON m.id = memories_fts.rowid
                    WHERE memories_fts MATCH ?
                    ORDER BY rank ASC, m.id DESC
                    LIMIT ?
                    """,
                    (fts_query, limit),
                ).fetchall()
            except sqlite3.OperationalError:
                rows = []

        if not rows and query.strip():
            pattern = f"%{query.strip()}%"
            rows = self.conn.execute(
                """
                SELECT id, category, content, tags, created_at, updated_at, 0.0 AS rank
                FROM memories
                WHERE content LIKE ? OR tags LIKE ? OR category LIKE ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (pattern, pattern, pattern, limit),
            ).fetchall()

        return [dict(r) for r in rows]

    def append_chat(self, role: str, content: str) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO messages (role, content, created_at) VALUES (?, ?, ?)",
                (role, content, _now_iso()),
            )
            return int(cur.lastrowid)

    def recent_chat(self, limit: int = 12) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT id, role, content, created_at
            FROM (
                SELECT * FROM messages ORDER BY id DESC LIMIT ?
            )
            ORDER BY id ASC
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def sync_markdown_files(self) -> None:
        all_rows = self.conn.execute(
            "SELECT id, category, content, tags FROM memories ORDER BY id ASC"
        ).fetchall()

        user_lines = [
            "# USER.md — Profil & Preferensi Pengguna",
            "",
            "Catatan permanen tentang pengguna (sinkron otomatis dengan SQLite FTS5).",
            "",
        ]
        user_items = [r for r in all_rows if r["category"] == "user_profile"]
        if user_items:
            for r in user_items:
                tag_suffix = f" (tags: {r['tags']})" if r["tags"] else ""
                user_lines.append(f"- [id:{r['id']}] {r['content']}{tag_suffix}")
        else:
            user_lines.append("_(belum ada catatan profil pengguna)_")
        self.user_md_path.write_text("\n".join(user_lines) + "\n", encoding="utf-8")

        memory_lines = [
            "# MEMORY.md — Memori Jangka Panjang Cyber Island",
            "",
        ]
        other_categories = [c for c in VALID_CATEGORIES if c != "user_profile"]
        has_any = False
        for cat in other_categories:
            items = [r for r in all_rows if r["category"] == cat]
            if not items:
                continue
            has_any = True
            memory_lines.append(f"## {_CATEGORY_LABELS[cat]}")
            for r in items:
                tag_suffix = f" (tags: {r['tags']})" if r["tags"] else ""
                memory_lines.append(f"- [id:{r['id']}] {r['content']}{tag_suffix}")
            memory_lines.append("")
        if not has_any:
            memory_lines.append("_(belum ada memori jangka panjang tersimpan)_")
            memory_lines.append("")
        self.memory_md_path.write_text("\n".join(memory_lines), encoding="utf-8")

    def build_context(self, max_chars: int = 3000) -> str:
        user_txt = (
            self.user_md_path.read_text(encoding="utf-8").strip()
            if self.user_md_path.exists()
            else ""
        )
        mem_txt = (
            self.memory_md_path.read_text(encoding="utf-8").strip()
            if self.memory_md_path.exists()
            else ""
        )
        combined = f"{user_txt}\n\n{mem_txt}".strip()
        if len(combined) > max_chars:
            return combined[: max_chars - 24] + "\n... [truncated]"
        return combined

    def stats(self) -> dict[str, Any]:
        mem_count = self.conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
        msg_count = self.conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        return {"memories": int(mem_count), "messages": int(msg_count)}

    def close(self) -> None:
        self.conn.close()
