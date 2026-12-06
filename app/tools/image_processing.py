"""Image processing tool (optional; requires Pillow).

Single implementation of the image operations the agent can run. The LLM
tool-calling orchestrator and the engine adapter in ``agent/engine.py`` both
go through :class:`ImageProcessingTool`, so the two entry points cannot drift
apart.
"""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path
from typing import Any

from app.tools.base import BaseTool
from app.tools.local_media import MAX_IMAGE_PIXELS, MAX_MEDIA_FILE_BYTES, resolve_media_input

logger = logging.getLogger(__name__)

# Pillow save-format names keyed by the aliases callers pass in. Values must be
# valid Pillow save formats; they also drive the written file extension.
_PIL_SAVE_FORMATS = {
    "JPG": "JPEG",
    "JPEG": "JPEG",
    "PNG": "PNG",
    "WEBP": "WEBP",
    "GIF": "GIF",
    "TIF": "TIFF",
    "TIFF": "TIFF",
}
_FORMAT_EXTENSIONS = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp",
    "GIF": "gif",
    "TIFF": "tif",
}
UNKNOWN_ACTION = "[unknown action]"
SUPPORTED_ACTIONS = ("info", "resize", "convert", "grayscale", "rotate", "flip")


def describe_image(path: str, root: str | Path = ".") -> dict[str, Any]:
    """Metadata for an image, resolved against ``root``.

    Raises the same ValueError as :func:`resolve_media_input` for a missing
    file or a path that escapes the root.
    """
    from PIL import Image

    with Image.open(resolve_media_input(path, root)) as image:
        return {
            "format": image.format,
            "mode": image.mode,
            "size": image.size,
            "width": image.width,
            "height": image.height,
        }


def _format_from_suffix(path: str) -> str | None:
    suffix = Path(str(path)).suffix.lower().lstrip(".")
    return _PIL_SAVE_FORMATS.get(suffix.upper())


def _flatten_for_jpeg(image: Any) -> Any:
    """JPEG has no alpha channel; flatten instead of failing the save."""
    if image.mode not in ("RGB", "L"):
        return image.convert("RGB")
    return image


def _save_atomic(image: Any, output: Path, fmt: str, overwrite: bool = False) -> str:
    """Write ``image`` to ``output`` through a temp file plus a hard link.

    The link is atomic and fails when ``output`` already exists, so an
    auto-named result can never clobber a file that is already there.
    """
    if not overwrite and output.exists():
        return "[image error: File exists]"
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=output.parent,
            prefix=f".{output.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            image.save(handle, format=fmt)
            handle.flush()
            os.fsync(handle.fileno())
        if temporary.stat().st_size > MAX_MEDIA_FILE_BYTES:
            return f"[image error: output exceeds {MAX_MEDIA_FILE_BYTES} bytes]"
        if overwrite:
            os.replace(temporary, output)
        else:
            os.link(temporary, output)
        return str(output)
    except FileExistsError:
        return "[image error: File exists]"
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


class ImageProcessingTool(BaseTool):
    name = "image_processing"
    description = (
        "Image operations (info, resize, convert, grayscale, rotate, flip) via "
        "Pillow. Results are written next to the source and never overwrite it."
    )

    def __init__(self, enabled: bool = False, allowed_root: str | Path = ".") -> None:
        self._enabled = enabled
        self._root = Path(allowed_root).resolve()

    async def execute(
        self,
        path: str = "",
        action: str = "info",
        output_path: str | None = None,
        overwrite: bool | None = None,
        **kwargs: Any,
    ) -> str:
        if not self._enabled:
            return "[image processing disabled]"
        try:
            source = resolve_media_input(path, self._root)
            from PIL import Image

            with Image.open(source) as image:
                width, height = image.size
                if width < 1 or height < 1:
                    return "[image error: image dimensions are invalid]"
                if width * height > MAX_IMAGE_PIXELS:
                    return f"[image error: image exceeds {MAX_IMAGE_PIXELS} pixels]"

                if action == "info":
                    if not kwargs.get("grayscale"):
                        info = describe_image(str(source), self._root)
                        return f"size={info['size']} mode={info['mode']}"
                    action = "grayscale"

                fmt = self._resolve_format(kwargs, output_path)
                if isinstance(fmt, str):
                    return fmt

                tag, result = self._transform(image, action, kwargs, width, height)
                if fmt[0] == "JPEG":
                    result = _flatten_for_jpeg(result)

                target, explicit = self._target(source, output_path, fmt, tag)
                overwrite_flag = bool(overwrite) if overwrite is not None else explicit
                return _save_atomic(result, target, fmt[0], overwrite=overwrite_flag)
        except ValueError as exc:
            if str(exc) == UNKNOWN_ACTION:
                return UNKNOWN_ACTION
            return f"[image error: {exc}]"
        except Exception as exc:  # noqa: BLE001
            return f"[image error: {exc}]"

    # -- transforms ---------------------------------------------------

    def _resolve_format(
        self, kwargs: dict[str, Any], output_path: str | None
    ) -> tuple[str] | str:
        """Save format, optionally inferred from the destination extension."""
        raw = kwargs.get("format") or kwargs.get("output_format")
        if not raw and output_path:
            raw = _format_from_suffix(str(output_path))
        if not raw:
            raw = "PNG"
        fmt = _PIL_SAVE_FORMATS.get(str(raw).upper())
        if fmt is None:
            return f"[image error: unsupported output format: {raw}]"
        return (fmt,)

    def _transform(
        self,
        image: Any,
        action: str,
        kwargs: dict[str, Any],
        width: int,
        height: int,
    ) -> tuple[str, Any]:
        """Return ``(auto_name_suffix, result)``; bad input raises ValueError."""
        from PIL import ImageOps

        if action == "resize":
            tag = ".resized"
            result = self._resized(image, width, height, kwargs)
        elif action == "grayscale":
            tag = ".grayscale"
            image.load()
            result = ImageOps.grayscale(image)
        elif action == "rotate":
            degrees = float(kwargs.get("rotate", 0))
            tag = f".rotate{degrees:g}"
            image.load()
            result = image.rotate(degrees, expand=True)
        elif action == "flip":
            direction = str(kwargs.get("flip", "")).lower()
            if direction not in ("horizontal", "vertical"):
                raise ValueError("flip requires flip=horizontal or flip=vertical")
            tag = f".flip-{direction}"
            image.load()
            result = (
                ImageOps.mirror(image)
                if direction == "horizontal"
                else ImageOps.flip(image)
            )
        elif action == "convert":
            tag = ".convert"
            result = image
        else:
            raise ValueError(UNKNOWN_ACTION)

        if kwargs.get("grayscale"):
            result = ImageOps.grayscale(result)

        return tag, result

    def _resized(self, image: Any, width: int, height: int, kwargs: dict[str, Any]) -> Any:
        requested_width = int(kwargs.get("width") or 0)
        requested_height = int(kwargs.get("height") or 0)
        if not requested_width and not requested_height:
            raise ValueError("resize requires width or height")
        if requested_width and not requested_height:
            requested_height = max(1, round(requested_width * height / width))
        if requested_height and not requested_width:
            requested_width = max(1, round(requested_height * width / height))
        if not (1 <= requested_width <= 4096 and 1 <= requested_height <= 4096):
            raise ValueError("requested dimensions exceed limits")
        if requested_width * requested_height > MAX_IMAGE_PIXELS:
            raise ValueError("requested dimensions exceed limits")

        image.load()
        return image.resize((requested_width, requested_height))

    def _target(
        self,
        source: Path,
        output_path: str | None,
        fmt: tuple[str],
        tag: str,
    ) -> tuple[Path, bool]:
        """Destination and whether the caller asked for it explicitly."""
        pillow_format = fmt[0]
        if output_path:
            target = Path(str(output_path))
            if not target.is_absolute():
                target = self._root / target
            # The caller named the destination, so writing there is expected;
            # auto-named outputs never overwrite an existing file.
            return target, True
        return source.parent / f"{source.name}{tag}.{_FORMAT_EXTENSIONS[pillow_format]}", False