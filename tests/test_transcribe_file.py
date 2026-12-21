"""Tests for offline file transcription: Voice.transcribe_file and its CLI."""

import importlib.util
import json
import sys
import types
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import errors
from app.api.interface import get_interface_router
from app.voice import Voice

REPO = Path(__file__).resolve().parents[1]
CLI = REPO / "scripts" / "transcribe.py"


def _write_wav(path: Path, frames: int = 800) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * frames)


class _FakeRecognizer:
    def __init__(self, model, rate, text):
        self.model = model
        self.rate = rate
        self.text = text
        self.audio = []

    def AcceptWaveform(self, data):
        self.audio.append(data)
        return True

    def FinalResult(self):
        return json.dumps({"text": self.text})


@pytest.fixture
def fake_vosk(monkeypatch):
    state = {"text": "hello world"}
    module = types.ModuleType("vosk")
    setattr(module, "Model", lambda path: f"model:{path}")
    setattr(
        module,
        "KaldiRecognizer",
        lambda model, rate: _FakeRecognizer(model, rate, state["text"]),
    )
    monkeypatch.setitem(sys.modules, "vosk", module)
    return module, state


def _install_sox(monkeypatch, *, returncode=0, stderr=""):
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if returncode == 0:
            _write_wav(Path(command[-1]))
        return SimpleNamespace(returncode=returncode, stderr=stderr)

    monkeypatch.setattr("app.voice.subprocess.run", run)
    return calls


def _voice(tmp_path, monkeypatch):
    voice = Voice()
    voice._vosk_model = str(tmp_path / "model")
    monkeypatch.setattr(voice, "stt_available", lambda: True)
    return voice


def _input(tmp_path):
    src = tmp_path / "input.mp3"
    src.write_bytes(b"not-really-audio")
    return src


def test_transcribe_file_converts_with_sox_and_returns_text(
    monkeypatch, tmp_path, fake_vosk
):
    voice = _voice(tmp_path, monkeypatch)
    src = _input(tmp_path)
    calls = _install_sox(monkeypatch)

    assert voice.transcribe_file(src) == "hello world"
    assert len(calls) == 1
    assert calls[0][0] == "sox"
    assert calls[0][1] == str(src)
    assert calls[0][2:10] == [
        "-r",
        "16000",
        "-c",
        "1",
        "-b",
        "16",
        "-e",
        "signed",
    ]
    assert not Path(calls[0][-1]).exists()


def test_transcribe_file_honours_sample_rate(monkeypatch, tmp_path, fake_vosk):
    voice = _voice(tmp_path, monkeypatch)
    src = _input(tmp_path)
    calls = _install_sox(monkeypatch)

    assert voice.transcribe_file(src, sample_rate=8000) == "hello world"
    assert calls[0][3] == "8000"


def test_transcribe_file_cleans_up_when_sox_fails(
    monkeypatch, tmp_path, fake_vosk
):
    voice = _voice(tmp_path, monkeypatch)
    src = _input(tmp_path)
    calls = _install_sox(monkeypatch, returncode=1, stderr="sox boom")

    assert voice.transcribe_file(src) is None
    assert not Path(calls[0][-1]).exists()


def test_transcribe_file_missing_input_does_not_run_sox(
    monkeypatch, tmp_path, fake_vosk
):
    voice = _voice(tmp_path, monkeypatch)

    def fail(*args, **kwargs):
        pytest.fail("sox should not run for a missing input")

    monkeypatch.setattr("app.voice.subprocess.run", fail)
    assert voice.transcribe_file(tmp_path / "missing.wav") is None


def test_transcribe_file_unavailable_without_model(monkeypatch, tmp_path):
    voice = Voice()
    voice._vosk_model = ""
    monkeypatch.setattr(voice, "stt_available", lambda: False)
    assert voice.transcribe_file(_input(tmp_path)) is None


def test_transcribe_file_missing_vosk_module(monkeypatch, tmp_path):
    voice = _voice(tmp_path, monkeypatch)
    monkeypatch.setitem(sys.modules, "vosk", None)
    assert voice.transcribe_file(_input(tmp_path)) is None


def test_transcribe_file_empty_transcript_returns_none(
    monkeypatch, tmp_path, fake_vosk
):
    voice = _voice(tmp_path, monkeypatch)
    fake_vosk[1]["text"] = ""
    assert voice.transcribe_file(_input(tmp_path)) is None


def _load_cli():
    spec = importlib.util.spec_from_file_location("moon_transcribe_cli", CLI)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeCliVoice:
    def __init__(self):
        self.result = "hello world"
        self.seen = []

    def transcribe_file(self, path):
        self.seen.append(Path(path))
        return self.result


@pytest.fixture
def cli(monkeypatch):
    module = _load_cli()
    fake = _FakeCliVoice()
    monkeypatch.setattr(module, "Voice", lambda: fake)
    return module, fake


def test_cli_prints_transcript_json(cli, monkeypatch, capsys, tmp_path):
    module, fake = cli
    audio = tmp_path / "take.wav"
    audio.write_bytes(b"RIFF")
    monkeypatch.setattr(sys, "argv", ["transcribe.py", str(audio), "--json"])

    assert module.main() == 0
    assert json.loads(capsys.readouterr().out) == {"transcript": "hello world"}
    assert fake.seen == [audio]


def test_cli_prints_plain_text(cli, monkeypatch, capsys, tmp_path):
    module, _ = cli
    audio = tmp_path / "take.wav"
    audio.write_bytes(b"RIFF")
    monkeypatch.setattr(sys, "argv", ["transcribe.py", str(audio)])

    assert module.main() == 0
    assert capsys.readouterr().out.strip() == "hello world"


def test_cli_json_reports_failure(cli, monkeypatch, capsys, tmp_path):
    module, fake = cli
    fake.result = None
    audio = tmp_path / "take.wav"
    audio.write_bytes(b"RIFF")
    monkeypatch.setattr(sys, "argv", ["transcribe.py", str(audio), "--json"])

    assert module.main() == 1
    assert json.loads(capsys.readouterr().out) == {
        "error": "transcription unavailable or failed"
    }


def test_cli_reports_failure_on_stderr(cli, monkeypatch, capsys, tmp_path):
    module, fake = cli
    fake.result = None
    audio = tmp_path / "take.wav"
    audio.write_bytes(b"RIFF")
    monkeypatch.setattr(sys, "argv", ["transcribe.py", str(audio)])

    assert module.main() == 1
    captured = capsys.readouterr()
    assert "transcription failed" in captured.err
    assert captured.out == ""


def _client(monkeypatch, *, allowed: bool) -> TestClient:
    monkeypatch.setattr("app.api.interface._auth_ok", lambda headers: allowed)
    monkeypatch.setattr("app.terminal_interface.TERMINAL_TOKEN", "")
    app = FastAPI()
    errors.install_error_handlers(app)
    app.include_router(get_interface_router(), prefix="/api/interface")
    return TestClient(app)


def test_transcribe_endpoint_requires_auth(monkeypatch):
    client = _client(monkeypatch, allowed=False)
    r = client.post(
        "/api/interface/transcribe",
        files={"file": ("a.wav", b"RIFF", "audio/wav")},
    )
    assert r.status_code == 401
    assert r.json() == {"error": "Unauthorized", "status": 401}


def test_transcribe_endpoint_returns_transcript_and_cleans_up(
    monkeypatch, tmp_path
):
    client = _client(monkeypatch, allowed=True)
    seen = {}

    class FakeVoice:
        def transcribe_file(self, path):
            seen["path"] = Path(path)
            assert Path(path).is_file()
            return "hello world"

    monkeypatch.setattr("app.voice.Voice", FakeVoice)
    r = client.post(
        "/api/interface/transcribe",
        files={"file": ("take.wav", b"RIFFaudio", "audio/wav")},
    )
    assert r.status_code == 200
    assert r.json() == {"transcript": "hello world", "filename": "take.wav"}
    assert not seen["path"].exists()


def test_transcribe_endpoint_does_not_leak_internals(monkeypatch, tmp_path):
    client = _client(monkeypatch, allowed=True)
    seen = {}

    class BoomVoice:
        def transcribe_file(self, path):
            seen["path"] = Path(path)
            raise RuntimeError("secret internal path /srv/models/x")

    monkeypatch.setattr("app.voice.Voice", BoomVoice)
    r = client.post(
        "/api/interface/transcribe",
        files={"file": ("take.wav", b"RIFFaudio", "audio/wav")},
    )
    assert r.status_code == 500
    assert r.json() == {"error": "Transcription failed", "status": 500}
    assert "secret" not in r.text
    assert "/srv/" not in r.text
    assert not seen["path"].exists()
