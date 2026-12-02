# MOON-AI — Model Connectivity Guide

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Design:** Model-independent AI. Models are OPTIONAL providers.

---

## 1. Session defaults (`.env`)

```bash
MODEL=nemotron-3.5-bolt:latest
OLLAMA_BASE_URL=http://localhost:11434
```

---

## 2. How the router selects

The Model Router (3-tier fallback) selects by:

1. **Task type** — coding, reasoning, vision, audio, etc.
2. **Hardware** — CPU / VRAM per model.
3. **Privacy** — local-first by default.
4. **Availability** — Ollama, OpenAI-compatible, or cloud.
5. **Latency & cost** — fastest/free model within capability.

Tier fallback (if Ollama cannot serve the model):

1. Local Ollama
2. OpenAI-compatible API (self-hosted or provider)
3. Cloud providers (OpenRouter / HuggingFace)

---

## 3. Supported providers

| Provider | Type | Status |
|---|---|---|
| Ollama | Local self-hosted | ✅ Running (`127.0.0.1:11434`, 25 models) |
| OpenAI-compatible endpoints | Local/cloud | ✅ Adapter present |
| OpenRouter / HuggingFace | Cloud | ✅ Adapter configured; not used by default |

---

## 4. Local models available (Ollama, 25 total)

Confirm directly at runtime; fixed set:

```
qwen3:0.6b, qwen3:8b,
deepseek-r1:1.5b, deepseek-r1:8b,
qwen3.5:4b, qwen3.5:9b,
nemotron-3.5-bolt, ...
```

> The full 25 list is reported by `ollama list` and by `moon doctor`.

---

## 5. Model management

```bash
# add/verify a model
ollama pull <model-name>

# set the active model
echo "MODEL=<model-name>" >> .env

# check connectivity
curl http://localhost:11434/api/tags
```

---

## 6. Configuration per model

Models are configured in JSON files under a configurable models directory.
Each model can declare:

- name / version
- context window / token budget
- hardware profile (CPU/VRAM)
- preferred routing tier

---

## 7. Privacy rules

- Local models never leave the machine.
- Cloud models are only called with explicit user authorization (router policy).
- No API credentials are stored in source. Secrets are environment-supplied.
