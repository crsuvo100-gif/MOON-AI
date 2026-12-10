# Voice — female TTS + optional dictation

MOON-AI speaks with a warm, clearly-FEMALE voice. Pipeline:

1. **Synthesis**: `espeak` (or `espeak-ng`) with the female preset `en+f5`,
   rate 175, pitch/pace/amplitude set for a softer female delivery.
2. **Timbre chain** (SoX): `pitch` ~220–340 Hz, `bass` body, `treble` air,
   `highpass 80`, `compand`, optional `chorus` + `reverb`, final `gain -1`.
3. **Playback**: optional `aplay` (Linux). Without it the loop prints the WAV path.

Presets: `default`, `warm`, `crystal`, `seductive` (see `FEMALE_PRESETS` in
`app/voice.py`).

## Entry points

```sh
make voice            # interactive loop: type a line to speak, /quit, /list, /preset <name>
make voice-test       # one-shot synthesis, verifies a non-empty WAV (no playback)
make voice-install    # installs espeak-ng + sox if missing (sudo apt-get)
```

One-shot from the shell:

```sh
PYTHONPATH=. .venv/bin/python scripts/voice_loop.py --text "MOON voice test." --no-play
```

Expected: prints a `.wav` path and `wrote <N> bytes` (typical 40–120 KB for a
short sentence).

## Dictation (STT, optional + heavy)

`Voice.transcribe_mic()` uses `vosk` + `VOSK_MODEL_DIR`. It is not installed by
default. If vosk is missing, the loop still works on typed input and still
speaks replies — never claim working mic dictation without vosk.

## Verification

```sh
make voice-test     # exit 0 + "wrote N bytes" when espeak/sox are present
```

If espeak-ng or sox is missing, `make voice-test` exits 3 with a clear message;
`make voice-install` installs the two required binaries.

## Notes

- `scripts/voice_loop.py` is the companion loop referenced by the moon-ops skill.
- Voice is API/module-level (`/api/voice`, `app/voice.py`); there is no separate
  daemon — the loop is a thin stdin/stdout wrapper around `Voice.speak()`.