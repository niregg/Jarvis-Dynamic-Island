"""Local offline STT (faster-whisper CUDA/CPU) and Windows SAPI5 TTS (pyttsx3)."""

from __future__ import annotations

import asyncio
import gc
import io
import os
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "2")

_ALLOWED_WHISPER_MODELS = {"base", "small", "medium", "large-v3-turbo"}
_DEFAULT_PROMPT = (
    "Jarvis, asisten AI Bahasa Indonesia dan Inggris. "
    "Perintah umum: buka aplikasi, atur timer, putar musik, ringkas clipboard, "
    "cek CPU, daftar tugas, terjemahkan teks."
)
_HALLUCINATION_PHRASES = (
    "terima kasih telah menonton",
    "thank you for watching",
    "thanks for watching",
    "subscribe",
    "amara.org",
    "subtitle by",
    "subtitles by",
)


class VoiceService:
    """Handles lazy-loaded local speech recognition and offline WAV TTS."""

    def __init__(self, model_size: str = "small") -> None:
        cleaned = (model_size or "small").strip().lower()
        self.model_size = cleaned if cleaned in _ALLOWED_WHISPER_MODELS else "small"
        self._stt_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._model: Any = None
        self._live_model: Any = None
        self._device: str = "unloaded"
        self._compute_type: str = ""
        self._last_error: str = ""
        self._last_used_ts: float = 0.0
        self._idle_unload_sec: float = 180.0

    def maybe_unload_idle(self) -> bool:
        """Unload cached Whisper models if idle beyond threshold to free RAM/VRAM."""
        if self._model is None and self._live_model is None:
            return False
        if self._last_used_ts <= 0.0 or (time.monotonic() - self._last_used_ts) < self._idle_unload_sec:
            return False
        if not self._stt_lock.acquire(blocking=False):
            return False
        try:
            if (time.monotonic() - self._last_used_ts) < self._idle_unload_sec:
                return False
            self._model = None
            self._live_model = None
            self._device = "unloaded"
            self._compute_type = ""
            gc.collect()
            return True
        finally:
            self._stt_lock.release()

    def set_model_size(self, model_size: str) -> None:
        cleaned = (model_size or "").strip().lower()
        if cleaned not in _ALLOWED_WHISPER_MODELS:
            return
        with self._stt_lock:
            if cleaned != self.model_size:
                self.model_size = cleaned
                self._model = None
                self._device = "unloaded"
                self._compute_type = ""
                self._last_error = ""

    def _ensure_model(self) -> Any:
        if self._model is not None:
            return self._model

        from faster_whisper import WhisperModel

        cuda_errors: list[str] = []
        for compute_type in ("float16", "int8_float16"):
            try:
                self._model = WhisperModel(
                    self.model_size, device="cuda", compute_type=compute_type
                )
                self._device = "cuda"
                self._compute_type = compute_type
                self._last_error = ""
                return self._model
            except Exception as cuda_exc:
                cuda_errors.append(f"{compute_type}: {cuda_exc}")

        try:
            self._model = WhisperModel(
                self.model_size, device="cpu", compute_type="int8"
            )
            self._device = "cpu"
            self._compute_type = "int8"
            self._last_error = f"CUDA fallback ({'; '.join(cuda_errors)})"
            return self._model
        except Exception as cpu_exc:
            self._device = "error"
            self._compute_type = ""
            self._last_error = str(cpu_exc)
            raise RuntimeError(
                f"Gagal memuat faster-whisper: {cpu_exc}"
            ) from cpu_exc

    def _fallback_to_cpu(self, reason: str) -> Any:
        from faster_whisper import WhisperModel

        self._model = WhisperModel(
            self.model_size, device="cpu", compute_type="int8"
        )
        self._device = "cpu"
        self._compute_type = "int8"
        self._last_error = f"CUDA runtime fallback: {reason}"
        return self._model

    def _ensure_live_model(self) -> Any:
        live = getattr(self, "_live_model", None)
        if live is not None:
            return live
        from faster_whisper import WhisperModel

        live = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=4)
        self._live_model = live
        return live

    def status(self) -> dict[str, Any]:
        return {
            "model": self.model_size,
            "loaded": self._model is not None,
            "device": self._device,
            "compute_type": self._compute_type,
            "note": self._last_error,
        }

    def warmup_async(self) -> None:
        if self._model is not None:
            return

        def _bg_load() -> None:
            try:
                with self._stt_lock:
                    self._ensure_model()
            except Exception as exc:
                self._last_error = str(exc)

        t = threading.Thread(target=_bg_load, name="whisper-warmup", daemon=True)
        t.start()

    def _decode_to_float16k(self, audio_bytes: bytes, suffix: str) -> np.ndarray | None:
        import numpy as np

        if suffix.lower() == ".wav":
            try:
                with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
                    n_channels = wf.getnchannels()
                    sampwidth = wf.getsampwidth()
                    framerate = wf.getframerate()
                    raw = wf.readframes(wf.getnframes())
                if sampwidth == 2 and n_channels >= 1 and framerate > 0 and raw:
                    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                    if n_channels > 1:
                        usable = (len(pcm) // n_channels) * n_channels
                        pcm = pcm[:usable].reshape(-1, n_channels).mean(axis=1)
                    if framerate != 16000 and len(pcm) > 1:
                        target_len = max(1, int(round(len(pcm) * 16000.0 / framerate)))
                        xp = np.linspace(0.0, 1.0, num=len(pcm), endpoint=False)
                        x_new = np.linspace(0.0, 1.0, num=target_len, endpoint=False)
                        pcm = np.interp(x_new, xp, pcm).astype(np.float32)
                    return np.ascontiguousarray(pcm, dtype=np.float32)
            except Exception:
                pass

        try:
            import av

            container = av.open(io.BytesIO(audio_bytes))
            resampler = av.AudioResampler(format="flt", layout="mono", rate=16000)
            chunks: list[np.ndarray] = []
            for frame in container.decode(audio=0):
                for resampled in resampler.resample(frame):
                    arr = resampled.to_ndarray()
                    chunks.append(arr.reshape(-1).astype(np.float32))
            for resampled in resampler.resample(None):
                arr = resampled.to_ndarray()
                chunks.append(arr.reshape(-1).astype(np.float32))
            container.close()
            if chunks:
                return np.ascontiguousarray(np.concatenate(chunks), dtype=np.float32)
        except Exception:
            return None
        return None

    def _decode_and_preprocess(
        self, audio_bytes: bytes, suffix: str = ".webm"
    ) -> tuple[np.ndarray | None, float, float]:
        import numpy as np

        samples = self._decode_to_float16k(audio_bytes, suffix)
        if samples is None or len(samples) == 0:
            return None, 0.0, 0.0

        x = samples.astype(np.float32, copy=True)
        x = x - float(np.mean(x))

        # Zero-phase FFT high-pass filter (< 75 Hz) to attenuate laptop fan rumble & AC hum
        n = len(x)
        if n >= 256:
            freqs = np.fft.rfftfreq(n, d=1.0 / 16000.0)
            spec = np.fft.rfft(x)
            spec[freqs < 75.0] = 0.0
            x = np.fft.irfft(spec, n=n).astype(np.float32)

        rms_raw = float(np.sqrt(np.mean(x * x))) if n > 0 else 0.0
        duration_sec = n / 16000.0

        if rms_raw >= 0.0015:
            gain = min(12.0, max(1.0, 0.095 / rms_raw))
            x = x * gain
            peak = float(np.max(np.abs(x)))
            if peak > 0.95:
                x = (np.tanh(x * 1.1) / np.tanh(1.1)).astype(np.float32)

        return np.ascontiguousarray(x, dtype=np.float32), rms_raw, duration_sec

    @staticmethod
    def _collect_segments(segments: Any, rms_raw: float) -> str:
        parts: list[str] = []
        for seg in segments:
            text = (getattr(seg, "text", "") or "").strip()
            if not text:
                continue
            no_speech_prob = float(getattr(seg, "no_speech_prob", 0.0) or 0.0)
            if no_speech_prob > 0.78:
                continue
            lowered = text.lower().strip(" .!,?")
            if rms_raw < 0.005 and any(p in lowered for p in _HALLUCINATION_PHRASES):
                continue
            parts.append(text)
        return " ".join(parts).strip()

    def transcribe(
        self,
        audio_bytes: bytes,
        suffix: str = ".webm",
        language: str | None = None,
        initial_prompt: str | None = None,
    ) -> dict[str, Any]:
        if not audio_bytes:
            return {"ok": False, "text": "", "error": "Audio kosong."}

        samples, rms_raw, duration_sec = self._decode_and_preprocess(audio_bytes, suffix)
        if samples is not None and duration_sec < 0.25:
            return {
                "ok": False,
                "text": "",
                "error": "Rekaman terlalu singkat.",
                "rms_level": round(rms_raw, 4),
                "duration_sec": round(duration_sec, 2),
            }

        lang_clean = (language or "").strip().lower()
        lang_arg = None if (not lang_clean or lang_clean == "auto") else lang_clean
        prompt_arg = (initial_prompt or "").strip() or _DEFAULT_PROMPT

        safe_suffix = suffix if suffix.startswith(".") else f".{suffix}"
        tmp_path: str | None = None
        if samples is None:
            fd, tmp_path = tempfile.mkstemp(suffix=safe_suffix)
            os.close(fd)
            Path(tmp_path).write_bytes(audio_bytes)

        audio_input: Any = samples if samples is not None else tmp_path
        transcribe_kwargs: dict[str, Any] = {
            "language": lang_arg,
            "initial_prompt": prompt_arg,
            "beam_size": 2,
            "best_of": 1,
            "temperature": (0.0, 0.2),
            "condition_on_previous_text": False,
            "no_speech_threshold": 0.6,
            "log_prob_threshold": -1.0,
            "compression_ratio_threshold": 2.4,
            "vad_filter": True,
            "vad_parameters": {
                "threshold": 0.32,
                "min_speech_duration_ms": 140,
                "min_silence_duration_ms": 400,
                "speech_pad_ms": 250,
            },
        }

        t0 = time.perf_counter()
        try:
            with self._stt_lock:
                self._last_used_ts = time.monotonic()
                model = self._ensure_model()
                segments, info = model.transcribe(audio_input, **transcribe_kwargs)
                text = self._collect_segments(segments, rms_raw)

                if not text and rms_raw >= 0.003 and duration_sec >= 0.35:
                    retry_kwargs = dict(transcribe_kwargs)
                    retry_kwargs["vad_filter"] = False
                    retry_kwargs.pop("vad_parameters", None)
                    segments, info = model.transcribe(audio_input, **retry_kwargs)
                    text = self._collect_segments(segments, rms_raw)

            elapsed_ms = round((time.perf_counter() - t0) * 1000)
            warning = ""
            if not text and rms_raw < 0.0025:
                warning = "Suara mikrofon terlalu pelan atau mute. Cek input mikrofon di Pengaturan."

            return {
                "ok": True,
                "text": text,
                "language": getattr(info, "language", lang_arg or "unknown"),
                "language_probability": round(
                    float(getattr(info, "language_probability", 0.0) or 0.0), 3
                ),
                "duration_sec": round(duration_sec, 2),
                "elapsed_ms": elapsed_ms,
                "rms_level": round(rms_raw, 4),
                "model": self.model_size,
                "device": self._device,
                "warning": warning,
            }
        finally:
            if tmp_path is not None:
                try:
                    Path(tmp_path).unlink(missing_ok=True)
                except OSError:
                    pass

    def transcribe_pcm16k_fast(
        self, samples: np.ndarray, language: str | None = None
    ) -> str:
        """Low-latency CPU transcription directly from 16kHz WASAPI loopback audio."""
        text, _, _ = self.transcribe_pcm16k_with_lang(samples, language=language)
        return text

    def transcribe_pcm16k_with_lang(
        self, samples: np.ndarray, language: str | None = None
    ) -> tuple[str, str, float]:
        """Low-latency transcription returning (text, detected_lang, lang_prob)."""
        if samples is None or len(samples) < 9600:
            return "", "", 0.0
        import numpy as np

        x = samples.astype(np.float32, copy=True)
        x = x - float(np.mean(x))
        rms = float(np.sqrt(np.mean(x * x)))
        if rms < 0.008:
            return "", "", 0.0
        gain = min(8.0, max(1.0, 0.09 / rms))
        x = np.ascontiguousarray(np.clip(x * gain, -1.0, 1.0), dtype=np.float32)

        lang_clean = (language or "").strip().lower()
        lang_arg = None if (not lang_clean or lang_clean == "auto") else lang_clean

        lock = getattr(self, "_live_lock", None)
        if lock is None:
            lock = self._stt_lock
        with lock:
            self._last_used_ts = time.monotonic()
            model = self._ensure_live_model()
            segments, info = model.transcribe(
                x,
                language=lang_arg,
                beam_size=1,
                best_of=1,
                temperature=0.0,
                condition_on_previous_text=False,
                no_speech_threshold=0.90,
                vad_filter=False,
            )
            seg_list = list(segments)
            det_lang = str(getattr(info, "language", "") or "").lower()
            det_prob = float(getattr(info, "language_probability", 0.0) or 0.0)
            parts: list[str] = []
            for seg in seg_list:
                txt = (getattr(seg, "text", "") or "").strip()
                if not txt:
                    continue
                if float(getattr(seg, "no_speech_prob", 0.0) or 0.0) > 0.72:
                    continue
                low = txt.lower().strip(" .!,?")
                if any(p in low for p in _HALLUCINATION_PHRASES):
                    continue
                parts.append(txt)
        return " ".join(parts).strip(), det_lang, det_prob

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
