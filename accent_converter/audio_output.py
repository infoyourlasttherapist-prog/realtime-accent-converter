"""
audio_output.py
───────────────
Plays processed audio to a virtual audio device (BlackHole) so that
Teams / Google Meet picks it up as the active microphone.

How it works on macOS
─────────────────────
1. Install BlackHole 2ch:   brew install blackhole-2ch
2. In Teams / Meet → Settings → Microphone → select "BlackHole 2ch"
3. This module plays TTS audio directly into that virtual device.
4. While TTS is playing, the physical mic is "muted" in software so
   the playback cannot loop back into the pipeline.

If BlackHole is not found, playback falls back to the system default
output (your speakers / headphones) – useful for testing.
"""

import threading
from typing import Optional

import numpy as np
import sounddevice as sd

from .config import Config
from .utils import find_device_index, resample_audio


class AudioOutput:
    def __init__(self, config: Config) -> None:
        self._device_idx: Optional[int] = find_device_index(
            config.output_device_name, kind="output"
        )
        self._device_name = config.output_device_name
        self._is_playing = threading.Event()

    @property
    def found_virtual_device(self) -> bool:
        return self._device_idx is not None

    @property
    def device_name(self) -> str:
        if self._device_idx is not None:
            return sd.query_devices(self._device_idx)["name"]
        return "System Default Output"

    @property
    def is_playing(self) -> bool:
        return self._is_playing.is_set()

    def play(self, audio: np.ndarray, sample_rate: int) -> None:
        """
        Block until *audio* has finished playing through the virtual device.
        Sets the ``is_playing`` flag for the pipeline to suppress mic capture.
        """
        # BlackHole typically expects 44100 or 48000 Hz.
        # Query the device's preferred rate and resample if needed.
        target_rate = sample_rate
        if self._device_idx is not None:
            device_info = sd.query_devices(self._device_idx)
            preferred = int(device_info.get("default_samplerate", sample_rate))
            if preferred != sample_rate:
                audio = resample_audio(audio, sample_rate, preferred)
                target_rate = preferred

        self._is_playing.set()
        try:
            sd.play(
                audio,
                samplerate=target_rate,
                device=self._device_idx,
                blocking=True,
            )
        finally:
            self._is_playing.clear()

    def play_stream(self, chunk_iter, sample_rate: int) -> None:
        """
        Play streaming PCM chunks as they arrive — starts audio output as
        soon as the first chunk is received rather than waiting for the full
        TTS response.  This is the main latency optimisation for live calls.
        """
        target_rate = sample_rate
        if self._device_idx is not None:
            device_info = sd.query_devices(self._device_idx)
            preferred = int(device_info.get("default_samplerate", sample_rate))
            if preferred != sample_rate:
                target_rate = preferred

        self._is_playing.set()
        try:
            with sd.OutputStream(
                samplerate=target_rate,
                channels=1,
                dtype="float32",
                device=self._device_idx,
                blocksize=2048,
            ) as stream:
                for chunk in chunk_iter:
                    if len(chunk) == 0:
                        continue
                    if target_rate != sample_rate:
                        chunk = resample_audio(chunk, sample_rate, target_rate)
                    stream.write(chunk)
        finally:
            self._is_playing.clear()

    def stop(self) -> None:
        """Abort any in-progress playback."""
        sd.stop()
        self._is_playing.clear()
