"""plugins package (spec 45).

Deterministic package root for the plugin loader so that
``from plugins.loader import load_plugins`` resolves to the repo's loader.
"""

from .loader import load_plugins  # noqa: F401

__all__ = ["load_plugins"]
