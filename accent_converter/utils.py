import io
import wave
from typing import Optional

import numpy as np
import sounddevice as sd


# ── Audio device helpers ──────────────────────────────────────────────────────

def list_audio_devices() -> None:
    """Pretty-print all available audio devices."""
    devices = sd.query_devices()
    print("\n  idx  name                                  in  out")
    print("  " + "-" * 58)
    for i, d in enumerate(devices):
        marker = " ◀" if i == sd.default.device[0] or i == sd.default.device[1] else ""
        print(
            f"  {i:>3}  {d['name']:<38}"
            f"  {d['max_input_channels']:>2}   {d['max_output_channels']:>2}{marker}"
        )
    print()


def find_device_index(name: str, kind: str = "output") -> Optional[int]:
    """
    Return the first device index whose name contains *name* (case-insensitive)
    and has at least one channel of the requested *kind* ('input' or 'output').
    Returns None if no match.
    """
    key = "max_output_channels" if kind == "output" else "max_input_channels"
    for i, d in enumerate(sd.query_devices()):
        if name.lower() in d["name"].lower() and d[key] > 0:
            return i
    return None


# ── WAV ↔ numpy helpers ───────────────────────────────────────────────────────

def numpy_to_wav_bytes(audio: np.ndarray, sample_rate: int = 16_000) -> bytes:
    """
    Convert a 1-D int16 numpy array to WAV bytes (in-memory).
    Used to feed raw captured audio to the Groq Whisper API.
    """
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)      # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(audio.tobytes())
    buf.seek(0)
    return buf.read()


def wav_bytes_to_numpy(wav_bytes: bytes) -> tuple[np.ndarray, int]:
    """
    Parse WAV bytes and return (float32 audio array in [-1, 1], sample_rate).
    Handles mono and stereo; always returns mono.
    """
    buf = io.BytesIO(wav_bytes)
    with wave.open(buf, "rb") as wf:
        n_channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        sample_rate = wf.getframerate()
        raw = wf.readframes(wf.getnframes())

    dtype_map = {1: np.uint8, 2: np.int16, 4: np.int32}
    dtype = dtype_map.get(sample_width, np.int16)
    audio = np.frombuffer(raw, dtype=dtype)

    if n_channels > 1:
        audio = audio.reshape(-1, n_channels).mean(axis=1).astype(dtype)

    # Normalise to float32 [-1, 1]
    max_val = float(np.iinfo(dtype).max) if np.issubdtype(dtype, np.signedinteger) else 255.0
    return audio.astype(np.float32) / max_val, sample_rate


def resample_audio(audio: np.ndarray, orig_rate: int, target_rate: int) -> np.ndarray:
    """Resample float32 audio to target_rate using scipy."""
    if orig_rate == target_rate:
        return audio
    from scipy import signal as scipy_signal
    n_samples = int(len(audio) * target_rate / orig_rate)
    return scipy_signal.resample(audio, n_samples).astype(np.float32)
