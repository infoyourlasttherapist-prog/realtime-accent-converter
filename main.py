#!/usr/bin/env python3
"""
main.py  –  Real-time Indian → American accent converter
──────────────────────────────────────────────────────────
Usage
─────
  python main.py                 # run with .env settings
  python main.py --list-devices  # list all audio devices and exit
  python main.py --test-tts      # synthesise a sample sentence and play it

Typical first run
─────────────────
  1.  cp .env.example .env  &&  nano .env      # add GROQ_API_KEY
  2.  brew install blackhole-2ch               # virtual mic
  3.  In Teams / Meet → Settings → Microphone → select "BlackHole 2ch"
  4.  python main.py
"""

import argparse
import signal
import sys
import time

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from accent_converter.config import Config
from accent_converter.pipeline import Pipeline
from accent_converter.utils import list_audio_devices

console = Console()


# ── CLI argument parsing ──────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="accent_converter",
        description="Real-time Indian → American accent converter (Groq Whisper + Orpheus)",
    )
    p.add_argument(
        "--list-devices",
        action="store_true",
        help="Print all audio devices and exit.",
    )
    p.add_argument(
        "--test-tts",
        action="store_true",
        help="Play a sample TTS utterance through the virtual device and exit.",
    )
    p.add_argument(
        "--silence-ms",
        type=int,
        default=None,
        help="Override SILENCE_THRESHOLD_MS from .env (ms of silence = sentence end).",
    )
    p.add_argument(
        "--vad-level",
        type=int,
        choices=[0, 1, 2, 3],
        default=None,
        help="WebRTC VAD aggressiveness 0 (least) – 3 (most). Default: 2.",
    )
    return p


# ── Status callbacks ──────────────────────────────────────────────────────────

def on_transcript(text: str, latency: float) -> None:
    console.print(
        f"  [bold cyan]◎ Heard   [/bold cyan] {text}  "
        f"[dim](STT {latency*1000:.0f} ms)[/dim]"
    )


def on_speaking(text: str, latency: float) -> None:
    console.print(
        f"  [bold green]◉ Speaking[/bold green] {text}  "
        f"[dim](TTS {latency*1000:.0f} ms)[/dim]"
    )


# ── Test TTS ──────────────────────────────────────────────────────────────────

def run_test_tts(config: Config) -> None:
    import sounddevice as sd
    from accent_converter.tts import TextToSpeech
    from accent_converter.audio_output import AudioOutput

    console.print(Panel("Running TTS test…", style="yellow"))
    tts = TextToSpeech(config)
    out = AudioOutput(config)

    sample = (
        "Hello! This is a test of the real-time accent converter. "
        "You should be hearing an American accent right now."
    )
    console.print(f"  Text: [italic]{sample}[/italic]")

    audio, rate, latency = tts.synthesize(sample)
    console.print(
        f"  TTS latency: {latency*1000:.0f} ms  |  "
        f"Audio: {len(audio)/rate:.2f}s @ {rate} Hz"
    )

    # Always play through speakers for local monitoring during test
    console.print("  Playing through [green]speakers[/green] (local monitor)…")
    sd.play(audio, samplerate=rate, device=None, blocking=True)

    console.print(
        f"\n  Live pipeline will route audio → [green]{out.device_name}[/green]"
    )
    console.print("[bold green]Test complete.[/bold green]")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    args = build_parser().parse_args()

    if args.list_devices:
        list_audio_devices()
        return

    # Build config (reads .env automatically)
    config = Config()

    # Apply CLI overrides
    if args.silence_ms is not None:
        config.silence_threshold_ms = args.silence_ms
    if args.vad_level is not None:
        config.vad_aggressiveness = args.vad_level

    # Validate before touching hardware / network
    try:
        config.validate()
    except ValueError as exc:
        console.print(f"[bold red]Configuration error:[/bold red] {exc}")
        sys.exit(1)

    if args.test_tts:
        run_test_tts(config)
        return

    # ── Print startup banner ─────────────────────────────────────────────
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column(style="dim")
    table.add_column()
    table.add_row("STT model",   config.stt_model)
    table.add_row("TTS model",   f"{config.tts_model}  /  voice: {config.tts_voice}")
    table.add_row("VAD level",   str(config.vad_aggressiveness))
    table.add_row("Silence gap", f"{config.silence_threshold_ms} ms")
    table.add_row("Min speech",  f"{config.min_speech_ms} ms")

    console.print(
        Panel(
            table,
            title="[bold]Accent Converter[/bold]  Indian → American",
            subtitle="Press  Ctrl+C  to stop",
            border_style="bright_blue",
        )
    )

    # ── Start pipeline ───────────────────────────────────────────────────
    pipeline = Pipeline(
        config,
        on_transcript=on_transcript,
        on_speaking=on_speaking,
    )

    # Warn if BlackHole not found
    if not pipeline.virtual_device_found:
        console.print(
            f"[bold yellow]⚠  Virtual device '{config.output_device_name}' not found.[/bold yellow]\n"
            "   Install it:  [bold]brew install blackhole-2ch[/bold]\n"
            "   Falling back to system default output (speakers/headphones).\n"
            "   Teams / Meet will NOT receive the converted audio until BlackHole is set up.\n"
        )
    else:
        console.print(
            f"  Output device: [bold green]{pipeline.output_device}[/bold green]  ✓\n"
            f"  → In Teams/Meet: Settings → Microphone → [bold]{pipeline.output_device}[/bold]\n"
        )

    pipeline.start()
    console.print("[bold green]Listening…[/bold green]  Speak naturally.\n")

    # ── Graceful shutdown on Ctrl+C ──────────────────────────────────────
    def _shutdown(sig, frame):
        console.print("\n[dim]Stopping…[/dim]")
        pipeline.stop()
        s = pipeline.stats()
        console.print(
            f"\n[bold]Session stats[/bold]  "
            f"sentences: {s['sentences']}  |  "
            f"avg STT: {s['avg_stt_ms']:.0f} ms  |  "
            f"avg TTS: {s['avg_tts_ms']:.0f} ms"
        )
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    # Keep the main thread alive
    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
