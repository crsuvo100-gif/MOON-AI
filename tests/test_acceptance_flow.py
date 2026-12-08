import subprocess
import sys
from pathlib import Path
import fnmatch
import shutil
import pytest

_SRC_ROOT = Path(__file__).resolve().parents[1]

# Basename patterns excluded from the isolation copy. ".git*"/".venv*" (rather
# than exact ".git"/".venv") also match preserved trees such as
# ".git.moon-preserved" and second venvs such as ".venv.moon-ai", which on a
# full disk previously made this fixture fail with Errno 28 while copying
# hundreds of MB of objects the acceptance script never reads.
_IGNORE_PATTERNS = (
    "__pycache__", "*.pyc", ".git*", ".gitnexus", ".hermes", "node_modules",
    "archive",
    ".pre_commit_checkpoint", ".venv*", "build", "dist", "MOON-AI_HOME",
    "*.egg-info", "backups", "data", "deploy", "skills", "regexr", "voices",
    "moon_ui", "web", ".claude", ".claude-plugin", ".github", ".vscode",
    ".pytest_cache", ".moon*", ".ori", "_MERGED_FROM_OUTER_MOON_AI",
)


def _copy_ignore(directory, names):
    ignored = {
        name for name in names
        if any(fnmatch.fnmatch(name, pat) for pat in _IGNORE_PATTERNS)
    }
    # Vendored third-party payload (~1.3 GB incl. downloaded sources/binaries)
    # lives under Workflow/downloads/; the acceptance script's test subset
    # does not read it, but the tracked Workflow docs/scripts stay copied.
    if Path(directory) == _SRC_ROOT / "Workflow" and "downloads" in names:
        ignored.add("downloads")
    return ignored

@pytest.fixture
def repo_copy(tmp_path):
    """Copy the entire repository into a temporary directory for isolation.

    The copy is selective (settings exclude tool caches, version control and
    virtualenv directories) so the fixture stays fast on large monorepos.
    """
    src = Path(__file__).resolve().parents[1]  # project root
    dst = tmp_path / "MOON-AI"
    shutil.copytree(
        src,
        dst,
        symlinks=True,
        ignore_dangling_symlinks=True,
        ignore=_copy_ignore,
    )
    return dst

def test_acceptance_flow(repo_copy):
    """Run the acceptance_test.py script and verify success and a summary.
    The script should exit with 0 and print a summary containing the word
    'Summar' or 'All tests passed'.
    """
    # The repo may contain a top-level 'MOON-AI' package directory.
    script = repo_copy / "scripts" / "acceptance_test.py"
    if not script.is_file():
        # Fallback to nested layout where the package resides in a 'MOON-AI' subdirectory.
        script = repo_copy / "MOON-AI" / "scripts" / "acceptance_test.py"
    script.chmod(0o755)
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True, cwd=repo_copy
    )
    assert result.returncode == 0, f"Non-zero exit: {result.returncode}\n{result.stderr}"
    assert "Summar" in result.stdout or "All tests passed" in result.stdout, "No summary report found"
