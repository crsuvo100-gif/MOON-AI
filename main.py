"""MOON-AI CLI entrypoint."""

from __future__ import annotations

# Decontaminate PYTHONPATH BEFORE any other imports (see app/config/env_guard.py).
import app.config.env_guard  # noqa: F401  (strips foreign-venv PYTHONPATH)

import argparse
import asyncio
import os
import sys

from pathlib import Path
import moon.build as build_mod

from app.brain.orchestrator import Orchestrator
from app.config.logging import get_logger, install_logging_redaction
from app.config.settings import get_settings

logger = get_logger(__name__)





def _ensure_default_peer() -> None:
    """Idempotently register MOON-AI's own loopback peer so the global connector
    always shows a LIVE connection (verified via 'connect health'/'federate').

    This is additive: it only registers the peer if absent, and never clobbers a
    user-managed registry. The default registry file (connections/registry.json)
    already seeds this; this is a belt-and-suspenders for fresh clones.
    """
    try:
        from app.connector.gateway import ConnectionGateway

        gw = ConnectionGateway()
        if gw.get("moon_local") is None:
            from app.connector.gateway import ConnectionRecord

            from app.config.settings import get_settings

            s = get_settings()
            gw.register(ConnectionRecord(
                name="moon_local", kind="agent",
                url=s.model_base_url.rstrip("/"), model=s.model_name,
                scope="network.agent", permissions=("network.agent",),
                credential_ref="", enabled=True,
                metadata={"note": "Loopback peer: MOON-AI's own Ollama-compatible endpoint (default live connection)."},
            ))
            print("🌙 Registered default loopback peer 'moon_local' (global connector)")
    except Exception as exc:  # noqa: BLE001
        logger.warning("default peer registration skipped: %s", exc)


def _ensure_ollama() -> None:
    """Best-effort: make sure MOON-AI's local model backend (Ollama) is reachable
    before the terminal/API starts, so the Orchestrator's setup() has a model to
    bind to (Phase 26 startup readiness).

    Additive + non-destructive: if Ollama is already up it is a no-op; if it
    cannot be started we still launch MOON-AI (it degrades to the cloud fallbacks /
    reports the backend as unavailable rather than crashing). Mirrors the
    long-standing logic in scripts/moon_launcher.py.
    """
    import os
    import platform
    import shutil
    import subprocess
    import urllib.request

    host = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434")
    try:
        with urllib.request.urlopen(f"http://{host}/api/tags", timeout=3) as r:
            if r.status == 200:
                return
    except Exception:
        pass
    print(f"🌙 Ollama not reachable at {host} -- attempting to start")
    try:
        if platform.system() == "Linux" and shutil.which("systemctl") is not None:
            cmd = ["systemctl", "start", "ollama"]
            if os.geteuid() != 0:
                cmd = ["sudo", *cmd]
            subprocess.run(cmd, check=False)
        else:
            exe = shutil.which("ollama")
            if exe:
                subprocess.Popen([exe, "serve"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as exc:  # noqa: BLE001
        logger.warning("ollama autostart skipped: %s", exc)


async def _prefetch_models():
    import json

    from app.brain.agent_model_manager import AgentModelManager

    settings = get_settings()
    mgr = AgentModelManager(
        base_url=settings.model_base_url, api_key=settings.model_api_key,
        default_model=settings.model_name, temperature=settings.model_temperature,
        max_tokens=settings.model_max_tokens, timeout=settings.model_timeout,
    )
    results = await mgr.prefetch_all()
    print(json.dumps(results, indent=2))
    ready = [m for m, ok in results.items() if ok]
    print(f"\n{len(ready)}/{len(results)} models ready: " + ", ".join(ready))


async def _run(task, agent):
    """Run a task through the full Orchestrator (advanced brain + agents + memory)."""
    from app.config.settings import get_settings as _gs
    from app.models.task import Task
    import asyncio as _asyncio

    settings = _gs()
    orchestrator = Orchestrator(settings)
    try:
        await orchestrator.setup()
    except Exception as exc:
        print(f"[MOON-AI: orchestrator setup failed: {exc}]")
        return

    # Create a task model
    t = Task(prompt=task, agent_name=agent or "auto")

    # Pick an agent
    agent_card = None
    if agent and agent in orchestrator._agents:
        agent_card = orchestrator._agents[agent]
    elif orchestrator._agents:
        agent_card = list(orchestrator._agents.values())[0]

    if agent_card is None:
        print("[MOON-AI: no agents available]")
        return

    # Run the task through the full cognition loop
    try:
        result_task = await orchestrator.run_task(t)
        content = result_task.result or ""
        if content:
            print(f"RESULT: {content}")
        else:
            print("(no response from model)")
    except _asyncio.TimeoutError:
        print("[MOON-AI: task timed out]")
    except Exception as exc:
        print(f"[MOON-AI: task failed: {exc}]")
    finally:
        try:
            await orchestrator.teardown()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# `moon terminal` -- launch the Hermes-style CLI terminal (REPL, voice, shell).
# This is the single user-facing surface: a readline-driven interactive session
# with integrated voice (espeak-ng + Kokoro/F5-TTS), shell commands, and the
# full MOON-AI brain behind it. No browser or web UI involved.
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# `_cmd_ui()` removed: the web UI (moon_terminal.html / Three.js 3D brain orb /
# avatar images / theme.json) has been stripped from app/terminal_interface.py.
# `moon ui` no longer exists as a subcommand -- use `moon` or `moon terminal`
# for the Hermes-style CLI REPL, or hit the REST+WebSocket API directly.
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Python-first operational commands (spec 9/10/25/26). All additive -- the
# existing start/run/models/terminal/tui/shell subcommands and the
# default-terminal behaviour are preserved untouched.
# ---------------------------------------------------------------------------

def _cmd_version() -> None:
    try:
        import importlib.metadata as md
        ver = md.version("moon-ai-agent")
    except Exception:
        ver = "0.1.0"
    print(f"moon-ai-agent {ver}")


def _cmd_status() -> int:
    import urllib.request

    host = "127.0.0.1:8777"
    try:
        with urllib.request.urlopen("http://" + host + "/api/health", timeout=5) as r:
            body = r.read().decode("utf-8", "replace")
        print(f"MOON-AI backend at {host}: HEALTHY")
        print(body)
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"MOON-AI backend at {host}: UNREACHABLE ({exc})")
        print("Start it with:  python -m MOON-AI  (or: python -m MOON-AI terminal)")
        return 1




def _cmd_voice(action: str = "status", text: str | None = None) -> int:
    """Voice CLI (closes the documented-but-unwired gap F-03/R-05).

    ``status`` (default) reports TTS/STT backend availability without
    touching audio hardware; ``say <text>`` speaks via ``app.voice.Voice``
    (the espeak-ng female-voice fallback) when a backend is available and
    otherwise fails with an actionable message instead of staying silent.
    """
    from app.voice import Voice

    voice = Voice()
    if action == "say":
        if not text:
            print('No text given. Use: moon voice say "<text>"', file=sys.stderr)
            return 1
        if not voice.available():
            print(
                "Voice output unavailable: no TTS backend detected "
                "(install espeak-ng for the fallback voice, or configure a "
                "VoiceEngine backend such as Kokoro/F5).",
                file=sys.stderr,
            )
            return 1
        # Voice.speak is async (returns a WAV path or None); drive it from
        # this sync CLI instead of dropping the coroutine.
        import inspect

        result = voice.speak(text)
        if inspect.iscoroutine(result):
            result = asyncio.run(result)
        if not result:
            print(
                "Voice output failed: TTS backend produced no audio "
                "(see logs for the underlying espeak failure).",
                file=sys.stderr,
            )
            return 1
        print(f"Voice audio: {result}")
        return 0
    print(f"Voice TTS (fallback) available: {voice.available()}")
    print(f"Voice STT (microphone) available: {voice.stt_available()}")
    try:
        from app.voice_engine import VoiceEngine

        for name, value in sorted(VoiceEngine().backend_status().items()):
            print(f"VoiceEngine {name}: {value}")
    except Exception as exc:  # noqa: BLE001 - status must never crash the CLI
        print(f"VoiceEngine status unavailable: {exc}")
    return 0



def _cmd_doctor() -> int:
    """Real health check (spec 10). Reports PASS / WARN / FAIL per subsystem."""
    import platform

    checks: list[tuple[str, str, str]] = []

    def add(name: str, ok: bool, detail: str, warn: bool = False) -> None:
        state = "PASS" if ok else ("WARN" if warn else "FAIL")
        checks.append((name, state, detail))

    # 1. Python version
    py_ok = sys.version_info >= (3, 10)
    add("Python version", py_ok, f"{platform.python_version()} (need >=3.10)")

    # 2. Dependencies importable (each core dep checked individually so the
    #    doctor reports the missing one instead of only the last import)
    try:
        import fastapi  # noqa: F401
        import uvicorn  # noqa: F401
        import pydantic  # noqa: F401
        import pydantic_settings  # noqa: F401
        import openai  # noqa: F401
        import httpx  # noqa: F401

        add("Core dependencies", True, "fastapi/uvicorn/pydantic/openai/httpx importable")
    except Exception as exc:  # noqa: BLE001
        add("Core dependencies", False, f"missing: {exc}")

    # 3. Project package imports
    try:
        import app.brain.orchestrator  # noqa: F401
        add("Project imports", True, "app package imports clean")
    except Exception as exc:  # noqa: BLE001
        add("Project imports", False, f"import error: {exc}")

    # 4. Configuration / .env
    env_path = Path(".env")
    env_example = Path(".env.example")
    add(".env present", env_path.is_file(),
        ".env found" if env_path.is_file() else ".env missing (copy .env.example and fill secrets)",
        warn=not env_path.is_file())
    add(".env.example present", env_example.is_file(), "template exists")

    # 5. Required runtime directories (create them here so `doctor` leaves the
    #    installation in the state it reports as healthy, instead of warning
    #    about directories the app will only create on first real use).
    for d in ("data", "data/agents", "data/memory", "data/knowledge", "app/logs"):
        p = Path(d)
        if not p.is_dir():
            try:
                p.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass
        add(f"dir:{d}", p.is_dir(), "exists" if p.is_dir() else "could not be created",
            warn=not p.is_dir())

    # 6. Databases — initialize them through the real store classes so `doctor`
    #    leaves the installation in the state it reports as healthy, instead of
    #    warning about files that were only created on first real use.
    init_error = ""
    try:
        from app.agent_factory.store import AgentStore
        from app.execution import ExecutionManager

        AgentStore(Path("data/agents/agent_factory.db"))
        ExecutionManager(Path("data/executions.db"))
    except Exception as exc:  # noqa: BLE001
        init_error = f" (initialization failed: {exc})"

    for db in ("data/agents/agent_factory.db", "data/executions.db"):
        p = Path(db)
        detail = "exists" if p.is_file() else f"not created yet{init_error}"
        add(f"db:{db}", p.is_file(), detail, warn=not p.is_file())

    # 7. Model runtime (Ollama reachability, optional)
    import urllib.request
    host = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434")
    try:
        with urllib.request.urlopen(f"http://{host}/api/tags", timeout=3) as r:
            ok = r.status == 200
        add("Model runtime (Ollama)", ok, f"reachable at {host}" if ok else "not reachable", warn=not ok)
    except Exception:
        add("Model runtime (Ollama)", False, f"not reachable at {host} (install Ollama + pull models)", warn=True)

    # 8. Agents & tools (real import)
    try:
        from app.brain.orchestrator import Orchestrator
        from app.config.settings import get_settings

        async def _probe() -> tuple[int, int, str | None]:
            # Set up and tear down in ONE event loop. Running setup and teardown
            # in separate `asyncio.run` calls can leave MCP client tasks bound to
            # a closed loop and emit "Task was destroyed" noise at interpreter exit.
            o = Orchestrator(get_settings())
            n_agents = n_tools = 0
            setup_error: str | None = None
            try:
                await o.setup()
                n_agents = len(getattr(o, "_agents", {}) or {})
                reg = getattr(getattr(o, "_tools", None), "_registry", None)
                n_tools = len(getattr(reg, "tool_names", []) or [])
            except Exception as exc:  # noqa: BLE001
                setup_error = str(exc)
            try:
                await o.teardown()
            except Exception as exc:  # noqa: BLE001
                setup_error = setup_error or str(exc)
            return n_agents, n_tools, setup_error

        n_agents, n_tools, probe_error = asyncio.run(_probe())
        if probe_error:
            add("Orchestrator setup", False, f"setup error: {probe_error}", warn=True)
        else:
            add("Agents loadable", n_agents > 0, f"{n_agents} agents registered")
            add("Tools loadable", n_tools > 0, f"{n_tools} tools registered")
    except Exception as exc:  # noqa: BLE001
        add("Agents/Tools", False, f"load error: {exc}")

    # 9. Git integrity
    try:
        import subprocess as _sp
        out = _sp.run(["git", "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
        add("Git repository", out.returncode == 0, "repo intact" if out.returncode == 0 else "not a git repo")
    except Exception:
        add("Git repository", False, "git unavailable", warn=True)

    # Report
    fails = [c for c in checks if c[1] == "FAIL"]
    warns = [c for c in checks if c[1] == "WARN"]
    for name, state, detail in checks:
        print(f"[{state}] {name}: {detail}")
    print("-" * 60)
    if fails:
        print(f"RESULT: FAIL ({len(fails)} failed, {len(warns)} warning)")
        return 1
    if warns:
        print(f"RESULT: WARN ({len(warns)} warning, 0 failed)")
        return 0
    print("RESULT: PASS")
    return 0


def _cmd_backup() -> int:
    """Snapshot runtime data into backups/ using the EXISTING component.

    Delegates to app/runtime/backup.py (spec 25) rather than reimplementing it
    -- spec 1: never duplicate an equivalent system, reuse the existing one.
    """
    try:
        from app.config.settings import get_settings
        from app.runtime.backup import backup
    except Exception as exc:  # noqa: BLE001
        print(f"backup unavailable: {exc}")
        return 1
    if not get_settings().snapshots_enabled:
        print("snapshots disabled (SNAPSHOTS_ENABLED=1 to opt in)")
        return 2
    try:
        dest = backup()
        print(f"BACKUP COMPLETE -> {dest}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"BACKUP FAILED: {exc}")
        return 1


def _cmd_restore(snapshot: str | Path | None = None, *, confirm_overwrite: bool = False) -> int:
    """Restore a backups/moon_<timestamp> snapshot via the existing component."""
    try:
        from app.runtime.backup import restore
    except Exception as exc:  # noqa: BLE001
        print(f"restore unavailable: {exc}")
        return 1
    if snapshot is None:
        print(
            "usage: python -m MOON-AI restore <snapshot-dir> "
            "[--confirm-overwrite]"
        )
        return 2
    snap = Path(snapshot)
    if not snap.is_dir():
        print(f"snapshot not found: {snap}")
        return 2
    try:
        restored = restore(snap, confirmed=confirm_overwrite)
        print(f"RESTORE COMPLETE -> restored: {', '.join(restored) or 'nothing'}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"RESTORE FAILED: {exc}")
        return 1


def _cmd_acp(
    objective: str,
    workspace: str | Path,
    *,
    confirmed: bool = False,
    inspect_only: bool = False,
) -> int:
    """Inspect or delegate to the configured local ACP agent after operator approval."""
    if confirmed is not True:
        print("ACP access requires explicit operator approval with --confirm.", file=sys.stderr)
        return 2
    cwd = Path(workspace).resolve()
    if not cwd.is_dir():
        print(f"ACP workspace is not a directory: {cwd}", file=sys.stderr)
        return 2
    if inspect_only and objective.strip():
        print("--inspect cannot be combined with a task objective.", file=sys.stderr)
        return 2
    if not inspect_only and not objective.strip():
        print("Provide a task objective or use --inspect.", file=sys.stderr)
        return 2

    from app.connector.acp import ACPSubprocessConnector

    async def _run() -> dict:
        connector = ACPSubprocessConnector(cwd=cwd)
        try:
            if inspect_only:
                return {"status": "inspected", "manifest": await connector.connect()}
            return await connector.delegate(objective, confirmed=True)
        finally:
            await connector.close()

    try:
        result = asyncio.run(_run())
    except Exception as exc:  # noqa: BLE001
        print(f"ACP operation failed: {exc}", file=sys.stderr)
        return 1
    if result["status"] == "inspected":
        import json

        print(json.dumps(result["manifest"], indent=2, sort_keys=True))
        return 0
    if result["status"] != "completed":
        print(f"ACP delegation {result['status']}: {result.get('error', '')}", file=sys.stderr)
        return 1
    print(result["answer"])
    return 0


def _resolve_installer(name: str) -> Path | None:
    """Resolve a bundled installer script from the project root or scripts/."""
    root = Path(__file__).resolve().parent
    for candidate in (root / name, root / "scripts" / name):
        if candidate.is_file():
            return candidate
    return None


def _cmd_setup() -> int:
    """First-run setup wizard (interactive config -> .env -> installer).

    Delegates to script.py, the single consolidated installer that replaced
    install_moon.py / setup_wizard.py / install.sh (commit 7fd368a).
    """
    import importlib.util

    installer = _resolve_installer("script.py")
    if installer is None:
        print("script.py (installer) not found (looked in root and scripts/)")
        return 2
    spec = importlib.util.spec_from_file_location(
        "moon_installer", str(installer.resolve()))
    if spec is None or spec.loader is None:
        print("script.py could not be loaded")
        return 2
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for entry in ("main", "run"):
        fn = getattr(mod, entry, None)
        if callable(fn):
            rc = fn()
            return rc if isinstance(rc, int) else 0
    # No main()/run(): execute the module body (top-level installer script).
    return 0


def _cmd_uninstall() -> int:
    """Native MOON-AI uninstaller (safe by default -- removes auto-start wiring)."""
    import importlib.util

    script = _resolve_installer("uninstall_moon.py")
    if script is None:
        print("uninstall_moon.py not found (looked in root and scripts/)")
        return 2
    spec = importlib.util.spec_from_file_location(
        "uninstall_moon", str(script.resolve()))
    if spec is None or spec.loader is None:
        print("uninstall_moon.py could not be loaded")
        return 2
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.main() or 0


def _cmd_install() -> int:
    """Run the consolidated Python installer (script.py).

    script.py replaced install.sh / install_moon.py / install_moon_full.py /
    setup_wizard.py / scripts/install_ollama.py in commit 7fd368a.
    """
    import importlib.util

    installer = _resolve_installer("script.py")
    if installer is None:
        print("script.py (installer) not found (looked in root and scripts/)")
        return 2
    spec = importlib.util.spec_from_file_location(
        "moon_installer", str(installer.resolve()))
    if spec is None or spec.loader is None:
        print("script.py could not be loaded")
        return 2
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for entry in ("main", "run"):
        fn = getattr(mod, entry, None)
        if callable(fn):
            rc = fn()
            return rc if isinstance(rc, int) else 0
    return 0


def _cmd_update() -> int:
    """Safe update: pull latest source + update deps. Never destructive git."""
    import subprocess as _sp
    print("==> MOON-AI update (safe: git pull + pip install -e .)")
    try:
        r = _sp.run(["git", "pull", "--ff-only"], check=False)
        if r.returncode != 0:
            print("WARN: git pull failed/non-fast-forward -- leaving local history intact.")
    except Exception as exc:  # noqa: BLE001
        print(f"WARN: git pull skipped: {exc}")
    try:
        _sp.run([sys.executable, "-m", "pip", "install", "-e", ".", "--upgrade"], check=False)
    except Exception as exc:  # noqa: BLE001
        print(f"WARN: dependency update skipped: {exc}")
    print("==> running doctor")
    return _cmd_doctor()


def _cmd_build(args) -> int:
    # Scaffold a complete project: VS Code config + Makefile + Dockerfile + hermes-acp wiring
    from pathlib import Path

    project_dir = Path(args.project_dir).resolve()
    if project_dir.exists() and not project_dir.is_dir():
        print(f"[MOON-AI] not a directory: {project_dir}", file=sys.stderr)
        return 2
    if not project_dir.exists():
        project_dir.mkdir(parents=True, exist_ok=True)

    out_dir = Path(args.out).resolve() if args.out else None

    # Expand short language aliases (py, js, rs) to canonical dict keys.
    # Canonical keys matching _COMMANDS in moon/build.py are:
    # python, node, rust, go, cpp, java, generic.
    _LANG_ALIASES = {"py": "python", "js": "node", "ts": "node", "rs": "rust"}
    lang = args.lang
    if lang:
        lang = _LANG_ALIASES.get(lang, lang)

    result = build_mod.scaffold(
        project_dir=project_dir,
        lang=lang or None,
        out_dir=out_dir,
        force=bool(getattr(args, "force", False)),
    )
    print(f"[MOON-AI] built '{result.language}' project in {result.project}")
    print(f"[MOON-AI] generated {result.num_files} file(s)")
    if result.notes:
        print("NOTES:")
        for n in result.notes:
            print(f"    - {n}")
    return 0


def main() -> int:
    # Redact before anything is logged: the CLI logs config, prompts and tool
    # payloads, and uvicorn/library loggers can emit them too.
    install_logging_redaction()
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
    voice_p = sub.add_parser(
        "voice",
        help="Voice status (default) or speak text via TTS: moon voice say \"<text>\"",
    )
    voice_p.add_argument(
        "action",
        nargs="?",
        default="status",
        choices=["status", "say"],
        help="status = report TTS/STT backend availability (default); say = speak the following text",
    )
    voice_p.add_argument("text", nargs="*", help="Text to speak (for action 'say')")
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
    build_p.add_argument(
        "--lang",
        default=None,
        help="Override language detection (py|js|rs|cpp|go|java|generic)",
    )
    build_p.add_argument("--out", default=None, help="Output directory (default: project dir)")
    build_p.add_argument("--force", action="store_true", help="Overwrite existing generated files")

    # --- integration hub commands (spec 4, 6, 15, 24) -----------------------
    sub.add_parser("integrations", help="List integrations, connections, lifecycle state and diagnostics - MOON's own integration catalog")
    work_p = sub.add_parser("work", help="Execute an authorized task through the integration hub - MOON owns the runtime path")
    work_p.add_argument("task", nargs="?", default=None, help="Task to execute through the integration hub")
    work_p.add_argument(
        "--confirmed",
        action="store_true",
        help="Confirm use of the configured moon_local connector for this task",
    )
    agents_p = sub.add_parser(
        "agents",
        help="Inspect and maintain the agent factory (staged/approved/quarantine)",
    )
    agents_sub = agents_p.add_subparsers(dest="agents_cmd", required=True)
    agents_sub.add_parser("status", help="Show store and staging/approved/quarantine counts")
    agents_list_p = agents_sub.add_parser("list", help="List agent factory records")
    agents_list_p.add_argument("--status", default=None, help="Filter by status (e.g. staging)")
    agents_list_p.add_argument("--json", action="store_true", help="Emit JSON")
    agents_list_p.add_argument("--root", default=None, help="Agent data root (default: data/agents)")
    agents_list_p.add_argument("--db", default=None, help="Path to agent_factory.db")
    gc_p = agents_sub.add_parser("gc", help="Archive staging/quarantine agents older than N days")
    gc_p.add_argument("--older-than", type=int, default=7, metavar="DAYS", help="Age threshold in days (default: 7)")
    gc_p.add_argument("--apply", action="store_true", help="Archive old agents into <root>/.gc/<timestamp>/")
    gc_p.add_argument("--include-quarantine", action="store_true", help="Also consider quarantine/")
    gc_p.add_argument("--root", default=None, help="Agent data root (default: data/agents)")


    args, remaining = ap.parse_known_args()
    if args.cmd != "acp":
        _ensure_default_peer()
    if args.cmd == "run":
        task = args.task or args.task_flag
        if task:
            asyncio.run(_run(task, args.agent))
        else:
            print("No task given. Use: MOON-AI run \"<task>\" or MOON-AI <subcommand>", file=sys.stderr)
            return 1
    elif args.cmd == "models":
        asyncio.run(_prefetch_models())
    elif args.cmd == "terminal":
        from app.terminal.repl import main as _repl_main
        _repl_main()
        return 0
    elif args.cmd == "cli":
        # CLI entry point moved to ./cli.py (gateways, register, call, status, quit).
        # Gateway:  python ./cli.py --gateway
        # Registers:  python ./cli.py register --name X --kind kind --url U [--model M] [--scope S]
        print(
            "MOON-AI CLI: run `python cli.py --gateway` to start the connection gateway, "
            "or `python cli.py register --name X --kind kind --url U` to register a peer.",
            file=sys.stderr,
        )
        return 1
    elif args.cmd == "voice":
        raise SystemExit(_cmd_voice(args.action, " ".join(args.text) or None))
    elif args.cmd == "status":
        raise SystemExit(_cmd_status())
    elif args.cmd == "doctor":
        # Health check: Python/deps/config/DB/agents/tools/model/git.
        # Was advertised by the subparser but had no dispatch branch, so
        # `moon doctor` silently printed help instead of running the check.
        raise SystemExit(_cmd_doctor())
    elif args.cmd == "backup":
        raise SystemExit(_cmd_backup())
    elif args.cmd == "restore":
        raise SystemExit(
            _cmd_restore(args.snapshot, confirm_overwrite=args.confirm_overwrite)
        )
    elif args.cmd == "acp":
        return _cmd_acp(
            " ".join(args.objective),
            args.workspace,
            confirmed=args.confirm,
            inspect_only=args.inspect,
        )
    elif args.cmd == "install":
        raise SystemExit(_cmd_install())
    elif args.cmd == "setup":
        raise SystemExit(_cmd_setup())
    elif args.cmd == "uninstall":
        raise SystemExit(_cmd_uninstall())
    elif args.cmd == "update":
        raise SystemExit(_cmd_update())
    elif args.cmd == "terminal-moon":
        print("[terminal-moon] terminal_moon/ sub-project has been removed. Use 'moon terminal' instead.", file=sys.stderr)
        raise SystemExit(1)
    elif args.cmd == "telegram":
        # Launch MOON-AI's Telegram bot listener (polling mode).
        # Token is read from TELEGRAM_BOT_TOKEN env var (set via .env or
        # passed explicitly). Runs in-process as a foreground blocking service.
        from app.services.telegram_bot import main as _tg_main
        raise SystemExit(_tg_main())
    elif args.cmd == "version":
        _cmd_version()
        return 0

    elif args.cmd == "integrations":
        from app.connector.hub import IntegrationHub

        hub = IntegrationHub()
        print("[MOON-AI] integration catalog + connections (MOON owns the integration system):")
        print("  lifecycle states:", ", ".join(hub.lifecycle_states()))
        print("  capabilities   :", len(hub.capabilities()))
        print("  connections    :", len(hub.connections()))
        print("  audit entries  :", len(hub._audit))
        print("  health diagnostics:")
        health = asyncio.run(hub.health())
        for it in health["items"]:
            print(f"    - {it['name']} [{it['status'].lower()}] {it['detail']}")
        return 0

    elif args.cmd == "work":
        task = args.task
        if not task:
            print("usage: moon work <task>", file=sys.stderr)
            return 1
        from app.connector.hub import IntegrationHub

        hub = IntegrationHub()
        ok = asyncio.run(hub.execute_permitted_task(task, confirmed=args.confirmed))
        if not ok.get("ok"):
            print(f"[MOON-AI] work failed: {ok.get('error')}", file=sys.stderr)
            return 1
        print(f"[MOON-AI] result:\n{ok.get('result', '')}")
        return 0

    elif args.cmd == "build":
        raise SystemExit(_cmd_build(args))
    elif args.cmd == "agents":
        from app.agent_factory.cli import run as _agents_run

        argv = [args.agents_cmd]
        if getattr(args, "root", None):
            argv += ["--root", args.root]
        if getattr(args, "db", None):
            argv += ["--db", args.db]
        if args.agents_cmd == "list":
            if getattr(args, "status", None):
                argv += ["--status", args.status]
            if getattr(args, "json", False):
                argv += ["--json"]
        elif args.agents_cmd == "gc":
            argv += ["--older-than", str(args.older_than)]
            if getattr(args, "apply", False):
                argv += ["--apply"]
            if getattr(args, "include_quarantine", False):
                argv += ["--include-quarantine"]
        return _agents_run(argv)

    else:
        # No subcommand -> the terminal REPL is the documented default
        # (`python -m moon` == `moon`), matching README and moon_terminal.
        from app.terminal.repl import main as _repl_main
        _repl_main()
        return 0


if __name__ == "__main__":
    # Propagate the command's return code so scripts/CI can detect failures.
    raise SystemExit(main())
