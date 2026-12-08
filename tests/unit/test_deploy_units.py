"""Deploy-unit hygiene: tracked systemd units must stay installable.

Regression guard for the Stage B cleanup that removed units still pointing at
the pre-rename ``/home/meow/Projects/MOON`` tree and at scripts deleted in
earlier refactors. Remaining units use install-time placeholders
(``__MOON_HOME__`` / ``__INSTALL_PATH__``) and must reference scripts that
exist in the canonical tree.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEPLOY = ROOT / "deploy"

# The removed pre-rename tree. "/home/meow/Projects/MOON-AI" is the canonical
# root and must not match, hence the negative lookahead for "-AI".
_STALE_PATH = re.compile(r"/home/meow/Projects/MOON(?!-AI\b)")


def _unit_files():
    return sorted(DEPLOY.glob("*.service")) + sorted(DEPLOY.glob("*.timer"))


def test_no_unit_references_removed_moon_path():
    offenders = [
        unit.name
        for unit in _unit_files()
        if _STALE_PATH.search(unit.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert offenders == [], f"stale hard-coded paths in: {offenders}"


def test_templated_units_reference_existing_scripts():
    missing = []
    for unit in _unit_files():
        text = unit.read_text(encoding="utf-8", errors="ignore")
        for line in text.splitlines():
            if not line.startswith("ExecStart="):
                continue
            tokens = line.split("=", 1)[1].replace("__MOON_HOME__", str(ROOT))
            tokens = tokens.replace("__INSTALL_PATH__/MOON", str(ROOT))
            for token in tokens.split():
                if token.endswith(".py") and token.startswith(str(ROOT)):
                    if not Path(token).exists():
                        missing.append(f"{unit.name}: {token}")
    assert missing == [], f"ExecStart scripts missing from tree: {missing}"
