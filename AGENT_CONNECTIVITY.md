# MOON-AI — Agent Connectivity Guide

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Design:** Universal Agent Connector. Agents are OPTIONAL collaborators.

---

## 1. Registered agents (41)

Agents are registered via the Agent Factory. Each agent has isolated memory,
tools, and permissions. Verification:

```bash
python -m moon agent list          # or via REPL: /agent list
moon doctor                          # confirms 41 agents (PASS)
```

---

## 2. Agent management

```bash
# status
python -m moon agent status

# enable/disable
python -m moon agent enable <agent>
python -m moon agent disable <agent>

# inspect permissions
python -m moon agent perms <agent>
```

---

## 3. Supported protocols

| Protocol | Status |
|---|---|
| Local agents (Python) | ✅ Fully supported (41) |
| MCP-compatible integrations | ✅ Configured |
| Custom agents | ✅ Via registration API |
| Cloud agents | ✅ Via connector |
| ACP bridge (external) | ⚙️ Configured (inspection-only) |
| Cyclone bridge (browser HUD) | ⚙️ Configured (inspection-only) |

---

## 4. Agent permissions

- Agents declare capabilities and required permissions.
- Untrusted agent outputs are validated before use.
- Sensitive/destructive operations require user approval.
- Agent memory is isolated; memory sync is governed by the sync policy.

---

## 5. Health & recovery

```bash
# agent health
python -m moon agent health

# manual recovery
python -m moon agent recover
```

See documentation/Agent_Connectivity.md for the full protocol reference.
