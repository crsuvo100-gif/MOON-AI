#!/usr/bin/env python3
"""MOON-AI fresh-machine bootstrap (Linux, macOS, Windows).

Usage (after cloning the repo):

    python3 scripts/setup_repo.py --yes          # Linux / macOS
    py -3 scripts\\setup_repo.py --yes            # Windows

What it does:
  1. Verifies Python 3.10+
  2. Reuses the current checkout, or clones the canonical GitHub repository
  3. Creates .venv (unless --no-venv)
  4. Installs the package in editable mode with optional extras
  5. Copies .env.example to .env only if .env is absent (never overwrites secrets)
  6. Runs `python -m moon doctor` as a non-fatal health check

Use --dry-run to print the exact commands without changing anything.
"""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_REPO_URL = "https://github.com/crsuvo100-gif/MOON-AI.git"
SSH_REPO_URL = "git@github.com:crsuvo100-gif/MOON-AI.git"
KNOWN_EXTRAS = ("hf", "telegram", "data", "runtime")


def log(message: str) -> None:
    print(f"[setup] {message}", flush=True)


def run(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    dry_run: bool = False,
    check: bool = True,
) -> int:
    """Run a command, echoing it first. Returns the exit code."""
    printable = " ".join(shlex.quote(part) for part in cmd)
    where = f" (cwd={cwd})" if cwd else ""
    if dry_run:
        print(f"[dry-run]{where} {printable}")
        return 0
    print(f"+ {printable}{where}")
    result = subprocess.run(cmd, cwd=cwd, check=False)
    if check and result.returncode != 0:
        raise SystemExit(f"Command failed with exit {result.returncode}: {printable}")
    return result.returncode


def venv_python(venv_dir: Path) -> Path:
    """Return the interpreter inside a venv on any OS."""
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def resolve_repo(args: argparse.Namespace, dry_run: bool) -> Path:
    """Clone the repo or validate the current checkout."""
    if args.no_clone:
        root = Path.cwd().resolve()
        if not (root / "pyproject.toml").is_file() and not dry_run:
            raise SystemExit(
                f"No pyproject.toml in {root}. Run from the repository root or omit --no-clone."
            )
        log(f"Using current checkout: {root}")
        return root

    target = Path(args.target).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True) if not dry_run else None
    if (target / "pyproject.toml").is_file():
        log(f"Reusing existing checkout: {target}")
        return target
    if (target / ".git").exists() and not dry_run:
        raise SystemExit(
            f"{target} looks like a git checkout but has no pyproject.toml; refusing to overwrite."
        )
    repo_url = args.repo_url
    if repo_url == DEFAULT_REPO_URL and args.ssh:
        repo_url = SSH_REPO_URL
    run(["git", "clone", repo_url, str(target)], dry_run=dry_run)
    if dry_run:
        return target
    if not (target / "pyproject.toml").is_file():
        raise SystemExit(f"Clone succeeded but no pyproject.toml found in {target}")
    return target


def bootstrap(args: argparse.Namespace) -> int:
    dry_run = args.dry_run
    if sys.version_info < (3, 10):
        raise SystemExit(
            f"Python 3.10+ required; found {sys.version.split()[0]}. "
            "Install a newer interpreter or pass --python PATH_TO_PYTHON310."
        )

    root = resolve_repo(args, dry_run)

    if args.no_venv:
        python_bin = Path(sys.executable if args.python is None else args.python)
        log(f"Using existing interpreter: {python_bin}")
    else:
        venv_dir = root / args.venv_name
        python_bin = venv_python(venv_dir)
        if not venv_dir.exists() or not python_bin.exists():
            base_python = sys.executable if args.python is None else args.python
            run([str(base_python), "-m", "venv", str(venv_dir)], dry_run=dry_run)
        else:
            log(f"Reusing virtual environment: {venv_dir}")

    run(
        [str(python_bin), "-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel"],
        cwd=root,
        dry_run=dry_run,
    )

    extras = [item.strip() for item in args.extras.split(",") if item.strip()] if args.extras else []
    unknown = [item for item in extras if item not in KNOWN_EXTRAS]
    if unknown:
        log(f"NOTE: unrecognised extras will be passed to pip anyway: {', '.join(unknown)}")
    install_target = f".[{','.join(extras)}]" if extras else "."
    run(
        [str(python_bin), "-m", "pip", "install", "-e", install_target],
        cwd=root,
        dry_run=dry_run,
    )

    env_example = root / ".env.example"
    env_file = root / ".env"
    if env_example.is_file() and not env_file.exists():
        if dry_run:
            print(f"[dry-run] copy {env_example} -> {env_file}")
        else:
            shutil.copyfile(env_example, env_file)
            log("Created .env from .env.example (add secrets here; never commit it)")
    elif env_file.exists():
        log("Existing .env preserved (secrets were not touched)")

    if not args.skip_doctor:
        code = run([str(python_bin), "-m", "moon", "doctor"], cwd=root, dry_run=dry_run, check=False)
        if code != 0:
            log("doctor reported a problem; see output above. Setup files are still in place.")

    launcher = str(python_bin)
    print()
    if dry_run:
        print("MOON-AI setup dry run complete. No changes were made.")
    else:
        print("MOON-AI setup complete.")
    print(f"  Project:  {root}")
    print(f"  Python:   {launcher}")
    print("  Check:    moon doctor")
    print("  Terminal: moon terminal")
    print("  HTTP UI:  python -m uvicorn app.terminal_interface:app --host 127.0.0.1 --port 8777")
    print("  Docs:     docs/INSTALLATION.md")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bootstrap MOON-AI from GitHub on Linux, macOS, or Windows."
    )
    parser.add_argument(
        "--repo-url",
        default=DEFAULT_REPO_URL,
        help=f"Git URL to clone (default: {DEFAULT_REPO_URL})",
    )
    parser.add_argument(
        "--ssh",
        action="store_true",
        help=f"Use {SSH_REPO_URL} instead of HTTPS when --repo-url is the default",
    )
    parser.add_argument(
        "--target",
        default=(str(Path.cwd()) if (Path.cwd() / "pyproject.toml").is_file() else str(Path.cwd() / "MOON-AI")),
        help="Directory to clone into (default: ./MOON-AI)",
    )
    parser.add_argument(
        "--no-clone",
        action="store_true",
        help="Bootstrap the current checkout instead of cloning",
    )
    parser.add_argument("--python", help="Python interpreter to use (default: running interpreter)")
    parser.add_argument("--venv-name", default=".venv", help="Virtual environment directory name")
    parser.add_argument("--no-venv", action="store_true", help="Install into the chosen interpreter")
    parser.add_argument(
        "--extras",
        default="",
        help="Comma-separated extras: hf,telegram,data,runtime",
    )
    parser.add_argument("--skip-doctor", action="store_true", help="Skip the final health check")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing")
    parser.add_argument("--yes", action="store_true", help="Non-interactive alias (no prompts today)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    return bootstrap(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
