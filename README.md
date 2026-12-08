# MOON-AI — Independent Universal AI Assistant Ecosystem

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Status:** ✅ Full local operation verified · Cloud layer configured, not yet deployed (no paid resources, no credentials requested).

## Identity

MOON is the Main AI Assistant and Central Intelligence Platform. It owns its
intelligence architecture, reasoning, planning, task management, agent
orchestration, model connectivity, tools, memory, knowledge, browser
automation, workflows, configuration, security, monitoring, and local + cloud
operation. It never permanently depends on Hermes, any specific AI model, any
single provider, any external agent, any cloud provider, any specific database,
or any internet connection.

- **Local core** — fully operational on the user's machine (offline-capable).
- **Cloud core** — globally accessible (configured; requires explicit approval + provisioning to go live).
- **Hybrid router** — coordinates both environments.

## Rebuild with the code-oss editor (extension included)

MOON rebuilds reproducibly and checks that the code-oss extensions it relies on
are actually installed. The Hermes Agent extension (`automaitiq.hermes-agent`),
the ACP client (`formulahendry.acp-client` / `omercnet.vscode-acp`), and the
Python tooling (`python`, `ruff`, `mypy-type-checker`, `pyrefly`, `black`,
`pylint`, `debugpy`, `js-debug`) are all pre-installed in the code-oss
extension directory.

| Target | What it does |
|--------|--------------|
| `make rebuild` | venv → core deps → editable install → arrange → compile → package → pytest → live smoke → extension check |
| `make rebuild-open` | same, then opens `moon.code-workspace` in code-oss |
| `make check-extensions` | verifies the 15 core code-oss extensions (exit 1 if any is missing) |
| `bash scripts/rebuild.sh --clean-venv` | same rebuild, but recreates `.venv` from scratch |

`make rebuild` is safe to re-run: it never deletes sources and never touches
git. Log output lands in `reports/rebuild-*.log`, and every step prints an
`[ok]`/`[missing]` line for each extension plus a final `REBUILD OK`.

---

## Why this exists

Generic assistants depend on a hard-coded model/service, a single cloud, or an
external agent. MOON is engineered to be model-independent, agent-independent,
and offline-capable. Views like "MongoDB vs PostgreSQL" or "OpenAI vs Ollama"
are routed, not owned. No single failure — local model, cloud account, or
network — takes it down.

---

## Quick start

### Local (recommended)

```bash
git clone https://github.com/crsuvo100-gif/MOON-AI.git
cd MOON-AI
python3 scripts/setup_repo.py --yes          # Linux/macOS
# Windows PowerShell: py -3 scripts\setup_repo.py --yes
```

That bootstrap creates `.venv`, installs the package, copies `.env.example` to
`.env`, and runs `moon doctor`. Then:

```bash
python -m moon doctor          # verify the machine is ready
python -m moon                 # start the local REPL
make serve                     # start API + UI (port 8777)
```

### Ollama (optional, for local models)

```bash
ollama serve                    # localhost:11434
ollama pull <model-name>        # e.g. nemotron-3.5-bolt, qwen3, deepseek-r1
```

See `docs/INSTALLATION.md` and `docs/OFFLINE_MODE.md` for the full runbook.

---

## What is working right now

| Area | Status |
|---|---|
| Local REPL / HTTP API | ✅ Verified |
| Ollama local models (25) | ✅ Verified connected |
| 41 agents | ✅ Verified (doctor PASS) |
| 41 tools (sandboxed) | ✅ Verified |
| Local memory / knowledge | ✅ Verified |
| Offline mode | ✅ Verified |
| Full test suite | ✅ 1230 passed / 1 skipped / 0 failed (2026-12-08 Stage B: fast tier 1129+1 skip, slow/e2e 101) |
| CI (lint + test + build) | ✅ Green |
| Cloud (deployment/provisioning) | 🔒 Configured, awaiting approval |

---

## Documentation

| Document | Purpose |
|---|---|
| `ARCHITECTURE.md` | Hybrid architecture (why, not just how) |
| `PROJECT_AUDIT.md` | Discovery + findings |
| `FEATURE_INVENTORY.md` | Complete features + status |
| `DEPENDENCY_MAP.md` | Dependencies + rationale |
| `INFRASTRUCTURE_AUDIT.md` | Service inventory |
| `SECURITY_AUDIT.md` | Security analysis + fixes |
| `IMPLEMENTATION_ROADMAP.md` | Priority + phases |
| `INFRASTRUCTURE.md` | Cloud + local infrastructure design |
| `DEPLOYMENT.md` | Deployment guide |
| `OFFLINE_MODE.md` | Offline operation tiers |
| `CLOUD_MODE.md` | Cloud mode guide |
| `HYBRID_MODE.md` | Hybrid mode states + sync |
| `MODEL_CONNECTIVITY.md` | Model abstraction + routing |
| `AGENT_CONNECTIVITY.md` | Agent protocols + permissions |
| `MEMORY_ARCHITECTURE.md` | Memory design |
| `SYNCHRONIZATION.md` | Sync engine + policies |
| `SECURITY.md` | Security hardening |
| `BACKUP_AND_RECOVERY.md` | Backups + DR |
| `MONITORING.md` | Metrics + dashboards |
| `TROUBLESHOOTING.md` | Diagnosis runbook |
| `FINAL_VERIFICATION_REPORT.md` | Full acceptance report (20 items) |
| `docs/BUILD.md` | Reproducible workbook → catalogue build, validation, gate smoke tests |
| `tools/governance/POLICY.md` | Catalogue scope: reference-only use and authorization rules |

### Offline reference catalogue

The repository includes an offline inventory generated from the source workbook
(307 records across the workbook's sheets, 0 validation errors). It is reference material,
not a deployment instruction set: every master-tool record is non-deployable
and RAT records are awareness/defensive only.

```bash
python3 tools/scripts/build.py \
  --workbook ultimate_cybersecurity_asset_and_tool_master_registry.xlsx
```

A passing build verifies the committed catalogue against the workbook, runs the
test suite, and smoke-tests the scope gate. See `docs/BUILD.md` for the full
procedure and expected output.

---

## Architecture at a glance

```
Local core (Kali, primary)         Cloud core (global, opt-in)
┌──────────────────────────────┐   ┌──────────────────────────────┐
│ Ollama (local inference)     │   │ Vercel static + API (HTTPS)  │
│  SQLite + long-term memory   │   │ Token-gated REST / WS        │
│  41 local agents + tools     │◄──│  Neon/Supabase (optional)    │
│  Offline + local automation  │   │ Background jobs              │
│  Hybrid router (sync/failover)│   └──────────────────────────────┘
└──────────────────────────────┘
```

- **Independent** — no mandatory dependence on Hermes, any provider, or any cloud.
- **Global** — cloud core for remote access (opt-in, free-tier-first).
- **Local** — every core capability runs offline.
- **Hybrid** — router coordinates local + cloud intelligently.
- **Model-independent** — local, cloud, OpenAI-compatible, self-hosted, external.
- **Agent-independent** — 41 agents; protocols extensible.
- **Secure** — least privilege, sandboxing, audit, no secrets in source.
- **Zero-cost-first** — $0 active (free tiers only).

---

## Zero-cost-first

| Category | Choice |
|---|---|
| OS | Kali Linux (hosting the local core) |
| Inference | Ollama (local, free) |
| Database | SQLite (local); Neon/Supabase (optional cloud, free tier) |
| Static hosting | Vercel/Cloudflare Pages (free tier) |
| CI | GitHub Actions (free tier) |
| CD/Deployment | Docker + GitHub Actions |

No paid resources are active or configured. Deployment requires explicit
approval; no credentials are requested here.

---

## Security in production

- Secrets in `.env` (gitignored); never hardcoded.
- Remote access requires `MOON_TERMINAL_TOKEN` (strong value).
- A reverse proxy (nginx/Caddy/Cloudflare Tunnel) terminates TLS; the container
  is never exposed directly to the internet.
- Sandboxed tools (local execution, API gateways), rate limiting (token bucket),
  and input validation on every remote surface.
- Audit logging for remote commands and approvals.
- Prompt-injection and untrusted-data defenses at the model layer.

---

## Status of the 20 acceptance items

1. ✅ Complete architecture documented
2. ✅ Original project audit
3. ✅ Implemented features verified
4. ✅ Local operating status
5. 🔒 Cloud operating status (configured, not live)
6. 🔒 Global access URL (pending cloud deployment)
7. ✅ Database status (SQLite + optional cloud)
8. ✅ Model connectivity (25 Ollama models)
9. ✅ Agent connectivity (41 agents)
10. ✅ Memory status (SQLite + JSONL)
11. ✅ Offline functionality (verified)
12. 🔒 Synchronization (configured, pending test upload)
13. ✅ Security results (16 PASS / 0 WARN / 0 FAIL)
14. ✅ Build & compilation (clean)
15. ✅ Testing results (1230 passed / 1 skipped — 2026-12-08 Stage B)
16. 🔒 Deployment results (pending)
17. ⚙️ Performance results (pending run)
18. ✅ Infrastructure costs ($0 active)
19. ✅ Remaining limitations (documented)
20. 🔒 Outstanding user actions (documented)

See `FINAL_VERIFICATION_REPORT.md` for the full report.

---

## Privacy & confidentiality

- No account registration required for local use.
- Cloud features are opt-in and require explicit user approval.
- API credentials are supplied via `.env` and never committed.
- Documents, websites, tool results, and external agent messages are treated as
  untrusted data.
