import os
import sys
import types

import pytest

np = pytest.importorskip("numpy")
wavfile = pytest.importorskip("scipy.io.wavfile")

from app import voice_engine  # noqa: E402


class FakeKokoro:
    def __init__(self, model_path=None, voices_path=None):
        pass

    def create(self, text, voice="af_heart", speed=1.0):
        t = np.arange(24000, dtype=np.float32) / 24000
        audio = (0.05 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
        return audio, 24000


def test_kokoro_output_is_16k_mono_int16_normalized(monkeypatch, tmp_path):
    monkeypatch.setattr(voice_engine, "_KOKORO_MODEL", tmp_path / "model.onnx")
    monkeypatch.setattr(voice_engine, "_KOKORO_VOICES", tmp_path / "voices.bin")
    (tmp_path / "model.onnx").write_bytes(b"")
    (tmp_path / "voices.bin").write_bytes(b"")
    monkeypatch.setitem(
        sys.modules,
        "kokoro_onnx",
        types.SimpleNamespace(Kokoro=FakeKokoro),
    )

    engine = voice_engine.VoiceEngine()
    out = engine._kokoro_speak("test", "af_heart")
    assert out is not None
    try:
        sr, data = wavfile.read(out)
        assert sr == 16000
        assert data.ndim == 1
        assert data.dtype == np.int16
        peak = float(np.max(np.abs(data.astype(np.float32)))) / 32767
        assert peak > 0.8, f"Kokoro output not normalized: peak={peak:.3f}"
    finally:
        os.unlink(out)