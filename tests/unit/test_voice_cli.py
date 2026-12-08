"""Voice CLI wiring (gap F-03/R-05): `moon voice status|say` must be a real,
testable path instead of documented-but-unwired modules. Audio hardware is
never touched: the Voice/VoiceEngine classes are replaced with fakes.
"""

import sys

import pytest

import main as moon_main


class _FakeVoice:
    tts_ok = True
    stt_ok = False
    speak_result: str | None = "/tmp/fake_voice.wav"
    spoken: list[str] = []

    def available(self) -> bool:
        return type(self).tts_ok

    def stt_available(self) -> bool:
        return type(self).stt_ok

    async def speak(self, text: str):
        # Mirror the real app.voice.Voice API: async, returns a WAV path.
        type(self).spoken.append(text)
        return type(self).speak_result


class _FakeEngine:
    def backend_status(self):
        return {"kokoro": True, "current": "kokoro", "espeak": False}


@pytest.fixture(autouse=True)
def _reset_fake_voice(monkeypatch):
    _FakeVoice.tts_ok = True
    _FakeVoice.stt_ok = False
    _FakeVoice.speak_result = "/tmp/fake_voice.wav"
    _FakeVoice.spoken = []
    monkeypatch.setattr("app.voice.Voice", _FakeVoice)
    monkeypatch.setattr("app.voice_engine.VoiceEngine", _FakeEngine)


def test_voice_status_reports_availability(capsys):
    assert moon_main._cmd_voice("status") == 0
    out = capsys.readouterr().out
    assert "Voice TTS (fallback) available: True" in out
    assert "Voice STT (microphone) available: False" in out
    assert "VoiceEngine kokoro: True" in out
    assert "VoiceEngine current: kokoro" in out


def test_voice_say_speaks_when_backend_available():
    assert moon_main._cmd_voice("say", "hello moon") == 0
    assert _FakeVoice.spoken == ["hello moon"]


def test_voice_say_without_backend_fails_cleanly(capsys):
    _FakeVoice.tts_ok = False
    assert moon_main._cmd_voice("say", "hello moon") == 1
    assert "unavailable" in capsys.readouterr().err
    assert _FakeVoice.spoken == []


def test_voice_say_reports_backend_failure(capsys):
    _FakeVoice.speak_result = None
    assert moon_main._cmd_voice("say", "hello moon") == 1
    assert "produced no audio" in capsys.readouterr().err


def test_voice_say_requires_text():
    assert moon_main._cmd_voice("say", None) == 1
    assert moon_main._cmd_voice("say", "") == 1


def test_cli_parser_routes_voice_command(monkeypatch):
    seen = {}

    def fake_cmd_voice(action="status", text=None):
        seen["action"] = action
        seen["text"] = text
        return 0

    monkeypatch.setattr(moon_main, "_ensure_default_peer", lambda: None)
    monkeypatch.setattr(moon_main, "_cmd_voice", fake_cmd_voice)
    monkeypatch.setattr(sys, "argv", ["moon", "voice", "say", "hello", "moon"])
    with pytest.raises(SystemExit) as excinfo:
        moon_main.main()
    assert excinfo.value.code == 0
    assert seen == {"action": "say", "text": "hello moon"}
