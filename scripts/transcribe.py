#!/usr/bin/env python3
"""Transcribe an audio file with MOON-AI's offline Vosk model."""
import argparse
import json
import os
import sys
from pathlib import Path

_REPO = Path(os.path.realpath(__file__)).resolve().parent.parent
sys.path.insert(0, str(_REPO))

try:
    from dotenv import load_dotenv

    for _candidate in (_REPO / ".env", Path.cwd() / ".env", Path("/root/MOON-AI/.env")):
        if _candidate.is_file():
            load_dotenv(_candidate)
            break
except Exception:
    pass

from app.voice import Voice  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Transcribe an audio file (offline Vosk).")
    ap.add_argument("audio", help="path to the audio file")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args()
    text = Voice().transcribe_file(args.audio)
    if text is None:
        if args.json:
            print(json.dumps({"error": "transcription unavailable or failed"}))
        else:
            print("transcription failed", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"transcript": text}))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())