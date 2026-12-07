"""Regression guards for tools that raised NameError or had no entry point.

``yaml_ops`` used the ``yaml`` module without importing it, ``malware_scan``
with action="hash" used ``hashlib`` without importing it, ``packet_capture``'s
read branch referenced ``file_path`` before assignment, and ``hash_ops`` did
not exist at all (hashing was only reachable through ``malware_scan``, which
was itself broken on that path). ``qr_generator`` crashed with a raw
``ModuleNotFoundError`` before ``qrcode`` was installed, instead of telling
the caller what to install. All are exercised through the real registry, so a
failure shows up as a test failure rather than a traceback handed back to the
model mid-conversation.
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
from pathlib import Path

import pytest

import agent.engine as engine_module


async def _run(name: str, args: dict) -> dict:
    return await engine_module.default_engine.run_tool(name, args)


async def test_yaml_ops_dump_load_roundtrip() -> None:
    payload = {"b": [1, 2, 3], "a": {"nested": True}, "s": "héllo"}
    dumped = await _run("yaml_ops", {"action": "dump", "data": payload})
    assert "error" not in dumped, dumped
    loaded = await _run("yaml_ops", {"action": "load", "yaml_str": dumped["yaml"]})
    assert "error" not in loaded, loaded
    assert loaded["data"] == payload


async def test_yaml_ops_parse_file(tmp_path: Path) -> None:
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text("server:\n  host: localhost\n  port: 8080\n", encoding="utf-8")
    res = await _run("yaml_ops", {"action": "parse", "file_path": str(cfg)})
    assert "error" not in res, res
    assert res["data"] == {"server": {"host": "localhost", "port": 8080}}


async def test_yaml_ops_rejects_malformed_yaml() -> None:
    res = await _run("yaml_ops", {"action": "load", "yaml_str": "a: [1,\n"})
    assert "error" in res and "yaml load error" in res["error"], res


async def test_malware_scan_hash_matches_hashlib() -> None:
    payload = b"moon-agent hash check\n" * 100
    with tempfile.NamedTemporaryFile(delete=False) as fh:
        fh.write(payload)
        path = fh.name
    try:
        res = await _run("malware_scan", {"action": "hash", "file_path": path})
        assert "error" not in res, res
        assert res["sha256"] == hashlib.sha256(payload).hexdigest()
        assert res["md5"] == hashlib.md5(payload).hexdigest()
        assert res["sha1"] == hashlib.sha1(payload).hexdigest()
        assert res["size"] == len(payload)
    finally:
        Path(path).unlink()


async def test_packet_capture_read_requires_file_path() -> None:
    res = await _run("packet_capture", {"action": "read"})
    assert res == {"error": "file_path required for read"}, res


async def test_packet_capture_read_missing_file_returns_error(tmp_path: Path) -> None:
    res = await _run("packet_capture", {"action": "read", "file_path": str(tmp_path / "nope.pcap")})
    assert isinstance(res, dict) and "error" in res, res


async def test_hash_ops_file_matches_hashlib() -> None:
    payload = b"moon-agent hash_ops check\n" * 500
    with tempfile.NamedTemporaryFile(delete=False) as fh:
        fh.write(payload)
        path = fh.name
    try:
        res = await _run("hash_ops", {"file_path": path})
        assert "error" not in res, res
        assert res["file_path"] == path
        assert res["size"] == len(payload)
        assert res["hashes"]["sha256"] == hashlib.sha256(payload).hexdigest()
        assert res["hashes"]["sha1"] == hashlib.sha1(payload).hexdigest()
        assert res["hashes"]["md5"] == hashlib.md5(payload).hexdigest()
    finally:
        Path(path).unlink()


async def test_hash_ops_inline_data_is_utf8_encoded() -> None:
    text = "héllo wörld — hash_ops"
    res = await _run("hash_ops", {"data": text})
    assert "error" not in res, res
    assert res["size"] == len(text.encode("utf-8"))
    assert res["hashes"]["sha256"] == hashlib.sha256(text.encode("utf-8")).hexdigest()


async def test_hash_ops_accepts_comma_separated_algorithms() -> None:
    res = await _run("hash_ops", {"data": "abc", "algorithms": "SHA-512, md5"})
    assert "error" not in res, res
    assert set(res["hashes"]) == {"sha512", "md5"}, res
    assert res["hashes"]["sha512"] == hashlib.sha512(b"abc").hexdigest()
    assert res["hashes"]["md5"] == hashlib.md5(b"abc").hexdigest()


async def test_hash_ops_rejects_missing_input_and_bad_args() -> None:
    assert "provide file_path or data" in (await _run("hash_ops", {}))["error"]
    res = await _run("hash_ops", {"file_path": "/definitely/not/here.bin"})
    assert "file not found" in res["error"], res
    res = await _run("hash_ops", {"data": "x", "algorithms": "not-a-hash"})
    assert "unsupported algorithm" in res["error"], res


async def test_hash_ops_reports_the_offending_algorithm_not_the_first_one() -> None:
    # A valid algorithm followed by an invalid one must name the invalid one,
    # otherwise the caller has no way to know which name to fix.
    res = await _run("hash_ops", {"data": "x", "algorithms": ["md5", "definitely-not-a-hash"]})
    err = res.get("error", "")
    assert "unsupported algorithm" in err, res
    assert "definitely-not-a-hash" in err, res
    assert "md5" not in err, res
    res = await _run("hash_ops", {"data": "x", "algorithms": []})
    assert "at least one algorithm" in res["error"], res
    res = await _run("hash_ops", {"data": 42})
    assert "data must be a string or bytes" in res["error"], res


async def test_hash_ops_file_path_wins_over_data() -> None:
    with tempfile.NamedTemporaryFile(delete=False) as fh:
        fh.write(b"file wins")
        path = fh.name
    try:
        res = await _run("hash_ops", {"file_path": path, "data": "other"})
        assert "error" not in res, res
        assert res["size"] == len(b"file wins")
        assert res["hashes"]["sha256"] == hashlib.sha256(b"file wins").hexdigest()
    finally:
        Path(path).unlink()


async def test_qr_generator_writes_png(tmp_path: Path) -> None:
    pytest.importorskip("qrcode", reason="qrcode is a declared dependency; install the package first")
    # qr_generator renders through Pillow (an optional dependency); skip rather
    # than fail when it is missing or broken, mirroring the image test modules.
    try:
        import PIL.Image  # noqa: F401
    except ImportError:
        pytest.skip("qr_generator needs Pillow")
    payload = "https://example.com/moon-qr"
    out = tmp_path / "qr.png"
    res = await _run("qr_generator", {"data": payload, "output": str(out), "size": 240, "error_correction": "H"})
    assert "error" not in res, res
    assert res["output"] == str(out)
    assert res["data_length"] == len(payload)
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert out.stat().st_size > 100


async def test_qr_generator_missing_data_reports_validation_error(tmp_path: Path) -> None:
    res = await _run("qr_generator", {"output": str(tmp_path / "unused.png")})
    assert res.get("error") == "data is required", res


async def test_qr_generator_without_qrcode_reports_actionable_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(sys.modules, "qrcode", None)
    res = await _run("qr_generator", {"data": "x", "output": str(tmp_path / "x.png")})
    assert "error" in res, res
    assert "qrcode" in res["error"] and "pip install qrcode" in res["error"], res

async def test_file_read_requires_path(tmp_path: Path) -> None:
    res = await _run("file_read", {})
    assert res.get("error") == "path is required", res


async def test_file_read_reports_full_byte_count_and_truncation(tmp_path: Path) -> None:
    payload = "x" * 12000 + "é"
    target = tmp_path / "big.txt"
    target.write_text(payload, encoding="utf-8")
    res = await _run("file_read", {"path": str(target)})
    assert "error" not in res, res
    assert res["bytes"] == len(payload.encode("utf-8"))
    assert res["truncated"] is True
    assert len(res["content"]) == 10000


async def test_file_read_short_file_is_not_truncated(tmp_path: Path) -> None:
    target = tmp_path / "small.txt"
    target.write_text("hello", encoding="utf-8")
    res = await _run("file_read", {"path": str(target)})
    assert "error" not in res, res
    assert res["content"] == "hello"
    assert res["truncated"] is False


def test_tool_defs_are_wrapped_function_callings_and_include_hash_ops() -> None:
    defs = engine_module.default_engine._build_tool_defs([])
    by_name = {d["function"]["name"]: d["function"] for d in defs}
    assert "hash_ops" in by_name
    spec = by_name["hash_ops"]
    assert spec["parameters"]["properties"]["file_path"]["type"] == "string"
    assert "algorithms" in spec["parameters"]["properties"]
    for definition in defs:
        assert definition["type"] == "function"
        assert definition["function"]["name"]
        assert definition["function"]["parameters"]["type"] == "object"
