"""Smoke test: every app module imports cleanly."""

import importlib
import importlib.util
import os
import pkgutil
import sys


def _ensure_paths():
    """Ensure project root + site-packages are on sys.path (idempotent)."""
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    if root not in sys.path:
        sys.path.insert(0, root)
    # Add site-packages dirs so app.tui's "import textual" resolves.
    import importlib.util as _util
    _spec = _util.find_spec("textual")
    if _spec is not None and _spec.origin is not None:
        _td = os.path.dirname(os.path.dirname(_spec.origin))
        if _td not in sys.path:
            sys.path.insert(0, _td)
    # Add the running interpreter's site-packages. Never point at a checked-in
    # .venv: an old non-editable install there (e.g. a stale plugins/loader.py)
    # shadows the repo copy and makes results depend on which venv pytest runs
    # under. The active env already provides its own deps.
    import sysconfig

    _site = sysconfig.get_paths()["purelib"]
    if _site not in sys.path:
        sys.path.insert(0, _site)


def _module_names(pkg, prefix):
    names = []
    for mod in pkgutil.walk_packages(pkg.__path__, prefix=prefix):
        names.append(mod.name)
    return names


def test_all_app_modules_import():
    _ensure_paths()

    # Lazy import so it sees the fixed sys.path.
    import app as app_pkg

    names = _module_names(app_pkg, "app.")
    try:
        importlib.import_module("textual.app")
    except ImportError:
        names = [name for name in names if name != "app.terminal.ui"]
    failures = []
    for name in names:
        try:
            importlib.import_module(name)
        except Exception as exc:  # noqa: BLE001
            import traceback
            print(f"\nDEBUG import failed: {name}")
            print(f"  Error: {exc}")
            traceback.print_exc()
            failures.append((name, str(exc)))
    assert not failures, f"import failures: {failures}"


def test_settings_defaults():
    from app.config.settings import get_settings

    s = get_settings()
    assert s.model_name
    assert s.enable_auto_learning is True
