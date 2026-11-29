"""MOON-AI top-level command-line entry point for ``python -m moon``.

MOON-AI is a single-package project (all logic lives under ``app``); this
package supplies the documented top-level entry points:

- ``python -m moon``                  -> MOON-AI Terminal REPL (default)
- ``python -m moon terminal``         -> MOON-AI Terminal REPL (explicit)
- ``python -m moon run <task>``       -> CLI single-task runner
- ``python -m moon models``           -> pre-pull per-agent models
- ``python -m moon doctor|status|...``-> CLI subcommands

The real CLI lives in ``main.py`` (the ``moon`` / ``moon-terminal`` console
scripts point at ``main:main``).  This module used to re-implement the parser
and dispatch, which drifted from ``main.py`` (e.g. ``integrations`` / ``work``
were missing, and a few flags diverged).  It now delegates to the single source
of truth so every documented entry point behaves identically:

    python -m moon  ==  moon  ==  python main.py  ==  python -m moon_terminal
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_HERE)

if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Ensure the venv site-packages is importable when this file is run with an
# explicit interpreter path from outside the virtual environment.
if os.path.isdir(os.path.join(_PROJECT_ROOT, ".venv")):
    _VENV_SITE = os.path.abspath(
        os.path.join(_PROJECT_ROOT, ".venv", "lib",
                     sys.version.split()[0], "site-packages"))
    if _VENV_SITE not in sys.path:
        sys.path.insert(0, _VENV_SITE)

# Decontaminate foreign-venv PYTHONPATH before any other import.
import app.config.env_guard  # noqa: E402,F401

import argparse  # noqa: E402 (must follow env_guard)
import asyncio  # noqa: E402 (must follow env_guard)
import sys  # noqa: E402 (must follow env_guard)
import moon.build as build_mod  # noqa: E402 (must follow env_guard)

# Import the real CLI MODULE via its own env_guard, so a foreign-venv
# PYTHONPATH cannot shadow the project's own ``app`` package and the
# module-level names (ArgumentParser, _run, _prefetch_models, ...) stay
# importable via ``main``.
import main as _real_main  # noqa: E402 (must follow env_guard); the file main.py, not the function

# The REPL is imported lazily for the default/terminal case only.
from app.terminal.repl import main as repl_main  # noqa: E402 (after env guard)


def _build_parser() -> argparse.ArgumentParser:
    # Mirror of main.py: std argparse with the same subcommands and help
    # text so `python -m MOON-AI -h` matches the console-script help.
    ap = argparse.ArgumentParser(prog="moon", description="Standalone AI Agent")
    sub = ap.add_subparsers(dest="cmd")
    run_p = sub.add_parser("run", help="Run a single task via LLM (use 'terminal' for interactive mode)")
    run_p.add_argument("task", nargs="?", default=None, help="Task to run (required; use 'moon terminal' for interactive mode)")
    run_p.add_argument("--task", dest="task_flag", default=None, help="Task to run (required for 'run')")
    run_p.add_argument("--agent", default=None, help="Agent name to run the task with")
    sub.add_parser("models", help="Pre-pull all per-agent preferred models so agents are ready")
    # Single terminal interface: Hermes-style Textual TUI (moonscope).
    #   MOON-AI / MOON-AI terminal  ->  Hermes-style TUI (moonscope)
    #   MOON-AI run <task>          ->  one-shot task runner (no task -> usage)
    #   MOON-AI cli  ->  readline REPL (fallback, Hermes-feature-rich)
    #   MOON-AI terminal-moon  ->  standalone MOON-AI Terminal (terminal_moon/ sub-project)
    sub.add_parser("terminal", help="Interactive MOON-AI Terminal REPL (brain-connected)")
    sub.add_parser("telegram", help="Launch MOON-AI's Telegram bot listener (polling)")
    sub.add_parser("doctor", help="Health check: Python/deps/config/DB/agents/tools/model/git")
    sub.add_parser("status", help="Check the running MOON-AI backend health endpoint")
    sub.add_parser("backup", help="Snapshot runtime data into backups/ (cross-platform)")
    restore_p = sub.add_parser("restore", help="Restore a backups/moon_<timestamp> snapshot")
    restore_p.add_argument("snapshot", help="Path to the backup snapshot")
    restore_p.add_argument(
        "--confirm-overwrite",
        action="store_true",
        help="Allow replacing existing runtime files after reviewing the snapshot",
    )
    acp_p = sub.add_parser(
        "acp",
        help="Delegate a task to the local ACP agent (explicit approval required)",
    )
    acp_p.add_argument("objective", nargs="*", help="Task text sent to the ACP agent")
    acp_p.add_argument(
        "--workspace",
        default=".",
        help="Existing workspace path used by the ACP agent (default: current directory)",
    )
    acp_p.add_argument(
        "--confirm",
        action="store_true",
        help="Approve starting the ACP agent; it may use configured external providers",
    )
    acp_p.add_argument(
        "--inspect",
        action="store_true",
        help="Show the ACP agent's declared identity and capabilities without sending a task",
    )
    sub.add_parser("install", help="Run the Python bootstrap installer (venv + deps + models)")
    sub.add_parser("setup", help="First-run setup wizard (configure .env, then install)")
    sub.add_parser("uninstall", help="Remove MOON-AI auto-start wiring (launcher, services, desktop)")
    sub.add_parser("update", help="Safe update: git pull --ff-only + pip install -e . --upgrade")
    sub.add_parser("version", help="Print MOON-AI version")
    build_p = sub.add_parser("build", help="Scaffold a complete project (VS Code + Makefile + Dockerfile + hermes-acp)")
    build_p.add_argument("project_dir", nargs="?", default=".", help="Project directory to scaffold (default: current dir)")
    build_p.add_argument("--lang", default=None, help="Override language detection (python|node|rust|go|cpp|java)")
    build_p.add_argument("--out", default=None, help="Output directory (default: project dir)")
    build_p.add_argument("--force", action="store_true", help="Overwrite existing generated files")
    return ap


def _run_terminal() -> int:
    repl_main()
    return 0


def _cmd_run(args) -> int:
    task = args.task or args.task_flag
    if task:
        asyncio.run(_real_main._run(task, args.agent))
        return 0
    print("No task given. Use: MOON-AI run \"<task>\" or MOON-AI <subcommand>", file=sys.stderr)
    return 1


def _cmd_models() -> int:
    asyncio.run(_real_main._prefetch_models())
    return 0


def _cmd_terminal() -> int:
    return _run_terminal()


def _cmd_telegram() -> int:
    from app.services.telegram_bot import main as _tg_main
    raise SystemExit(_tg_main())


def _dispatch(args) -> int:
    if args.cmd == "run":
        return _cmd_run(args)
    if args.cmd == "models":
        return _cmd_models()
    if args.cmd == "terminal":
        return _cmd_terminal()
    if args.cmd == "telegram":
        return _cmd_telegram()
    if args.cmd == "version":
        _real_main._cmd_version()
        return 0
    if args.cmd == "build":
        return _cmd_build(args)
    if args.cmd == "status":
        raise SystemExit(_real_main._cmd_status())
    if args.cmd == "doctor":
        # Was advertised by the subparser but had no dispatch branch, so
        # `moon doctor` silently printed help instead of running the check.
        raise SystemExit(_real_main._cmd_doctor())
    if args.cmd == "backup":
        raise SystemExit(_real_main._cmd_backup())
    if args.cmd == "restore":
        raise SystemExit(
            _real_main._cmd_restore(args.snapshot, confirm_overwrite=args.confirm_overwrite)
        )
    if args.cmd == "acp":
        return _real_main._cmd_acp(
            " ".join(args.objective),
            args.workspace,
            confirmed=args.confirm,
            inspect_only=args.inspect,
        )
    if args.cmd == "install":
        raise SystemExit(_real_main._cmd_install())
    if args.cmd == "setup":
        raise SystemExit(_real_main._cmd_setup())
    if args.cmd == "uninstall":
        raise SystemExit(_real_main._cmd_uninstall())
    if args.cmd == "update":
        raise SystemExit(_real_main._cmd_update())
    # No/unknown subcommand -> help
    argparse.ArgumentParser(prog="moon", description="Standalone AI Agent").print_help()
    return 0


def _cmd_build(args) -> int:
    # Scaffold a complete project: VS Code config + Makefile + Dockerfile + hermes-acp wiring
    project_dir = args.project_dir
    if project_dir is None:
        project_dir = "."
    lang = args.lang or build_mod.detect_language(project_dir)
    result = build_mod.scaffold(project_dir, lang)
    print(f"[MOON-AI] built '{result.language}' project in {result.project}")
    print(f"[MOON-AI] generated {result.num_files} file(s)")
    if result.notes:
        print("NOTES:")
        for n in result.notes:
            print(f"    - {n}")
    return 0


def main(argv=None) -> int:
    """Run the canonical MOON-AI CLI from ``main.py``.

    ``argv`` is optional for tests/programmatic use; when omitted the real
    process arguments are used (exactly like the console script).
    """
    # Imported lazily so the env guard above always runs first.
    from main import main as _canonical_main  # noqa: PLC0415

    if argv is None:
        return _canonical_main()

    old_argv = sys.argv
    sys.argv = [old_argv[0] if old_argv else "moon", *list(argv)]
    try:
        return _canonical_main()
    finally:
        sys.argv = old_argv


def _main() -> None:
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        sys.stderr.write("\nMOON-AI interrupted by user.\n")
        raise SystemExit(130)


if __name__ == "__main__":
    _main()
