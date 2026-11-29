"""Clipboard Secret Sanitizer & Windows DPAPI Encrypted 2FA (TOTP) Vault."""

from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes
import hashlib
import hmac
import json
import re
import struct
import threading
import time
import uuid
from pathlib import Path
from typing import Any

_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("OpenAI / API Key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("GitHub Token", re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("JWT Token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}\b")),
    ("Private Key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Bearer Token", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._-]{20,}\b")),
]


def is_sensitive_text(text: str) -> tuple[bool, str]:
    """Detect API keys, tokens, private keys, or password assignments in copied text."""
    s = (text or "").strip()
    if not s:
        return False, ""
    for label, pattern in _SECRET_PATTERNS:
        if pattern.search(s):
            return True, label
    if re.search(r"(?i)\b(?:password|passwd|api_?key|secret_?key)\s*[:=]\s*\S{8,}", s):
        return True, "Credential"
    return False, ""


def mask_secret(text: str, label: str = "Secret") -> str:
    """Return a non-leaking masked preview string for clipboard history."""
    kind = label or "Secret"
    return f"🔒 •••• ({kind} • auto-hapus 60d)"


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", ctypes.wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte)),
    ]


def _dpapi_protect(raw: bytes) -> str:
    if hasattr(ctypes, "windll") and hasattr(ctypes.windll, "crypt32"):
        in_buf = (ctypes.c_byte * len(raw)).from_buffer_copy(raw)
        in_blob = _DATA_BLOB(len(raw), in_buf)
        out_blob = _DATA_BLOB()
        if ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(in_blob), "CyberIslandTOTP", None, None, None, 0, ctypes.byref(out_blob)
        ):
            try:
                enc = ctypes.string_at(out_blob.pbData, out_blob.cbData)
                return "dpapi:" + base64.b64encode(enc).decode("ascii")
            finally:
                ctypes.windll.kernel32.LocalFree(out_blob.pbData)
    return "b64:" + base64.b64encode(raw).decode("ascii")


def _dpapi_unprotect(stored: str) -> bytes:
    if stored.startswith("dpapi:") and hasattr(ctypes, "windll"):
        payload = base64.b64decode(stored[6:])
        in_buf = (ctypes.c_byte * len(payload)).from_buffer_copy(payload)
        in_blob = _DATA_BLOB(len(payload), in_buf)
        out_blob = _DATA_BLOB()
        if ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)
        ):
            try:
                return ctypes.string_at(out_blob.pbData, out_blob.cbData)
            finally:
                ctypes.windll.kernel32.LocalFree(out_blob.pbData)
    if stored.startswith("b64:"):
        return base64.b64decode(stored[4:])
    return b""


def compute_totp(base32_secret: str, for_time: float | None = None, step: int = 30) -> tuple[str, int]:
    """Compute RFC 6238 6-digit TOTP code and remaining validity seconds."""
    cleaned = re.sub(r"[\s-]+", "", (base32_secret or "").strip().upper())
    padding = (-len(cleaned)) % 8
    key = base64.b32decode(cleaned + ("=" * padding), casefold=True)
    now = time.time() if for_time is None else float(for_time)
    counter = int(now // step)
    remaining = max(1, step - int(now % step))
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
    return f"{code_int:06d}", remaining


class TotpVaultService:
    """Encrypted local 2FA TOTP vault using Windows DPAPI."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.vault_file = self.data_dir / "totp_vault.json"
        self._lock = threading.Lock()
        self._entries: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if not self.vault_file.exists():
            return []
        try:
            raw = json.loads(self.vault_file.read_text(encoding="utf-8"))
            return raw if isinstance(raw, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _save_locked(self) -> None:
        self.vault_file.write_text(
            json.dumps(self._entries, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def add_secret(self, label: str, secret: str) -> dict[str, Any]:
        cleaned_label = " ".join((label or "").strip().split())[:32] or "Account"
        # Validate Base32 secret before storing
        code, remaining = compute_totp(secret)
        encrypted = _dpapi_protect(secret.strip().encode("utf-8"))
        entry = {
            "id": uuid.uuid4().hex[:8],
            "label": cleaned_label,
            "secret_enc": encrypted,
        }
        with self._lock:
            self._entries.append(entry)
            self._entries = self._entries[:20]
            self._save_locked()
        return {"id": entry["id"], "label": cleaned_label, "code": code, "remaining_sec": remaining}

    def list_codes(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        with self._lock:
            snapshot = list(self._entries)
        for item in snapshot:
            try:
                raw_secret = _dpapi_unprotect(str(item.get("secret_enc") or "")).decode("utf-8")
                code, remaining = compute_totp(raw_secret)
                results.append(
                    {
                        "id": item["id"],
                        "label": item["label"],
                        "code": code,
                        "remaining_sec": remaining,
                    }
                )
            except Exception:
                continue
        return results

    def delete_secret(self, item_id: str) -> bool:
        with self._lock:
            before = len(self._entries)
            self._entries = [e for e in self._entries if e.get("id") != item_id]
            if len(self._entries) != before:
                self._save_locked()
                return True
        return False
