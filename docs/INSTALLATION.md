# MOON-AI — Installation Guide

MOON-AI is a Python-first, self-hosted autonomous AI agent. It runs on Linux,
macOS, and Windows 10+ with Python 3.10 or newer. All setup paths below use the
canonical repository:

- HTTPS: `https://github.com/crsuvo100-gif/MOON-AI.git`
- SSH: `git@github.com:crsuvo100-gif/MOON-AI.git`

Never commit `.env` or API keys. `.env.example` is safe to copy and edit locally.

---

## Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| Python | 3.10 | 3.11–3.14 |
| Git | any current release | any current release |
| RAM | 2 GB free | 4 GB+ |
| Disk | 500 MB free | 2 GB+ (more with local models) |
| Network | outbound HTTPS for install | plus model provider endpoint |
| Model backend | Ollama or OpenAI-compatible API | Ollama with `qwen3:0.6b` |

---

## Recommended: one-command bootstrap (all operating systems)

This clones the repo, creates `.venv`, installs MOON-AI in editable mode, copies
`.env.example` to `.env` only when `.env` is absent, and runs `moon doctor`.

### Linux / macOS

```bash
git clone https://github.com/crsuvo100-gif/MOON-AI.git
cd MOON-AI
python3 scripts/setup_repo.py --yes
```

### Windows (PowerShell)

```powershell
git clone https://github.com/crsuvo100-gif/MOON-AI.git
cd MOON-AI
py -3 scripts\setup_repo.py --yes
```

### Private-repo / SSH variant

```bash
git clone git@github.com:crsuvo100-gif/MOON-AI.git
cd MOON-AI
python3 scripts/setup_repo.py --yes
```

To inspect the plan before changing anything:

```bash
python3 scripts/setup_repo.py --yes --dry-run
```

Optional extras can be enabled at install time:

```bash
python3 scripts/setup_repo.py --yes --extras hf,telegram,data
# extras: hf (Hugging Face), telegram (bot), data (pandas), runtime (DB/audio/voice)
```

---

## Alternative: install directly from GitHub with pip

Use this when you do not need a source checkout:

```bash
python3 -m pip install "git+https://github.com/crsuvo100-gif/MOON-AI.git"
python3 -m moon doctor
python3 -m moon version
```

The console scripts `moon` and `moon-terminal` are installed into your Python
environment's `bin/` (Linux/macOS) or `Scripts/` (Windows) directory. Make sure
that directory is on your `PATH`.

---

## Manual editable install (development)

```bash
git clone https://github.com/crsuvo100-gif/MOON-AI.git
cd MOON-AI

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip wheel setuptools
python -m pip install -e .
cp -n .env.example .env

# Windows PowerShell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip wheel setuptools
python -m pip install -e .
Copy-Item .env.example .env -ErrorAction SilentlyContinue
```

Then verify and run:

```bash
python -m moon doctor
python -m moon version
python -m moon terminal
```

Optional HTTP API and browser HUD:

```bash
python -m uvicorn app.terminal_interface:app --host 127.0.0.1 --port 8777
# Open http://127.0.0.1:8777/ui
```

---

## Legacy shell installer (Linux / macOS only)

The bash installer remains available but the Python bootstrap above is the
cross-platform path:

```bash
./scripts/install.sh --yes
```

---

## Configuration

MOON-AI reads configuration from `.env` in the project root. After bootstrap,
edit `.env` and set only the values you need:

| Key | Default | Purpose |
|-----|---------|---------|
| `MODEL_BASE_URL` | `http://127.0.0.1:11434/v1` | OpenAI-compatible local endpoint |
| `MODEL_NAME` | `qwen3:0.6b` | model id |
| `ENABLE_AUTO_LEARNING` | `true` | learn from every interaction |
| `ENABLE_AGENT_VALIDATION` | `true` | two-phase main-brain validation |
| `GITHUB_REPO` | `https://github.com/crsuvo100-gif/MOON-AI` | connected repo for tool retrieval |

Cloud providers need credentials in `.env` (for example `OPENAI_API_KEY`,
`OPENROUTER_API_KEY`, or `HUGGINGFACE_API_KEY`). Keep them out of git.

For a local model backend:

```bash
# Install Ollama from https://ollama.com, then:
ollama pull qwen3:0.6b
```

---

## Verification from a source checkout

```bash
make test           # full pytest suite
make build          # wheel/sdist + console scripts
make verify-full    # compile + tests + 21 live smoke checks
```

---

## Troubleshooting

- **`git clone` asks for a username/password.** The repository is private or Git
  cannot reach it. Use SSH with a registered key, or ask the owner to make the
  repo public. MOON-AI itself has no login screen.
- **`python: command not found` (Windows).** Use `py -3` instead.
- **`moon: command not found`.** The environment's `bin/` or `Scripts/` folder
  is not on `PATH`, or the package was installed with a different interpreter.
  Use `python -m moon ...` to bypass the launcher.
- **`doctor` warns about the model runtime.** Install Ollama and pull a model,
  or configure a cloud endpoint in `.env`. This does not block installation.
- **Stale docs mention `setup_wizard.py` or `MOON.git`.** Those are removed or
  renamed; use `python -m moon setup` and the `MOON-AI.git` URL shown above.
