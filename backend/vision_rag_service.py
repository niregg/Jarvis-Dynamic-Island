"""Offline WinRT Screen OCR & Local SQLite FTS5 Document RAG Service."""

from __future__ import annotations

import asyncio
import re
import sqlite3
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

_FTS_TOKEN_RE = re.compile(r"[0-9A-Za-z\u3040-\u30ff\u4e00-\u9fff]+")


def _recognize_pil_image_sync(image_loader: Any) -> dict[str, Any]:
    """Run WinRT OcrEngine over a PIL Image returned by image_loader()."""
    import sys

    if not hasattr(sys, "coinit_flags"):
        sys.coinit_flags = 0
    import comtypes
    from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter

    initialized = False
    try:
        comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
        initialized = True
    except OSError:
        pass

    async def _run() -> dict[str, Any]:
        img = image_loader()
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        w, h = img.size
        if w > 1920:
            scale = 1920.0 / w
            img = img.resize((1920, max(1, int(h * scale))))
            w, h = img.size
        dw = DataWriter()
        dw.write_bytes(img.tobytes())
        buf = dw.detach_buffer()
        bmp = SoftwareBitmap.create_copy_from_buffer(
            buf, BitmapPixelFormat.RGBA8, w, h, BitmapAlphaMode.PREMULTIPLIED
        )
        engine = OcrEngine.try_create_from_user_profile_languages()
        if engine is None:
            return {"ok": False, "error": "WinRT OCR Engine tidak tersedia."}
        result = await engine.recognize_async(bmp)
        text = (result.text or "").strip()
        return {"ok": True, "text": text, "width": w, "height": h, "engine": "winrt_ocr"}

    try:
        return asyncio.run(_run())
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        if initialized:
            comtypes.CoUninitialize()


def _extract_screen_ocr_sync() -> dict[str, Any]:
    """Capture primary display via ImageGrab and recognize text using WinRT OcrEngine."""
    from PIL import ImageGrab

    return _recognize_pil_image_sync(ImageGrab.grab)


def _extract_file_ocr_sync(file_path: str) -> dict[str, Any]:
    """Open an image file and extract text using WinRT OcrEngine."""
    from PIL import Image

    target = Path(file_path)
    if not target.exists() or not target.is_file():
        return {"ok": False, "error": "File gambar tidak ditemukan."}
    return _recognize_pil_image_sync(lambda: Image.open(target))


async def capture_screen_ocr() -> dict[str, Any]:
    return await asyncio.to_thread(_extract_screen_ocr_sync)


async def ocr_image_file(file_path: str) -> dict[str, Any]:
    return await asyncio.to_thread(_extract_file_ocr_sync, file_path)


def _chunk_text(text: str, chunk_size: int = 700, overlap: int = 100) -> list[str]:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if not cleaned:
        return []
    chunks: list[str] = []
    start = 0
    step = max(120, chunk_size - overlap)
    while start < len(cleaned):
        piece = cleaned[start : start + chunk_size].strip()
        if piece:
            chunks.append(piece)
        if start + chunk_size >= len(cleaned):
            break
        start += step
    return chunks


class LocalRagService:
    """Thread-safe local PDF/Markdown/Text document index backed by SQLite FTS5."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "rag.db"
        self._lock = threading.Lock()
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _ensure_conn(self) -> sqlite3.Connection:
        try:
            self.conn.execute("SELECT 1")
        except sqlite3.ProgrammingError:
            self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self._init_schema()
        return self.conn

    def _init_schema(self) -> None:
        with self._lock, self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rag_docs (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    path TEXT NOT NULL,
                    chunks_count INTEGER NOT NULL,
                    indexed_at TEXT NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS rag_chunks_fts
                USING fts5(doc_id UNINDEXED, filename UNINDEXED, content)
                """
            )

    def close(self) -> None:
        with self._lock:
            try:
                self.conn.close()
            except sqlite3.Error:
                pass

    def _read_document_text(self, path: Path) -> str:
        ext = path.suffix.lower()
        if ext == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            pages = [page.extract_text() or "" for page in reader.pages[:120]]
            return "\n".join(pages)
        return path.read_text(encoding="utf-8", errors="replace")

    def index_file(self, file_path: str) -> dict[str, Any]:
        p = Path(file_path).resolve()
        if not p.exists() or not p.is_file():
            return {"ok": False, "error": "File tidak ditemukan."}
        if p.suffix.lower() not in {".pdf", ".md", ".txt", ".py", ".js", ".ts", ".json", ".csv"}:
            return {"ok": False, "error": f"Format {p.suffix} belum didukung untuk RAG."}
        try:
            raw_text = self._read_document_text(p)
        except Exception as exc:
            return {"ok": False, "error": f"Gagal membaca dokumen: {exc}"}

        chunks = _chunk_text(raw_text)
        if not chunks:
            return {"ok": False, "error": "Dokumen tidak memiliki teks yang dapat diindeks."}

        doc_id = uuid.uuid4().hex[:8]
        indexed_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._lock:
            conn = self._ensure_conn()
            with conn:
                conn.execute("DELETE FROM rag_docs WHERE path = ?", (str(p),))
                conn.execute(
                    "INSERT INTO rag_docs (id, filename, path, chunks_count, indexed_at) VALUES (?, ?, ?, ?, ?)",
                    (doc_id, p.name, str(p), len(chunks), indexed_at),
                )
                conn.execute("DELETE FROM rag_chunks_fts WHERE filename = ?", (p.name,))
                for ch in chunks:
                    conn.execute(
                        "INSERT INTO rag_chunks_fts (doc_id, filename, content) VALUES (?, ?, ?)",
                        (doc_id, p.name, ch),
                    )
        return {"ok": True, "doc_id": doc_id, "filename": p.name, "chunks": len(chunks)}

    def search(self, query: str, limit: int = 4) -> list[dict[str, Any]]:
        tokens = _FTS_TOKEN_RE.findall((query or "").strip())[:10]
        if not tokens:
            return []
        fts_query = " OR ".join(f'"{tok}"' for tok in tokens)
        with self._lock:
            conn = self._ensure_conn()
            rows = conn.execute(
                """
                SELECT doc_id, filename, content
                FROM rag_chunks_fts
                WHERE rag_chunks_fts MATCH ?
                ORDER BY bm25(rag_chunks_fts)
                LIMIT ?
                """,
                (fts_query, max(1, min(10, int(limit)))),
            ).fetchall()
        return [
            {
                "doc_id": r["doc_id"],
                "filename": r["filename"],
                "snippet": r["content"][:500],
            }
            for r in rows
        ]

    def list_docs(self) -> list[dict[str, Any]]:
        with self._lock:
            conn = self._ensure_conn()
            rows = conn.execute(
                "SELECT id, filename, path, chunks_count, indexed_at FROM rag_docs ORDER BY indexed_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_doc(self, doc_id: str) -> bool:
        with self._lock:
            conn = self._ensure_conn()
            with conn:
                conn.execute("DELETE FROM rag_chunks_fts WHERE doc_id = ?", (doc_id,))
                cur = conn.execute("DELETE FROM rag_docs WHERE id = ?", (doc_id,))
                return cur.rowcount > 0
