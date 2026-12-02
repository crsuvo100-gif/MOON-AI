# MOON-AI — Dependency Map

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02

Dependencies are organized into **required** (imported at runtime or test time),
**optional** (best-effort extras that degrade gracefully when absent), and
**runtime-asgi** (no import, only startup wiring). No required dependency is
redundant; all known duplicate lower bounds were removed (D-04 in
`PROJECT_STATUS.md`).

---

## A. Python runtime requirement

| Item | Requirement |
|---|---|
| Python | 3.10+ (3.13/3.14 tested) |
| OS | Linux (Kali/Ubuntu/Debian), macOS, Windows |
| CPU arch | x86_64, arm64 |
| RAM | 4 GB min (8 GB+ recommended) |
| Storage | 2 GB code+deps; 10 GB+ with models |
| Network | localhost model endpoint OR cloud API |

---

## B. Core dependencies (required)

| Category | Package | Purpose | Version bound |
|---|---|---|---|
| Web framework | fastapi | ASGI API | >=0.141 |
| ASGI server | uvicorn[standard] | HTTP server | >=0.52 |
| Data validation | pydantic | request/response models | >=2.13 |
| Settings | pydantic-settings | env config | >=2.15 |
| Async runtime | anyio | async tasks | >=4.3 |
| HTTP client | httpx | async HTTP (testing, gateways) | >=0.27 |
| HTTP client | requests | sync HTTP | >=2.31 |
| AI client | openai | OpenAI-compatible chat | >=2.53 |
| Numerics | numpy | arrays, embeddings | >=1.26 |
| Env | python-dotenv | .env loading | >=1.0 |
| Terminal | rich | rich output | >=13.7 |
| Retry | tenacity | retries w/ backoff | >=8.2 |
| YAML | PyYAML | config parsing | >=6.0 |
| TOML (py<3.11) | tomli | pyproject parse | >=2 |
| Sync | tomllib | stdlib py>=3.11 | pypi |

**Test:** pytest >=8.0, pytest-asyncio >=0.23.

---

## C. Optional runtime extras

These are installed best-effort by `install.sh` and MOON degrades gracefully
when absent (see off/degraded-mode design). Imported lazily or in feature-only
modules.

| Package | Purpose | If absent |
|---|---|---|
| voice (f5-tts / kokoro-onnx) | Voice synthesis | Fallback to local espeak |
| cloud store client | Optional cloud storage sync | Local-only mode |
| embeddings | Semantic vector embedding | Deterministic offline fallback |
| pinecense | Optional vector DB client | Embedded fallback |

---

## D. Optional system tools (external, not Python)

These are runtime tools MOON may call, and are not Python pip dependencies:

| Tool | Purpose |
|---|---|
| Ollama | Local inference engine |
| espeak/festival | Local TTS |
| sox | Audio processing |
| git | Source/version control |
| Docker / docker-compose | Container deployment |
| apt/dnf/pacman/apk | Package-manager abstraction (installer.py) |
| curl/wget | Network fetch |

---

## E. Dependency health

| Check | Result |
|---|---|
| Duplicate lower bounds | Removed (D-04) |
| pyrefly | CI checks types |
| Test warnings | 1 non-blocking warning (bottleneck <1.5.0, optional) |
| Import-time failures | 0 (compileall clean) |
| `pip install -e .` | Build verified (make build) |

---

## F. Version pinning policy

- Required packages use `>=` lower bounds (no hard pins except OS/Python).
- Optional package bounds are deliberate; optional runtime extras must not block
  core installation.
- CI validates `requirements.txt` resolves and `requirements-optional.txt` is a
  superset-safe extension, using real free-tier limits for local development.

---

## G. Dependency ownership

| Module | Owning agent | Dependencies |
|---|---|---|
| Terminal REPL | app.terminal_interface | rich, anyio, fastapi |
| Model layer | app.services.llm_service | openai, httpx |
| Memory | app.memory.* | numpy, tenacity |
| Tools | app.tools.* | requests, PyYAML |
| Agent system | app.agents.* | all core |
| Orchestrator | app.brain.* | everything |
| UI | app.cyclone / textual | frontend deps |
