# Accent Converter — Real-time Indian → American Accent

Converts your spoken Indian-English to an American accent in real time using:

| Stage | Technology |
|---|---|
| Speech → Text | **Groq Whisper** (`whisper-large-v3-turbo`) |
| Text → Speech | **Groq Orpheus / PlayAI TTS** (American voice) |
| Virtual mic routing | **BlackHole 2ch** (macOS) |

---

## How it works

```
Physical Mic  →  WebRTC VAD  →  Groq Whisper STT
                                        ↓
                               Groq Orpheus TTS
                                        ↓
                            BlackHole Virtual Mic
                                        ↓
                            Teams / Google Meet
```

1. Your physical mic is captured continuously.
2. WebRTC VAD detects sentence boundaries (≥800 ms of silence).
3. Each utterance is transcribed by Groq Whisper.
4. The transcript is synthesised with an American accent via Groq Orpheus TTS.
5. The audio is played into **BlackHole**, which Teams/Meet sees as your microphone.
6. While TTS is playing, physical mic capture is suppressed to prevent echo loops.

---

## Quick start

```bash
# 1. Run setup (installs BlackHole + Python deps + creates .env)
bash setup.sh

# 2. Add your Groq API key
nano .env      # set GROQ_API_KEY=...

# 3. Activate the virtual environment
source .venv/bin/activate

# 4. Confirm BlackHole appears in device list
python main.py --list-devices

# 5. Test TTS (hear a sample American-accent sentence)
python main.py --test-tts

# 6. In Teams/Meet:  Settings → Microphone → BlackHole 2ch

# 7. Run live
python main.py
```

---

## CLI options

```
python main.py                    # run with .env settings
python main.py --list-devices     # list all audio devices
python main.py --test-tts         # play a TTS sample and exit
python main.py --silence-ms 600   # shorter pause = faster response
python main.py --vad-level 3      # stricter noise suppression (0–3)
```

---

## TTS voice options

### Orpheus (most natural, recommended)
Set in `.env`:
```
TTS_MODEL=orpheus-tts-3b
TTS_VOICE=dan      # American male — also try: leo, tara, leah, mia, zac, zoe
```

### PlayAI (stable fallback)
```
TTS_MODEL=playai-tts
TTS_VOICE=Fritz-PlayAI    # American male
# TTS_VOICE=Arista-PlayAI # American female
```

Check the latest voice list at <https://console.groq.com/docs/text-to-speech>.

---

## Latency profile

| Stage | Typical latency |
|---|---|
| VAD sentence detection | 0 ms (real-time) |
| Groq Whisper STT | 150 – 400 ms |
| Groq Orpheus TTS | 200 – 500 ms |
| Audio playback start | ~50 ms |
| **Total end-to-end** | **~400 – 950 ms** |

Groq's LPU hardware keeps API latency very low. Typical felt delay is under 1 second.

---

## File structure

```
VibeCode/
├── main.py                      ← entry point / CLI
├── requirements.txt
├── .env.example                 ← copy to .env and fill in API key
├── setup.sh                     ← one-shot macOS setup script
└── accent_converter/
    ├── config.py                ← all settings (reads .env)
    ├── utils.py                 ← device helpers, WAV ↔ numpy conversion
    ├── audio_capture.py         ← mic streaming + WebRTC VAD
    ├── stt.py                   ← Groq Whisper wrapper
    ├── tts.py                   ← Groq Orpheus / PlayAI wrapper
    ├── audio_output.py          ← BlackHole playback
    └── pipeline.py              ← 3-thread orchestration loop
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `GROQ_API_KEY is not set` | Add key to `.env` |
| BlackHole not found | Run `brew install blackhole-2ch`, then reboot audio subsystem |
| Teams/Meet doesn't show BlackHole | Go to *System Settings → Sound* first; macOS must recognise it |
| Echo / feedback loop | Use headphones, or increase `SILENCE_THRESHOLD_MS` |
| Cuts off mid-sentence | Decrease `SILENCE_THRESHOLD_MS` (e.g. 1200) |
| Transcription misses words | Switch to `STT_MODEL=whisper-large-v3` for higher accuracy |
| TTS sounds robotic | Switch to `TTS_MODEL=orpheus-tts-3b` |
