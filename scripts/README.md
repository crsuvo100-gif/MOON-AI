# scripts/

Utility & maintenance scripts for MOON-AI:

- **setup_repo.py** — cross-platform fresh-machine bootstrap (Linux/macOS/Windows): clone if needed, create `.venv`, install the package, safely seed `.env`, run `moon doctor`.
- **install.sh** — legacy Linux/macOS one-command installer (superseded by `setup_repo.py` for new machines).
- **deploy.sh** — one-click deployment
- **setup-cybersecurity-mode.sh** — enables cybersecurity-focused settings
- **uninstall_moon.py** — safe uninstaller
- **.scan_imports.py** — dependency scanner
- **example.py**, **script.py** — usage examples
- **gen_model_registry.py** — model registry generator
- **generate_program_inventory.py** — writes the full class/function map to `reports/moon_ai_function_inventory.json` and `docs/PROGRAM_REFERENCE.md`

Each script is self-contained and documented inline.
