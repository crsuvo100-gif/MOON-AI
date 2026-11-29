# 🔍 PROJECT DISCOVERY REPORT — MOON-AI-AGENT

> **Historical document.** Paths and metrics below are from an older checkout.
> Authoritative current facts are in `PROJECT_STATUS.md` and `TEST_REPORT.md`.

**Generated:** 2026-10-27 02:05 (local) | **Project root:** /home/meow/Projects/MOON
**Safety backup:** /home/meow/backup-20261027-020400.tar.gz (3.2G)

┌──────────────────────────────────────────────────────────────────────────────┐
│ 🔍 PROJECT DISCOVERY REPORT                                                │
├──────────────────────────────────────────────────────────────────────────────┤
│ Primary Stack : Python (FastAPI)                                           │
│ Framework(s)  : FastAPI (app/api/interface.py + main.py)                   │
│ Language(s)   : Python (342 .py in app/, 46,612 total incl. .venv)         │
│ Package Manager : pip (requirements.txt + pyproject.toml setuptools)      │
│ Build Tool    : setuptools/pip (pyproject.toml, Makefile, Dockerfile)      │
│ Test Framework : pytest (Makefile `python -m pytest tests -q`)             │
│ Lint/Type     : ruff, mypy, pyrefly (all config present)                   │
│ Project Type  : Single (not monorepo)                                      │
│ Entry Point(s): main.py (pkg entry: moon/__main__.py)                      │
│ Config Files  : pyproject.toml, requirements.txt, requirements-optional.txt│
│                 .env.example, .env, Makefile, Dockerfile, docker-compose.yml│
│                 .gitignore, CHANGELOG.md, CODE_OF_CONDUCT.md, CONTRIBUTING.md│
│                 README.md, SECURITY.md, SUPPORT.md, acceptance_report.json, release_report.md │
│ Total Files   : 185,927 (incl .venv 7.1G, caches, node_modules)            │
│ Duplicates    : 0 (small-file md5 scan)                                    │
│ Temp/Backup   : .venv (7.1G), .pre_commit_checkpoint (2.4G), .mypy_cache  │
│                 (172M), .pytest_cache (220K), .ruff_cache (980K), egg-info,│
│                 .probe_system_info.py, __pycache__ (5,043 dirs), node_modules│
│ Empty Folders : regexr/, probes/, capabilities/installed, doc, data/memory,│
│                 data/knowledge, app/logs/moon_multimodal_memory, chrome-devtools-mcp│
│ Backup Location : /home/meow/backup-20261027-020400.tar.gz                   │
│ Detected Issues : .env holds secrets (gitignored OK); doc/ OLD (2020) vs    │
│                   docs/ (2025); __pycache__ scattered; caches in many dirs; │
│                   node_modules inside .pre_commit_checkpoint; debug file    │
│                   .probe_system_info.py; empty dirs regexr/probes/          │
└──────────────────────────────────────────────────────────────────────────────┘
