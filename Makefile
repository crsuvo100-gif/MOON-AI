# MOON-AI Build — professionally reconfigured (additive; original header kept).
# ---------------------------------------------------------------------------
# Every original target/recipe below is preserved. New targets are additions.
#
# Recommended build sequence (also driven by `make agents`, one role at a time):
#   make install   -> tools + core/optional deps + editable install + editor tooling
#   make build     -> build and install the project package
#   make arrange   -> ensure the full project file/folder layout exists
#   make compile   -> byte-compile every Python source in the project
#   make verify    -> end-to-end live smoke verification (post-build, pre-serve)
#   make serve     -> launch the project (interactive terminal REPL)
#
# Shortcuts:
#   make agents        run all agent roles one by one (build/edit/rum/run/verify)
#   make pipeline      install -> build -> arrange -> compile -> verify-full
#   make release       pipeline -> serve
# ---------------------------------------------------------------------------
PY := env -u PYTHONPATH .venv/bin/python
CODE ?= code-oss
EXT_DIR := $(HOME)/.vscode-oss/extensions
RECOMMENDED_EXTENSIONS := ms-python.python ms-python.vscode-pylance \
  charliermarsh.ruff ms-python.black-formatter ms-python.mypy-type-checker \
  ms-python.debugpy ms-toolsai.jupyter github.copilot github.copilot-chat \
  eamodio.gitlens musistudio.claude-code automaitiq.hermes-agent \
  github.vscode-pull-request-github formulahendry.acp-client \
  omercnet.vscode-acp rangav.vscode-thunder-client tamastro.pylance-extended

.PHONY: help run test build serve clean install install-optional verify live \
        bootstrap editor-tools install-ollama arrange compile tree \
        agents agent-build agent-edit agent-rum agent-run agent-verify \
        editor-open verify-full pipeline release serve-web \
        rebuild rebuild-open check-extensions graph graph-fresh \
        catalogue catalogue-write voice voice-install voice-test

help:
	@echo "MOON-AI targets (original): run test build serve clean install install-optional verify live"
	@echo "MOON-AI targets (added):    bootstrap editor-tools install-ollama arrange compile tree agents agent-build agent-edit agent-rum agent-run agent-verify verify-full pipeline release serve-web"
	@echo "MOON-AI rebuild targets:    rebuild | rebuild-open | check-extensions"
	@echo "MOON-AI graphify targets:   graph | graph-fresh"
	@echo "MOON-AI catalogue targets:  catalogue | catalogue-write"
	@echo "MOON-AI voice targets:     voice | voice-install | voice-test"
	@echo "Rebuild sequence: make rebuild   (venv -> deps -> editable install -> arrange -> compile -> package -> pytest -> live smoke -> code-oss extension check)"
	@echo "Build sequence: make install -> make build -> make arrange -> make compile -> make verify -> make serve"
	@echo "Catalogue sequence: make catalogue  (workbook -> validate -> rebuild -> tests -> scope gate)"
	@echo "All agents, one by one: make agents     |   Everything: make release"

# --- bootstrap --------------------------------------------------------------
# Create the project virtualenv if it is missing. Never touches an existing one.
bootstrap:
	@if [ ! -x .venv/bin/python ]; then echo "[setup] creating .venv"; python3 -m venv .venv; fi
	$(PY) -m pip --version

# --- run (original) ----------------------------------------------------------
run:
	$(PY) main.py run

# --- test (original) ---------------------------------------------------------
# Fast tier, then slow/e2e one file per pytest process: the combined slice
# (~102 tests) accumulates memory and is OOM-killed around test 92 in
# 3.7 GB sandboxes, so each file runs with a fresh interpreter.
test:
	$(PY) -m pytest tests -q
	@$(PY) scripts/run_slow_e2e.py

# Coverage gate (RC-02): fast tier, fail below 50% on app/. Measured 51.24%.
test-coverage:
	$(PY) -m pytest tests -q --cov=app --cov-fail-under=50

# --- build (original) --------------------------------------------------------
build:
	$(PY) -m pip uninstall -y moon-ai-agent 2>/dev/null || true
	$(PY) -m pip install . --no-deps --force-reinstall

# Serve the Neural Brain Command Center (web/API + WebSocket) on :8777.
# This is the same launch path the shipped systemd unit uses:
#   uvicorn app.terminal_interface:app --host 127.0.0.1 --port 8777
# (The interactive REPL is `make terminal` / `python -m moon terminal`.)
serve:
	$(PY) main.py terminal

# Optional web/API serve path (additive; does not change `serve`).
serve-web:
	$(PY) -m uvicorn app.terminal_interface:app --host 127.0.0.1 --port 8777

clean:
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache .mypy_cache .venv

# --- install (original core steps preserved, tooling added) -----------------
# Core runtime dependencies only — required and must always succeed.
install: bootstrap
	$(PY) -m pip install -r requirements.txt
	$(PY) -m pip install -e .
	@echo "[install] core runtime installed"
	@$(MAKE) --no-print-directory editor-tools

# Recommended code-editor / developer tooling. Best-effort: a missing network
# or a missing VS Code CLI cannot break the core install.
editor-tools:
	-$(PY) -m pip install --upgrade pip wheel setuptools
	-$(PY) -m pip install ruff mypy black pylint
	@if command -v $(CODE) >/dev/null 2>&1; then \
	  for ext in $(RECOMMENDED_EXTENSIONS); do \
	    if find "$(EXT_DIR)" -maxdepth 1 -type d -name "$$ext-*" 2>/dev/null | grep -q .; then \
	      echo "[editor-tools] present: $$ext"; \
	    else \
	      echo "[editor-tools] installing: $$ext"; \
	      timeout -k 2 10 $(CODE) --no-sandbox --disable-gpu --enable-unsafe-swiftshader \
	        --disable-updates --install-extension "$$ext" --force >/dev/null 2>&1 \
	        || echo "[editor-tools] WARN: $$ext unavailable (offline/marketplace)"; \
	    fi; \
	  done; \
	else echo "[editor] VS Code CLI not found; skipped extension install"; fi

# Optional heavyweight extras (voice cloning / torch / telegram / browser).
# Best-effort: MOON degrades gracefully when these are absent.
install-optional:
	-$(PY) -m pip install -r requirements-optional.txt

# Local model runtime. Kept separate so `make install` never needs sudo.
install-ollama:
	-$(PY) scripts/install_ollama.py

# --- arrange ----------------------------------------------------------------
# Ensure every expected project folder exists. Additive only: creates missing
# folders and .gitkeep markers; never moves, renames or deletes existing files.
arrange:
	@mkdir -p app/agents/professional app/agents/advanced app/agents/specialist \
	  app/brain/advanced app/context/advanced app/memory/advanced \
	  app/skills/advanced app/config app/data app/logs \
	  agent moon scripts tools tests docs reports verify \
	  web apps plugins deploy terminal skills voices tasks connections
	@for d in app/data app/logs reports verify connections plugins/generated; do \
	  if [ -d "$$d" ] && [ ! -e "$$d/.gitkeep" ]; then touch "$$d/.gitkeep"; fi; \
	done
	@echo "[arrange] project folder layout verified (nothing removed)"
	@$(MAKE) --no-print-directory tree

tree:
	@echo "--- MOON-AI top-level layout ---"
	@find . -maxdepth 1 -mindepth 1 \
	  ! -name .git ! -name .venv ! -name build ! -name '__pycache__' \
	  ! -name '*.egg-info' | sort

# --- compile ----------------------------------------------------------------
# Full-project byte compilation. Excludes virtualenv, build output and .git.
compile: arrange
	@echo "[compile] byte-compiling all project Python sources"
	$(PY) -m compileall -q -f -x '(\.venv|/build/|/\.git/|/\.pytest_cache/)' .
	@echo "[compile] OK"

# --- graphify (code graph) --------------------------------------------------
# Keep graphify-out/graph.json current for the Graphify MCP server.
# graph: rebuild only when sources are newer than the graph (fast no-op otherwise).
# graph-fresh: force a full AST re-extract and rebuild communities (no LLM).
graph:
	@bash scripts/graphify-ensure.sh

graph-fresh:
	@bash scripts/graphify-ensure.sh --force

# --- verify (original preserved) --------------------------------------------
verify:
	$(PY) scripts/live_smoke_pipeline.py

live:
	$(PY) scripts/live_smoke_pipeline.py

# Deeper verification: compile + full pytest suite + live smoke pipeline.
verify-full: compile
	$(PY) -m pytest tests -q
	$(PY) scripts/live_smoke_pipeline.py

# --- agents: every role, one by one -----------------------------------------
# The named roles map to real stages: build / edit(arrange) / rum(run,compile)
# / run(test+verify) / verify. `make agents` executes them strictly in order.
agents:
	$(PY) scripts/moon_agents.py

agent-build: install
	@$(MAKE) --no-print-directory build
	@$(MAKE) --no-print-directory editor-open

agent-edit:
	$(MAKE) arrange

agent-rum:
	$(MAKE) compile

agent-run:
	$(MAKE) test

agent-verify:
	$(MAKE) verify

# Open the consolidated project in the code editor (headless-safe via Xvfb).
editor-open:
	@if [ -z "$$DISPLAY" ]; then \
	  if ! pgrep -x Xvfb >/dev/null 2>&1; then \
	    Xvfb :99 -screen 0 1280x1024x24 >/dev/null 2>&1 & \
	  fi; \
	  export DISPLAY=:99; \
	fi; \
	$(CODE) "$(CURDIR)/moon.code-workspace" --no-sandbox --disable-gpu --enable-unsafe-swiftshader >/dev/null 2>&1 & \
	echo "[editor] opened $(CURDIR)/moon.code-workspace in code editor"

# --- rebuild (code-oss integration) ------------------------------------------
# Full reproducible rebuild: venv -> core deps -> editable install -> arrange ->
# compile -> package build -> pytest -> live smoke -> code-oss extension check.
# Safe to re-run: never deletes sources and never touches git.
rebuild:
	bash scripts/rebuild.sh

# Same rebuild, then open moon.code-workspace in code-oss.
rebuild-open:
	bash scripts/rebuild.sh --open

# Verify the extensions already installed in code-oss are all present.
check-extensions:
	bash scripts/rebuild.sh --check-extensions

# --- database backups and restore drills (R-02) -------------------------------
# Copies are made with the SQLite online-backup API, so a running server is
# fine. These targets never modify a live database.
db-backup:
	.venv/bin/python scripts/db_backup.py backup

db-verify:
	.venv/bin/python scripts/db_backup.py verify

db-drill:
	.venv/bin/python scripts/db_restore_drill.py

CATALOGUE_WORKBOOK ?= ultimate_cybersecurity_asset_and_tool_master_registry.xlsx

# --- workbook -> catalogue (reproducibility gate) ----------------------------
# Regenerates the catalogues from the workbook, compares them to the committed
# copies, runs the full test and scope gates. Fails on any drift.
catalogue:
	$(PY) tools/scripts/build.py --workbook $(CATALOGUE_WORKBOOK)

# Applies workbook edits to the committed catalogues. Re-run `make catalogue`
# afterwards; it must report 0 problems before committing.
catalogue-write:
	$(PY) tools/scripts/build.py --workbook $(CATALOGUE_WORKBOOK) --write

# --- ordered end-to-end pipeline --------------------------------------------
pipeline:
	$(MAKE) install
	$(MAKE) build
	$(MAKE) arrange
	$(MAKE) compile
	$(MAKE) verify-full

release: pipeline
	$(MAKE) serve

# --- voice (optional; espeak-ng + sox, vosk STT optional) --------------------
voice:
	@PYTHONPATH=. $(PY) scripts/voice_loop.py

voice-install:
	@if command -v espeak-ng >/dev/null 2>&1 || command -v espeak >/dev/null 2>&1; then \
		echo "voice deps present (espeak-ng/espeak), sox"; \
	else \
		sudo apt-get update && sudo apt-get install -y espeak-ng sox; \
	fi

voice-test:
	@PYTHONPATH=. $(PY) scripts/voice_loop.py --text "MOON voice test." --no-play
