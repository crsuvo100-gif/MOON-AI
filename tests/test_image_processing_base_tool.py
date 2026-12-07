"""Tests for the guarded BaseTool image_processing implementation.

This is the app-facing class used by the agent orchestrator; it is a separate
code path from ``agent/engine.py``. These tests pin the actions it exposes and
the guarantees callers rely on: inputs stay inside the allowed root, outputs
never overwrite an existing file, and alpha is handled when writing JPEG.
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

from app.tools.image_processing import ImageProcessingTool  # noqa: E402


def _tool(tmp_path, enabled: bool = True) -> ImageProcessingTool:
    return ImageProcessingTool(enabled=enabled, allowed_root=str(tmp_path))


def _make(tmp_path, name="in.png", size=(40, 20), mode="RGB", color=(10, 20, 30)):
    path = tmp_path / name
    Image.new(mode, size, color).save(path)
    return path


def _run(coro):
    return asyncio.run(coro)


def test_info_reports_size_and_mode(tmp_path):
    source = _make(tmp_path, size=(40, 20))
    assert _run(_tool(tmp_path).execute(str(source), "info")) == "size=(40, 20) mode=RGB"


def test_disabled_tool_refuses(tmp_path):
    source = _make(tmp_path)
    assert _run(_tool(tmp_path, enabled=False).execute(str(source), "info")) == (
        "[image processing disabled]"
    )


def test_resize_matches_previous_behaviour(tmp_path):
    source = _make(tmp_path, size=(40, 20))
    tool = _tool(tmp_path)
    output = tmp_path / "in.png.resized.png"

    result = _run(tool.execute(str(source), "resize", width=20))
    assert result == str(output)
    with Image.open(output) as image:
        assert image.size == (20, 10)
        assert image.format == "PNG"
    with Image.open(source) as image:
        assert image.size == (40, 20)

    # The second call must not overwrite the first.
    again = _run(tool.execute(str(source), "resize", width=20))
    assert "File exists" in again
    with Image.open(output) as image:
        assert image.size == (20, 10)


def test_resize_rejects_oversized_dimensions(tmp_path):
    source = _make(tmp_path)
    assert "dimensions exceed limits" in _run(_tool(tmp_path).execute(str(source), "resize", width=5000))


def test_grayscale_writes_l_mode_side_file(tmp_path):
    source = _make(tmp_path, size=(37, 23))
    tool = _tool(tmp_path)
    output = tmp_path / "in.png.grayscale.png"

    result = _run(tool.execute(str(source), "grayscale"))
    assert result == str(output)
    with Image.open(output) as image:
        assert image.mode == "L"
        assert image.size == (37, 23)
    with Image.open(source) as image:
        assert image.mode == "RGB"


def test_convert_jpg_flattens_alpha(tmp_path):
    source = _make(tmp_path, name="alpha.png", size=(11, 7), mode="RGBA", color=(0, 0, 255, 128))
    output = tmp_path / "alpha.png.convert.jpg"

    result = _run(_tool(tmp_path).execute(str(source), "convert", format="jpg"))
    assert result == str(output)
    with Image.open(output) as image:
        assert image.format == "JPEG"
        assert image.mode == "RGB"
    with Image.open(source) as image:
        assert image.mode == "RGBA"


@pytest.mark.parametrize("fmt,ext,pillow_format", [("jpg", "jpg", "JPEG"), ("JPEG", "jpg", "JPEG")])
def test_convert_jpeg_aliases(tmp_path, fmt, ext, pillow_format):
    source = _make(tmp_path, name="a.png")
    result = _run(_tool(tmp_path).execute(str(source), "convert", format=fmt))
    assert result == str(tmp_path / f"a.png.convert.{ext}")
    with Image.open(result) as image:
        assert image.format == pillow_format


@pytest.mark.parametrize("fmt,ext,pillow_format", [("tif", "tif", "TIFF"), ("TIFF", "tif", "TIFF")])
def test_convert_tiff_aliases(tmp_path, fmt, ext, pillow_format):
    source = _make(tmp_path, name="b.png")
    result = _run(_tool(tmp_path).execute(str(source), "convert", format=fmt))
    assert result == str(tmp_path / f"b.png.convert.{ext}")
    with Image.open(result) as image:
        assert image.format == pillow_format


def test_convert_png_keeps_alpha(tmp_path):
    source = _make(tmp_path, name="c.png", mode="RGBA", color=(1, 2, 3, 64))
    result = _run(_tool(tmp_path).execute(str(source), "convert", format="png"))
    with Image.open(result) as image:
        assert image.format == "PNG"
        assert image.mode == "RGBA"


def test_convert_rejects_unknown_format(tmp_path):
    source = _make(tmp_path)
    result = _run(_tool(tmp_path).execute(str(source), "convert", format="EXR"))
    assert "unsupported output format: EXR" in result
    assert list(tmp_path.glob("*.convert.*")) == []


def test_rotate_expands_canvas(tmp_path):
    source = _make(tmp_path, size=(40, 20))
    result = _run(_tool(tmp_path).execute(str(source), "rotate", rotate=90))
    with Image.open(result) as image:
        assert image.size == (20, 40)


def test_flip_horizontal_and_vertical(tmp_path):
    source = tmp_path / "d.png"
    image = Image.new("RGB", (2, 2), (255, 255, 255))
    pixels = image.load()
    assert pixels is not None  # Pillow's stubs are Optional; it is never None here
    pixels[0, 0], pixels[1, 0] = (255, 0, 0), (0, 0, 255)
    pixels[0, 1], pixels[1, 1] = (0, 255, 0), (255, 255, 0)
    image.save(source)

    horizontal = tmp_path / "d.png.flip-horizontal.png"
    vertical = tmp_path / "d.png.flip-vertical.png"
    _run(_tool(tmp_path).execute(str(source), "flip", flip="horizontal"))
    _run(_tool(tmp_path).execute(str(source), "flip", flip="vertical"))

    with Image.open(horizontal) as image:
        assert image.size == (2, 2)
        assert image.getpixel((0, 0)) == (0, 0, 255)  # was the right column
    with Image.open(vertical) as image:
        assert image.getpixel((0, 0)) == (0, 255, 0)  # was the bottom row

    with Image.open(source) as image:
        assert image.getpixel((0, 0)) == (255, 0, 0)


def test_flip_requires_a_direction(tmp_path):
    source = _make(tmp_path)
    assert "flip requires" in _run(_tool(tmp_path).execute(str(source), "flip"))


def test_unknown_action_is_reported_not_raised(tmp_path):
    source = _make(tmp_path)
    assert _run(_tool(tmp_path).execute(str(source), "stretch")) == "[unknown action]"


def test_outputs_never_overwrite_existing_files(tmp_path):
    source = _make(tmp_path, name="e.png")
    tool = _tool(tmp_path)
    sentinel = tmp_path / "e.png.grayscale.png"
    sentinel.write_bytes(b"keep me")

    result = _run(tool.execute(str(source), "grayscale"))
    assert "File exists" in result
    assert sentinel.read_bytes() == b"keep me"


def test_path_escape_is_rejected(tmp_path):
    outside = tmp_path.parent / "outside.png"
    Image.new("RGB", (4, 4), "red").save(outside)
    assert "path escapes" in _run(_tool(tmp_path).execute(str(outside), "info"))
    outside.unlink()


def test_missing_file_reports_error_instead_of_raising(tmp_path):
    result = _run(_tool(tmp_path).execute(str(tmp_path / "nope.png"), "info"))
    assert result.startswith("[image error:")


def test_image_tool_setting_does_not_depend_on_pdf():
    """Regression: the tool was wired to enable_pdf, hiding it when PDF was off."""
    from app.config.settings import Settings

    assert Settings(enable_pdf=False).enable_image_processing is True
    assert Settings().enable_pdf is True