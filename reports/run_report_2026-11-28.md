# MOON V13.0 — Run Report (2026-11-28)

## Status: RUNNING

| Service | Endpoint | Result |
|---|---|---|
| MOON-AI control plane | `http://127.0.0.1:8777/api/interface/version` | `200` `{"name":"MOON","version":"0.1.0","app":"MOON-AI"}` |
| MOON-AI agents | `http://127.0.0.1:8777/api/terminal/agents` | `200`, 296 agents |
| MOON HUD | `http://127.0.0.1:8777/hud` | `200`, "MOON-AI — NEURAL CORE" |
| Ollama | `http://127.0.0.1:11434/api/version` | `200` `{"version":"0.40.12"}` |
| hermes-gateway | `http://127.0.0.1:8644/health` | `200` `{"status":"ok","platform":"webhook"}` |

User units: `moon-terminal.service` active, `moon-watchdog.service` active, `moon-hud.service` active, `hermes-gateway.service` active.

## What was wrong and fixed

The control plane was down because three user systemd units still pointed at the removed directory `/home/meow/Projects/MOON`. The live, merged repo is `/home/meow/Projects/MOON-AI` (current HEAD `7e8a8f2`).

Patched units:

- `~/.config/systemd/user/moon-terminal.service` — `WorkingDirectory` and `ExecStart` → `/home/meow/Projects/MOON-AI`
- `~/.config/systemd/user/moon-watchdog.service` — `WorkingDirectory` and `ExecStart` → `/home/meow/Projects/MOON-AI`
- `~/.config/systemd/user/moon-hud.service` — `WorkingDirectory` and `ExecStart` → `/home/meow/Projects/MOON-AI` (the old `/home/meow/MOON-AI/scripts/open_hud.py` symlink was broken)

Then: `systemctl --user daemon-reload`, `reset-failed`, `restart moon-terminal.service moon-watchdog.service moon-hud.service`.

## Acceptance gates

- `make build` — exit 0 (`moon_ai_agent-0.1.0-py3-none-any.whl`), restored missing `.venv/bin/moon` and `.venv/bin/moon-terminal` console scripts
- `make live` — 21/21 checks passed
- `make test` — all tests reached 100% with no failure markers in output; the run was cut off by the 600 s command cap before pytest printed its final summary line (historical baseline: 1010 passed, 3 skipped)

## Notes

- `moon-monitor.service` remains `activating (auto-restart)`: it is a one-shot health script under `Restart=always`, so it exits 0 and is relaunched every few seconds. Non-blocking.
- Backup unit files under `~/.config/systemd/user/backup-preinstall/` and `backup-orphan/` retain the old paths intentionally; they are not active units.
