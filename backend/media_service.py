"""Native WinRT Windows Media listener (Spotify/browser), cover art, timeline & synced lyrics."""

from __future__ import annotations

import asyncio
import hashlib
import re
import time
import urllib.parse
from datetime import datetime, timezone
from typing import Any

import httpx

_LRC_LINE_RE = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]\s*(.*)")
_JP_CHAR_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
_KAKASI_CONVERTER: Any = None


def _to_romaji(text: str) -> str:
    """Convert Japanese Kana/Kanji lyric lines into space-separated Romaji cleanly."""
    global _KAKASI_CONVERTER
    cleaned = (text or "").strip()
    if not cleaned or not _JP_CHAR_RE.search(cleaned):
        return ""
    try:
        if _KAKASI_CONVERTER is None:
            import pykakasi

            _KAKASI_CONVERTER = pykakasi.kakasi()
        parts = [str(item.get("hepburn") or "").strip() for item in _KAKASI_CONVERTER.convert(cleaned)]
        romaji = " ".join(p for p in parts if p)
        return romaji if romaji.lower() != cleaned.lower() else ""
    except Exception:
        return ""
_TRACK_NOISE_RE = re.compile(
    r"\s*(?:"
    r"[\(\[](?:official\s*(?:music\s*)?(?:video|audio|lyric\s*video|mv)|"
    r"lyrics?|mv|hd|4k|hq|live[^\]\)]*|remaster(?:ed)?[^\]\)]*|"
    r"(?:feat|ft)\.?\s+[^\]\)]*)[\)\]]"
    r"|\|\s*.*$"
    r")",
    re.IGNORECASE,
)
_ARTIST_NOISE_RE = re.compile(r"(?:\s*-\s*topic|\s+vevo)$", re.IGNORECASE)


def _clean_track_query(title: str, artist: str) -> tuple[str, str]:
    clean_title = (title or "").strip()
    clean_artist = _ARTIST_NOISE_RE.sub("", (artist or "").strip()).strip()
    prev = None
    while prev != clean_title:
        prev = clean_title
        clean_title = _TRACK_NOISE_RE.sub("", clean_title).strip()
    clean_title = re.sub(r"\s{2,}", " ", clean_title).strip(" -|")

    generic_artists = {"", "youtube", "unknown artist", "spotify", "various artists"}
    if clean_artist.lower() in generic_artists and " - " in clean_title:
        left, right = clean_title.split(" - ", 1)
        if left.strip() and right.strip():
            clean_artist = left.strip()
            clean_title = right.strip()
    return clean_title, clean_artist


def _parse_lrc(synced: str) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    for line in (synced or "").splitlines():
        match = _LRC_LINE_RE.match(line.strip())
        if match:
            mins = int(match.group(1))
            secs = float(match.group(2))
            text = match.group(3).strip()
            if text:
                parsed.append({"time": round(mins * 60 + secs, 2), "text": text})
    parsed.sort(key=lambda item: item["time"])
    return parsed


def _select_best_lrclib_hit(
    items: list[dict[str, Any]], clean_title: str, clean_artist: str
) -> dict[str, Any] | None:
    if not items:
        return None
    t_low = clean_title.lower()
    a_low = clean_artist.lower()
    best_item: dict[str, Any] | None = None
    best_score = -1
    for item in items:
        synced = (item.get("syncedLyrics") or "").strip()
        plain = (item.get("plainLyrics") or "").strip()
        if not synced and not plain:
            continue
        score = 10 if synced else 1
        item_title = str(item.get("trackName") or "").lower()
        item_artist = str(item.get("artistName") or "").lower()
        if t_low and (t_low in item_title or item_title in t_low):
            score += 4
        if a_low and (a_low in item_artist or item_artist in a_low):
            score += 3
        if score > best_score:
            best_score = score
            best_item = item
    return best_item


_MUSIC_APP_HINTS = (
    "spotify",
    "applemusic",
    "itunes",
    "foobar",
    "musicbee",
    "aimp",
    "winamp",
    "deezer",
    "tidal",
    "amazonmusic",
    "soundcloud",
    "youtubemusic",
    "yandexmusic",
)
_VIDEO_APP_HINTS = (
    "vlc",
    "mpv",
    "potplayer",
    "mpc-hc",
    "mpc-be",
    "netflix",
    "disney",
    "primevideo",
    "plex",
    "kodi",
    "twitch",
)
_VIDEO_TITLE_RE = re.compile(
    r"(?:\bpodcast\b|\bvlog\b|\bepisode\b|\bep\.?\s*\d+\b|\bpart\s*\d+\b|"
    r"\breview\b|\bunboxing\b|\btutorial\b|\bhow\s+to\b|\bgameplay\b|"
    r"\bwalkthrough\b|\bplaythrough\b|\breaction\b|\breacts?\b|\blivestream\b|"
    r"\bhighlights?\b|\binterview\b|\bdocumentary\b|\btrailer\b|\bexplained\b|"
    r"\bi\s+tried\b|\btrying\b|\beating\b|\bcooking\b|\brecipe\b|\bchallenge\b|"
    r"\btier\s+list\b|\branking\b|#?shorts\b|\bmukbang\b|\bberita\b|"
    r"\bpembahasan\b|\bcara\s+|\bnyobain\b|\bmencoba\b)",
    re.IGNORECASE,
)
_MUSIC_TITLE_RE = re.compile(
    r"(?:official\s*(?:music\s*)?(?:video|audio|lyric\s*video|mv)|"
    r"\blyrics?\b|\blirik\b|\[mv\]|\(mv\)|\bm/v\b|\bmusic\s+video\b|"
    r"\bacoustic\b|\bremix\b|\bcover\b|\b(?:feat|ft)\.|\bost\b|"
    r"\btheme\s+song\b|\bvisualizer\b|\blive\s+performance\b|\bprod\.)",
    re.IGNORECASE,
)


def _classify_media_kind(
    app_id: str, title: str, artist: str, album: str, duration_sec: float
) -> str:
    """Classify active GSMTC session as 'music' or 'video'."""
    app_low = (app_id or "").lower()
    if any(hint in app_low for hint in _MUSIC_APP_HINTS):
        return "music"
    if any(hint in app_low for hint in _VIDEO_APP_HINTS):
        return "video"

    if (album or "").strip():
        return "music"
    if _ARTIST_NOISE_RE.search(artist or ""):
        return "music"
    if _VIDEO_TITLE_RE.search(title or ""):
        return "video"
    if duration_sec > 540:
        return "video"
    if _MUSIC_TITLE_RE.search(title or ""):
        return "music"
    if " - " in (title or "") and 45 <= duration_sec <= 540:
        return "music"
    return "video"


class MediaService:
    """Zero-subprocess WinRT GSMTC reader with async lrclib synced lyrics & cover art."""

    def __init__(self) -> None:
        self._last_track_key: tuple[str, str, str] | None = None
        self._cached_lyrics: list[dict[str, Any]] = []
        self._has_synced_lyrics: bool = False
        self._has_plain_lyrics: bool = False
        self._current_media_kind: str = "music"
        self._cached_cover_bytes: bytes = b""
        self._cover_version: str = ""
        self._lyrics_task: asyncio.Task[None] | None = None
        self._last_media_snapshot: dict[str, Any] = self._inactive_payload()
        self._gsmtc_manager: Any = None
        self._sessions_cache: tuple[float, list[dict[str, Any]]] | None = None

    def get_cover_bytes(self) -> bytes:
        return self._cached_cover_bytes

    async def _get_manager(self) -> Any:
        # GSMTC RequestAsync costs 2-3s on this machine; acquire once and reuse the session manager.
        if self._gsmtc_manager is None:
            from winrt.windows.media.control import (
                GlobalSystemMediaTransportControlsSessionManager as GSMTCManager,
            )

            self._gsmtc_manager = await asyncio.wait_for(GSMTCManager.request_async(), timeout=8.0)
        return self._gsmtc_manager

    def get_cached_media_summary(self) -> dict[str, Any]:
        snap = self._last_media_snapshot or self._inactive_payload()
        return {
            "active": bool(snap.get("active")),
            "title": str(snap.get("title") or ""),
            "artist": str(snap.get("artist") or ""),
            "is_playing": bool(snap.get("is_playing")),
            "current_lyric": str(snap.get("current_lyric") or ""),
        }

    async def _read_thumbnail_bytes(self, props: Any) -> bytes:
        try:
            thumb_ref = props.thumbnail
            if thumb_ref is None:
                return b""
            from winrt.windows.storage.streams import DataReader

            stream = await asyncio.wait_for(thumb_ref.open_read_async(), timeout=2.5)
            size = int(stream.size)
            if size <= 0 or size > 4 * 1024 * 1024:
                return b""
            reader = DataReader(stream.get_input_stream_at(0))
            await asyncio.wait_for(reader.load_async(size), timeout=2.5)
            buf = bytearray(size)
            reader.read_bytes(buf)
            reader.close()
            stream.close()
            return bytes(buf)
        except Exception:
            return b""

    async def _fetch_lyrics_bg(self, title: str, artist: str) -> None:
        plain_fallback: list[dict[str, Any]] = []
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                url = (
                    "https://lrclib.net/api/get"
                    f"?track_name={urllib.parse.quote(title)}"
                    f"&artist_name={urllib.parse.quote(artist)}"
                )
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    parsed = _parse_lrc(data.get("syncedLyrics") or "")
                    if parsed:
                        if self._last_track_key == (title, artist, "music"):
                            self._cached_lyrics = parsed
                            self._has_synced_lyrics = True
                            self._has_plain_lyrics = False
                        return
                    plain = (data.get("plainLyrics") or "").strip()
                    if plain:
                        lines = [ln.strip() for ln in plain.splitlines() if ln.strip()]
                        plain_fallback = [
                            {"time": float(i * 4), "text": ln} for i, ln in enumerate(lines[:80])
                        ]

                clean_title, clean_artist = _clean_track_query(title, artist)
                queries = []
                if clean_title and clean_artist:
                    queries.append(f"{clean_title} {clean_artist}")
                if clean_title:
                    queries.append(clean_title)

                for q in queries:
                    search_url = f"https://lrclib.net/api/search?q={urllib.parse.quote(q)}"
                    sresp = await client.get(search_url)
                    if sresp.status_code != 200:
                        continue
                    hits = sresp.json()
                    if not isinstance(hits, list):
                        continue
                    best = _select_best_lrclib_hit(hits, clean_title, clean_artist)
                    if not best:
                        continue
                    parsed = _parse_lrc(best.get("syncedLyrics") or "")
                    if parsed:
                        if self._last_track_key == (title, artist, "music"):
                            self._cached_lyrics = parsed
                            self._has_synced_lyrics = True
                            self._has_plain_lyrics = False
                        return
                    if not plain_fallback:
                        plain = (best.get("plainLyrics") or "").strip()
                        if plain:
                            lines = [ln.strip() for ln in plain.splitlines() if ln.strip()]
                            plain_fallback = [
                                {"time": float(i * 4), "text": ln} for i, ln in enumerate(lines[:80])
                            ]

            if plain_fallback and self._last_track_key == (title, artist, "music"):
                self._cached_lyrics = plain_fallback
                self._has_synced_lyrics = False
                self._has_plain_lyrics = True
                return
        except asyncio.CancelledError:
            raise
        except Exception:
            pass

        if self._last_track_key == (title, artist, "music"):
            self._cached_lyrics = [{"time": 0.0, "text": f"♪ {title} - {artist} ♪"}]
            self._has_synced_lyrics = False
            self._has_plain_lyrics = False

    def _is_instrumental_text(self, text: str) -> bool:
        cleaned = (text or "").strip()
        if not cleaned:
            return True
        if cleaned.startswith("♪") and cleaned.endswith("♪"):
            return True
        low = cleaned.lower()
        return low in {"...", "instrumental", "[instrumental]", "(instrumental)", "music"}

    def _resolve_lyrics_window(self, position_sec: float) -> dict[str, Any]:
        if not self._cached_lyrics:
            return {
                "prev_lyric": "",
                "current_lyric": "Menunggu lirik...",
                "next_lyric": "",
                "has_synced_lyrics": False,
                "lyric_start_sec": 0.0,
                "lyric_end_sec": 0.0,
                "lyric_progress": 0.0,
                "is_singing_line": False,
            }

        first_time = float(self._cached_lyrics[0]["time"])
        if self._has_synced_lyrics and position_sec + 0.15 < first_time:
            return {
                "prev_lyric": "",
                "current_lyric": "♪ Intro ♪",
                "next_lyric": self._cached_lyrics[0]["text"],
                "has_synced_lyrics": True,
                "lyric_start_sec": 0.0,
                "lyric_end_sec": first_time,
                "lyric_progress": 0.0,
                "is_singing_line": False,
            }

        idx = 0
        for i, item in enumerate(self._cached_lyrics):
            if item["time"] <= position_sec + 0.35:
                idx = i
            else:
                break

        prev_txt = self._cached_lyrics[idx - 1]["text"] if idx > 0 else ""
        curr_item = self._cached_lyrics[idx]
        curr_txt = curr_item["text"]
        next_txt = (
            self._cached_lyrics[idx + 1]["text"]
            if idx + 1 < len(self._cached_lyrics)
            else ""
        )

        start_sec = float(curr_item["time"])
        if idx + 1 < len(self._cached_lyrics):
            end_sec = float(self._cached_lyrics[idx + 1]["time"])
        else:
            end_sec = start_sec + max(3.5, min(7.0, len(curr_txt) * 0.18))
        span = max(0.8, end_sec - start_sec)
        progress = max(0.0, min(1.0, (position_sec - start_sec) / span))

        is_singing = (
            self._has_synced_lyrics
            and not self._is_instrumental_text(curr_txt)
            and (position_sec - start_sec) <= min(span + 1.2, 10.5)
        )

        return {
            "prev_lyric": prev_txt,
            "current_lyric": curr_txt,
            "next_lyric": next_txt,
            "has_synced_lyrics": self._has_synced_lyrics,
            "lyric_start_sec": round(start_sec, 2),
            "lyric_end_sec": round(end_sec, 2),
            "lyric_progress": round(progress, 3),
            "is_singing_line": is_singing,
        }

    async def get_current_media(
        self,
        preferred_app: str = "",
        lyric_offset_sec: float = 0.0,
        kind_override: str = "auto",
    ) -> dict[str, Any]:
        try:
            from winrt.windows.media.control import (
                GlobalSystemMediaTransportControlsSessionManager as GSMTCManager,
                GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
            )

            manager = await self._get_manager()
            all_sessions = list(manager.get_sessions() or [])
            session = manager.get_current_session()

            pref_low = (preferred_app or "").strip().lower()
            for s in all_sessions:
                aid = str(getattr(s, "source_app_user_model_id", "") or "")
                if pref_low and aid.lower() == pref_low:
                    session = s

            # Per-session metadata is only needed for the session picker; refreshing it every
            # 120ms tick with sequential WinRT awaits cost ~1s per session, so cache for 3s.
            now_mono = time.monotonic()
            sess_cache = getattr(self, "_sessions_cache", None)
            if sess_cache is not None and (now_mono - sess_cache[0]) < 3.0:
                sessions_meta = sess_cache[1]
            else:
                async def _session_meta(s: Any) -> dict[str, Any]:
                    aid = str(getattr(s, "source_app_user_model_id", "") or "")
                    label = aid.removesuffix(".exe").removesuffix(".EXE") or "Media"
                    playing = False
                    s_title = ""
                    try:
                        playing = s.get_playback_info().playback_status == PlaybackStatus.PLAYING
                        p_info = await asyncio.wait_for(s.try_get_media_properties_async(), timeout=0.6)
                        s_title = (p_info.title or "").strip()[:36]
                    except Exception:
                        pass
                    return {"app_id": aid, "label": label, "title": s_title, "is_playing": playing}

                sessions_meta = list(await asyncio.gather(*(_session_meta(s) for s in all_sessions)))
                self._sessions_cache = (now_mono, sessions_meta)

            if session is None:
                self._last_media_snapshot = self._inactive_payload()
                return self._last_media_snapshot

            props = await asyncio.wait_for(session.try_get_media_properties_async(), timeout=2.5)
            info = session.get_playback_info()
            timeline = session.get_timeline_properties()

            title = (props.title or "").strip()
            artist = (props.artist or "").strip()
            album = (props.album_title or "").strip()

            status_map = {
                PlaybackStatus.PLAYING: "Playing",
                PlaybackStatus.PAUSED: "Paused",
                PlaybackStatus.STOPPED: "Stopped",
                PlaybackStatus.CHANGING: "Changing",
                PlaybackStatus.OPENED: "Opened",
                PlaybackStatus.CLOSED: "Closed",
            }
            status_str = status_map.get(info.playback_status, "Stopped")

            if not title:
                self._last_media_snapshot = self._inactive_payload()
                return self._last_media_snapshot

            duration_sec = max(0.0, timeline.end_time.total_seconds())
            pos_sec = max(0.0, timeline.position.total_seconds())
            if status_str == "Playing" and timeline.last_updated_time is not None:
                try:
                    last_upd = timeline.last_updated_time
                    if last_upd.tzinfo is None:
                        last_upd = last_upd.replace(tzinfo=timezone.utc)
                    elapsed = (datetime.now(timezone.utc) - last_upd).total_seconds()
                    if 0 <= elapsed < 3600:
                        pos_sec += elapsed
                except Exception:
                    pass
            if duration_sec > 0:
                pos_sec = min(pos_sec, duration_sec)

            app_id = str(getattr(session, "source_app_user_model_id", "") or "")
            ov = (kind_override or "auto").strip().lower()
            if ov in ("music", "video"):
                media_kind = ov
            else:
                media_kind = _classify_media_kind(app_id, title, artist, album, duration_sec)
            self._current_media_kind = media_kind

            track_key = (title, artist, media_kind)
            if track_key != self._last_track_key:
                self._last_track_key = track_key
                self._has_synced_lyrics = False
                self._has_plain_lyrics = False
                self._cached_cover_bytes = await self._read_thumbnail_bytes(props)
                self._cover_version = (
                    hashlib.sha1(self._cached_cover_bytes).hexdigest()[:10]
                    if self._cached_cover_bytes
                    else ""
                )
                if self._lyrics_task is not None and not self._lyrics_task.done():
                    self._lyrics_task.cancel()
                if media_kind == "video":
                    self._cached_lyrics = []
                    self._lyrics_task = None
                else:
                    self._cached_lyrics = [{"time": 0.0, "text": f"Mencari lirik: {title}..."}]
                    self._lyrics_task = asyncio.create_task(
                        self._fetch_lyrics_bg(title, artist)
                    )

            effective_pos = max(0.0, pos_sec + float(lyric_offset_sec or 0.0))
            if media_kind == "video":
                lyric_window = {
                    "prev_lyric": "",
                    "current_lyric": f"Menonton video • {artist}" if artist else "Menonton video",
                    "next_lyric": "",
                    "current_lyric_romaji": "",
                    "has_synced_lyrics": False,
                    "has_plain_lyrics": False,
                    "lyric_start_sec": 0.0,
                    "lyric_end_sec": 0.0,
                    "lyric_progress": 0.0,
                    "is_singing_line": False,
                }
            else:
                resolved = self._resolve_lyrics_window(effective_pos)
                romaji = _to_romaji(resolved["current_lyric"]) if resolved["is_singing_line"] else ""
                lyric_window = {
                    **resolved,
                    "current_lyric_romaji": romaji,
                    "has_plain_lyrics": self._has_plain_lyrics,
                }
            payload = {
                "active": True,
                "media_kind": media_kind,
                "source_app": app_id,
                "sessions": sessions_meta,
                "title": title,
                "artist": artist or "Unknown Artist",
                "album": album,
                "status": status_str,
                "is_playing": status_str == "Playing",
                "position_sec": round(pos_sec, 1),
                "duration_sec": round(duration_sec, 1),
                "has_cover": bool(self._cached_cover_bytes),
                "cover_version": self._cover_version,
                **lyric_window,
            }
            self._last_media_snapshot = payload
            return payload
        except Exception:
            self._sessions_cache = None
            self._last_media_snapshot = self._inactive_payload()
            return self._last_media_snapshot

    async def control(self, action: str) -> dict[str, Any]:
        act = (action or "").strip().lower()
        try:
            manager = await self._get_manager()
            session = manager.get_current_session()
            if session is None:
                return {"ok": False, "error": "Tidak ada pemutar media aktif."}

            if act in ("play_pause", "toggle"):
                ok = await asyncio.wait_for(session.try_toggle_play_pause_async(), timeout=2.5)
            elif act == "play":
                ok = await asyncio.wait_for(session.try_play_async(), timeout=2.5)
            elif act == "pause":
                ok = await asyncio.wait_for(session.try_pause_async(), timeout=2.5)
            elif act in ("next", "skip"):
                ok = await asyncio.wait_for(session.try_skip_next_async(), timeout=2.5)
            elif act in ("prev", "previous", "back"):
                ok = await asyncio.wait_for(session.try_skip_previous_async(), timeout=2.5)
            else:
                return {"ok": False, "error": f"Aksi media tidak dikenal: {action}"}
            return {"ok": bool(ok), "action": act}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    async def seek(self, position_sec: float) -> dict[str, Any]:
        target_sec = max(0.0, float(position_sec))
        ticks = int(round(target_sec * 10_000_000))
        try:
            manager = await self._get_manager()
            session = manager.get_current_session()
            if session is None:
                return {"ok": False, "error": "Tidak ada pemutar media aktif."}

            ok = await asyncio.wait_for(
                session.try_change_playback_position_async(ticks), timeout=2.5
            )
            return {"ok": bool(ok), "position_sec": round(target_sec, 2)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @staticmethod
    def _inactive_payload() -> dict[str, Any]:
        return {
            "active": False,
            "media_kind": "none",
            "source_app": "",
            "sessions": [],
            "title": "Tidak ada lagu aktif",
            "artist": "Spotify / Media Player",
            "album": "",
            "status": "Stopped",
            "is_playing": False,
            "position_sec": 0.0,
            "duration_sec": 0.0,
            "has_cover": False,
            "cover_version": "",
            "prev_lyric": "",
            "current_lyric": "Putar lagu di Spotify atau browser untuk lirik sinkron.",
            "next_lyric": "",
            "current_lyric_romaji": "",
            "has_synced_lyrics": False,
            "has_plain_lyrics": False,
            "lyric_start_sec": 0.0,
            "lyric_end_sec": 0.0,
            "lyric_progress": 0.0,
            "is_singing_line": False,
        }
