#!/usr/bin/env python3
"""MOON-AI female-voice loop (typed input -> espeak-ng + SoX female voice).

Dictation/STT is optional: when vosk is unavailable this loop still works on
typed input and always speaks replies. Use --text for one-shot synthesis (used
by `make voice-test`).

Exit codes: 0 ok, 3 no TTS engine (espeak-ng missing).
"""

from __future__ import annotations

import argparse
import asyncio
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

from app.voice import FEMALE_PRESETS, Voice


def _play(path: str) -> None:
    """Best-effort playback; headless machines simply get the WAV path."""
    aplay = shutil.which("aplay")
    if not aplay:
        return
    try:
        subprocess.run(
            [aplay, "-q", path],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def _say(voice: Voice, text: str, *, play: bool) -> int:
    path = asyncio.run(voice.speak(text))
    if not path:
        print("voice synthesis failed", file=sys.stderr)
        return 1
    print(path)
    if play:
        _play(path)
    return 0


def _die(message: str) -> NoReturn:
    print(message, file=sys.stderr)
    raise SystemExit(3)


def main() -> int:
    parser = argparse.ArgumentParser(description="MOON-AI female-voice loop")
    parser.add_argument("--text", help="one-shot text to speak (then exit)")
    parser.add_argument(
        "--preset",
        default="default",
        choices=sorted(FEMALE_PRESETS),
        help="voice preset (default: default)",
    )
    parser.add_argument(
        "--no-play",
        action="store_true",
        help="synthesise to a WAV without playing it",
    )
    args = parser.parse_args()

    voice = Voice(preset=args.preset)
    if not voice.available():
        _die(
            "TTS unavailable: install espeak-ng (and sox for the timbre chain) "
            "and retry"
        )

    if args.text:
        path = asyncio.run(voice.speak(args.text))
        if not path:
            print("voice synthesis failed", file=sys.stderr)
            return 1
        if not args.no_play:
            _play(path)
        print(path)
        print(f"wrote {Path(path).stat().st_size} bytes")
        return 0

    print("MOON voice loop — type a line to speak, /quit to exit, /list presets")
    while True:
        try:
            line = input("> ").strip()
        except EOFError:
            break
        if not line:
            continue
        if line in ("/quit", "/exit"):
            break
        if line == "/list":
            print(", ".join(sorted(FEMALE_PRESETS)))
            continue
        if line.startswith("/preset "):
            name = line.split(maxsplit=1)[1].strip()
            if name in FEMALE_PRESETS:
                voice.preset = FEMALE_PRESETS[name]
                voice.preset_name = name
                print(f"preset: {name}")
            else:
                print(f"unknown preset: {name} (try /list)")
            continue
        if _say(voice, line, play=not args.no_play) != 0:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())