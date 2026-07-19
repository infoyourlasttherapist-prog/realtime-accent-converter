import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    # ── Groq ──────────────────────────────────────────────────────────────
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))

    # ── STT ───────────────────────────────────────────────────────────────
    # whisper-large-v3-turbo  ← faster, recommended
    # whisper-large-v3        ← more accurate
    # distil-whisper-large-v3-en ← fastest, English-only
    stt_model: str = field(default_factory=lambda: os.getenv("STT_MODEL", "whisper-large-v3-turbo"))

    # ── TTS ───────────────────────────────────────────────────────────────
    # Orpheus (current model): model=canopylabs/orpheus-v1-english
    # Female voices: autumn, diana, hannah
    # Male voices  : austin, daniel, troy
    tts_model: str = field(default_factory=lambda: os.getenv("TTS_MODEL", "canopylabs/orpheus-v1-english"))
    tts_voice: str = field(default_factory=lambda: os.getenv("TTS_VOICE", "troy"))

    # ── Audio capture ─────────────────────────────────────────────────────
    sample_rate: int = 16_000          # Hz – required by WebRTC VAD
    channels: int = 1
    vad_frame_ms: int = 30             # VAD frame size in ms (10 / 20 / 30)

    # Name of physical mic to use; None → system default
    input_device_name: str | None = field(
        default_factory=lambda: os.getenv("INPUT_DEVICE_NAME") or None
    )

    # ── VAD / sentence detection ──────────────────────────────────────────
    vad_aggressiveness: int = 1        # 0 (least) – 3 (most aggressive)

    silence_threshold_ms: int = field(
    default_factory=lambda: int(os.getenv("SILENCE_THRESHOLD_MS", "120"))
    )
    min_speech_ms: int = field(
    default_factory=lambda: int(os.getenv("MIN_SPEECH_MS", "80"))
    )
    max_record_seconds: int = field(
    default_factory=lambda: int(os.getenv("MAX_RECORD_SECONDS", "3"))
    )

    # ── Virtual audio output ──────────────────────────────────────────────
    # BlackHole 2ch is the recommended free virtual device on macOS.
    # Install: brew install blackhole-2ch
    output_device_name: str = field(
        default_factory=lambda: os.getenv("OUTPUT_DEVICE_NAME", "BlackHole 2ch")
    )

    def validate(self) -> None:
        if not self.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY is not set.\n"
                "  1. Copy .env.example → .env\n"
                "  2. Add your key from https://console.groq.com"
            )
        if self.vad_aggressiveness not in (0, 1, 2, 3):
            raise ValueError("vad_aggressiveness must be 0–3")
        if self.vad_frame_ms not in (10, 20, 30):
            raise ValueError("vad_frame_ms must be 10, 20, or 30")
