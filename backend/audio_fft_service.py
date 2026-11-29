"""Real-Time Windows WASAPI Loopback 16-Band FFT Spectrum Analyzer."""

from __future__ import annotations

import math
import threading
import time
from typing import Any

import numpy as np


class AudioFFTService:
    """Lazy-started background WASAPI loopback analyzer producing 16 log-spaced frequency bands."""

    def __init__(self, num_bands: int = 16) -> None:
        self.num_bands = num_bands
        self._lock = threading.Lock()
        self._bands: list[float] = [0.0] * num_bands
        self._last_audio_ts: float = 0.0
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._started = False

    def start(self) -> None:
        with self._lock:
            if self._started:
                return
            self._started = True
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run_loop, name="cyber-fft", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=1.0)

    def _run_loop(self) -> None:
        pa = None
        stream = None
        try:
            import pyaudiowpatch as pyaudio

            pa = pyaudio.PyAudio()
            wasapi_info = pa.get_host_api_info_by_type(pyaudio.paWASAPI)
            default_speakers = pa.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
            if not default_speakers.get("isLoopbackDevice"):
                for loopback in pa.get_loopback_device_info_generator():
                    if default_speakers["name"] in loopback["name"]:
                        default_speakers = loopback
                        break

            rate = int(default_speakers.get("defaultSampleRate") or 48000)
            channels = max(1, min(2, int(default_speakers.get("maxInputChannels") or 2)))
            chunk = 1024
            stream = pa.open(
                format=pyaudio.paInt16,
                channels=channels,
                rate=rate,
                frames_per_buffer=chunk,
                input=True,
                input_device_index=int(default_speakers["index"]),
            )
            window = np.hanning(chunk)
            freqs = np.fft.rfftfreq(chunk, d=1.0 / rate)
            edges = np.geomspace(50.0, min(14000.0, rate * 0.45), self.num_bands + 1)

            while not self._stop_event.is_set():
                try:
                    raw = stream.read(chunk, exception_on_overflow=False)
                except Exception:
                    time.sleep(0.05)
                    continue
                samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                if channels > 1:
                    samples = samples.reshape(-1, channels).mean(axis=1)
                if len(samples) < chunk:
                    continue
                spec = np.abs(np.fft.rfft(samples[:chunk] * window))
                next_bands: list[float] = []
                for idx in range(self.num_bands):
                    mask = (freqs >= edges[idx]) & (freqs < edges[idx + 1])
                    mag = float(np.mean(spec[mask])) if np.any(mask) else 0.0
                    norm = min(1.0, math.log1p(mag * 1.8) / 4.2)
                    next_bands.append(round(norm, 3))
                with self._lock:
                    for idx in range(self.num_bands):
                        self._bands[idx] = round(self._bands[idx] * 0.45 + next_bands[idx] * 0.55, 3)
                    self._last_audio_ts = time.monotonic()
        except Exception:
            pass
        finally:
            if stream is not None:
                try:
                    stream.stop_stream()
                    stream.close()
                except Exception:
                    pass
            if pa is not None:
                try:
                    pa.terminate()
                except Exception:
                    pass

    def get_spectrum(self, fallback_peak: float = 0.0) -> dict[str, Any]:
        if not self._started and fallback_peak > 0.01:
            self.start()

        now = time.monotonic()
        with self._lock:
            fresh = (now - self._last_audio_ts) < 0.6 and any(b > 0.02 for b in self._bands)
            bands = list(self._bands) if fresh else None

        if bands is None:
            p = max(0.0, min(1.0, float(fallback_peak)))
            if p > 0.01:
                bands = [
                    round(max(0.04, min(1.0, p * (0.65 + 0.35 * math.sin(now * 6.0 + i * 0.55)))), 3)
                    for i in range(self.num_bands)
                ]
            else:
                bands = [0.0] * self.num_bands

        bass = round(sum(bands[:4]) / 4.0, 3)
        mid = round(sum(bands[4:11]) / 7.0, 3)
        treble = round(sum(bands[11:]) / max(1, len(bands[11:])), 3)
        return {"bands": bands, "bass": bass, "mid": mid, "treble": treble}
