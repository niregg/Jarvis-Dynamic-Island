"""Local offline STT (faster-whisper CUDA/CPU) and Windows SAPI5 TTS (pyttsx3)."""

from __future__ import annotations

import asyncio
import os
import tempfile
import threading
from pathlib import Path
from typing import Any


class VoiceService:
    """Handles lazy-loaded local speech recognition and offline WAV TTS."""

    def __init__(self, model_size: str = "base") -> None:
        self.model_size = model_size
        self._stt_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._model: Any = None
        self._device: str = "unloaded"
        self._last_error: str = ""

    def _ensure_model(self) -> Any:
        if self._model is not None:
            return self._model

        from faster_whisper import WhisperModel

        try:
            self._model = WhisperModel(
                self.model_size, device="cuda", compute_type="float16"
            )
            self._device = "cuda"
            self._last_error = ""
            return self._model
        except Exception as cuda_exc:
            try:
                self._model = WhisperModel(
                    self.model_size, device="cpu", compute_type="int8"
                )
                self._device = "cpu"
                self._last_error = f"CUDA fallback ({cuda_exc})"
                return self._model
            except Exception as cpu_exc:
                self._device = "error"
                self._last_error = str(cpu_exc)
                raise RuntimeError(
                    f"Gagal memuat faster-whisper: {cpu_exc}"
                ) from cpu_exc

    def status(self) -> dict[str, Any]:
        return {
            "model": self.model_size,
            "loaded": self._model is not None,
            "device": self._device,
            "note": self._last_error,
        }

    def transcribe(self, audio_bytes: bytes, suffix: str = ".webm") -> dict[str, Any]:
        if not audio_bytes:
            return {"ok": False, "text": "", "error": "Audio kosong."}

        safe_suffix = suffix if suffix.startswith(".") else f".{suffix}"
        fd, tmp_path = tempfile.mkstemp(suffix=safe_suffix)
        os.close(fd)
        try:
            Path(tmp_path).write_bytes(audio_bytes)
            with self._stt_lock:
                model = self._ensure_model()
                segments, info = model.transcribe(
                    tmp_path,
                    vad_filter=True,
                    beam_size=3,
                )
                text = " ".join(seg.text.strip() for seg in segments).strip()
            return {
                "ok": True,
                "text": text,
                "language": getattr(info, "language", "unknown"),
                "device": self._device,
            }
        finally:
            try:
                Path(tmp_path).unlink(missing_ok=True)
            except OSError:
                pass

    def synthesize_wav(self, text: str) -> bytes:
        cleaned = " ".join((text or "").strip().split())[:600]
        if not cleaned:
            raise ValueError("Teks TTS tidak boleh kosong.")

        fd, tmp_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)

        with self._tts_lock:
            import sys

            if not hasattr(sys, "coinit_flags"):
                sys.coinit_flags = 0
            import comtypes
            import pyttsx3

            comtypes_init = False
            try:
                comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
                comtypes_init = True
            except OSError:
                pass
            engine = None
            try:
                engine = pyttsx3.init()
                engine.setProperty("rate", 178)
                # Prefer Indonesian voice if installed on Windows, otherwise keep default
                for voice in engine.getProperty("voices") or []:
                    vid = f"{getattr(voice, 'id', '')} {getattr(voice, 'name', '')}".lower()
                    if "indonesia" in vid or "id-id" in vid or "andika" in vid:
                        engine.setProperty("voice", voice.id)
                        break

                engine.save_to_file(cleaned, tmp_path)
                engine.runAndWait()
                data = Path(tmp_path).read_bytes()
                if len(data) < 44:
                    raise RuntimeError("Output WAV TTS kosong.")
                return data
            finally:
                if engine is not None:
                    try:
                        engine.stop()
                    except Exception:
                        pass
                if comtypes_init:
                    comtypes.CoUninitialize()
                try:
                    Path(tmp_path).unlink(missing_ok=True)
                except OSError:
                    pass

    async def synthesize_audio(
        self, text: str, engine: str = "edge", lang: str = "id"
    ) -> tuple[bytes, str]:
        """Synthesize natural speech via Edge-TTS, falling back seamlessly to offline pyttsx3 WAV."""
        cleaned = " ".join((text or "").strip().split())[:600]
        if not cleaned:
            raise ValueError("Teks TTS tidak boleh kosong.")

        if (engine or "edge").strip().lower() == "edge":
            voice_map = {
                "id": "id-ID-ArdiNeural",
                "en": "en-US-AriaNeural",
                "jp": "ja-JP-NanamiNeural",
                "ja": "ja-JP-NanamiNeural",
            }
            voice = voice_map.get((lang or "id").strip().lower(), "id-ID-ArdiNeural")
            try:
                import edge_tts

                comm = edge_tts.Communicate(cleaned, voice)
                chunks: list[bytes] = []

                async def _collect() -> bytes:
                    async for item in comm.stream():
                        if item.get("type") == "audio" and item.get("data"):
                            chunks.append(item["data"])
                    return b"".join(chunks)

                mp3_bytes = await asyncio.wait_for(_collect(), timeout=6.0)
                if len(mp3_bytes) > 256:
                    return mp3_bytes, "audio/mpeg"
            except Exception:
                pass

        wav_bytes = await asyncio.to_thread(self.synthesize_wav, cleaned)
        return wav_bytes, "audio/wav"
