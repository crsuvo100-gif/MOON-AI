"""Regression tests for the image_processing engine tool.

The conversion helpers in agent/engine.py were previously reachable only with
an explicit action string: "grayscale" was ignored when it arrived on the
"info" action, and "convert" with format="JPG" crashed inside Pillow because
"JPG" is not a valid save format. These tests pin the behaviour that callers
rely on.
"""

import asyncio

import pytest

# Pillow is an optional dependency (requirements-optional.txt). Skip the whole
# module when it is missing *or broken* instead of erroring at collection: a
# half-installed Pillow (e.g. a distro build without its C extension) raises
# ImportError, which pytest.importorskip does not always convert into a skip.
# The import must stay below the guard, hence noqa: E402.
try:
    import PIL.Image  # noqa: F401
except ImportError:
    pytest.skip("image_processing tests need Pillow", allow_module_level=True)

from PIL import Image  # noqa: E402  (must follow the skip above)

from agent.engine import _tool_image_processing, default_engine


def _make_rgb(tmp_path, size=(37, 23)):
    path = tmp_path / "src.png"
    Image.new("RGB", size, (255, 0, 0)).save(path)
    return path


def _make_rgba(tmp_path, size=(11, 7)):
    path = tmp_path / "src_alpha.png"
    Image.new("RGBA", size, (0, 0, 255, 128)).save(path)
    return path


async def _run(**args):
    return await _tool_image_processing(args)


def test_info_reports_original_without_converting(tmp_path):
    src = _make_rgb(tmp_path)
    result = asyncio.run(_run(image_path=str(src), action="info"))
    assert result["action"] == "info"
    assert result["image"] == str(src)
    assert (result["mode"], result["size"]) == ("RGB", (37, 23))
    assert Image.open(str(src)).mode == "RGB"


def test_info_with_grayscale_converts_and_leaves_input_untouched(tmp_path):
    src = _make_rgb(tmp_path)
    result = asyncio.run(_run(image_path=str(src), action="info", grayscale=True))
    assert result["action"] == "grayscale"
    assert result["original"]["mode"] == "RGB"
    converted = Image.open(result["output"])
    assert converted.mode == "L"
    assert converted.size == (37, 23)
    # the source is never overwritten in place
    assert Image.open(str(src)).mode == "RGB"


def test_grayscale_action_writes_requested_output_path(tmp_path):
    src = _make_rgb(tmp_path)
    out = tmp_path / "gray.png"
    result = asyncio.run(_run(image_path=str(src), action="grayscale", output_path=str(out)))
    assert result["output"] == str(out)
    assert Image.open(out).mode == "L"


def test_grayscale_wins_over_resize(tmp_path):
    src = _make_rgb(tmp_path, size=(40, 20))
    out = tmp_path / "small.png"
    result = asyncio.run(_run(image_path=str(src), action="resize", width=20, grayscale=True, output_path=str(out)))
    assert "output" in result, result
    assert Image.open(out).size == (20, 10)
    assert Image.open(out).mode == "L"


def test_flip_requires_a_direction(tmp_path):
    src = _make_rgb(tmp_path)
    result = asyncio.run(_run(image_path=str(src), action="flip"))
    assert "error" in result
    assert "horizontal" in result["error"]
    vertical = asyncio.run(_run(image_path=str(src), action="flip", flip="vertical"))
    assert "output" in vertical


def test_resize_preserves_aspect_ratio(tmp_path):
    src = _make_rgb(tmp_path, size=(37, 23))
    out = tmp_path / "resized.png"
    asyncio.run(_run(image_path=str(src), action="resize", width=10, output_path=str(out)))
    assert Image.open(out).size == (10, 6)


@pytest.mark.parametrize("fmt,pillow_format,mode", [("JPG", "JPEG", "RGB"), ("jpeg", "JPEG", "RGB"), ("png", "PNG", "RGBA")])
def test_convert_accepts_common_format_spellings(tmp_path, fmt, pillow_format, mode):
    src = _make_rgba(tmp_path)
    out = tmp_path / f"out.{fmt.lower()}"
    result = asyncio.run(_run(image_path=str(src), action="convert", format=fmt, output_path=str(out)))
    assert "error" not in result, result
    written = Image.open(out)
    assert written.format == pillow_format
    assert written.mode == mode


def test_convert_rejects_unknown_format(tmp_path):
    src = _make_rgba(tmp_path)
    result = asyncio.run(_run(image_path=str(src), action="convert", format="EXR", output_path=str(tmp_path / "x.exr")))
    assert "error" in result
    assert "unsupported output format" in result["error"]


def test_rotate_expands_canvas(tmp_path):
    src = _make_rgb(tmp_path)
    out = tmp_path / "rot.png"
    asyncio.run(_run(image_path=str(src), action="rotate", rotate=90, output_path=str(out)))
    assert Image.open(out).size == (23, 37)


def test_unknown_action_is_reported_clearly(tmp_path):
    src = _make_rgb(tmp_path)
    result = asyncio.run(_tool_image_processing({"image_path": str(src), "action": "stretch"}))
    assert "error" in result
    assert "unknown action" in result["error"]
    assert "supported" in result["error"]


def test_engine_registry_dispatches_image_processing(tmp_path):
    src = _make_rgb(tmp_path)
    out = tmp_path / "from_registry.png"
    result = asyncio.run(
        default_engine.run_tool("image_processing", {"image_path": str(src), "action": "info", "grayscale": True, "output_path": str(out)})
    )
    assert result["action"] == "grayscale"
    assert Image.open(out).mode == "L"


def test_missing_file_is_reported_not_raised(tmp_path):
    result = asyncio.run(_run(image_path=str(tmp_path / "nope.png"), action="info"))
    assert "error" in result


