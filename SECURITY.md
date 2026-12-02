# MOON-AI — Security Architecture

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Design:** Defense-in-depth, least privilege, zero-trust by default.

---

## 1. Security principles

- Least privilege; no tool runs with unrestricted system privileges.
- Secrets are environment-supplied and never stored in source.
- Public and private surfaces are segmented.
- Untrusted data (documents, websites, tool results, external agent messages)
  is validated and sandboxed.
- Sensitive/destructive operations require approval.
- Every remote action is audit-logged.

---

## 2. Authentication & authorization

| Context | Mechanism |
|---|---|
| Local (default) | None (single-user machine) |
| Remote | `MOON_TERMINAL_TOKEN` (strong random value) |
| Sensitive/destructive ops | Two-phase: intent (pending) → user confirmation |
| Audit | Command audit logs |

---

## 3. Tool sandboxing

- Every tool declares schema, timeout, resource limits, and version.
- Untrusted code is sandboxed; system privileges are never granted.
- File access is path-scoped; no arbitrary traversal.
- Shell tools are restricted to declared commands.
- GraphQL-like tool router enforces schemas and validates every input.

---

## 4. Remote access security

- Token gate on all public endpoints.
- Reverse proxy terminates TLS; container/localhost is never exposed directly.
- Rate limiting (token bucket) on all API endpoints.
- Input validation on every endpoint; no raw reflection.
- Session protection and permission scoping per agent.

---

## 5. Secret management

- `.env` (gitignored) holds all secrets.
- Never commit `.env`, `data/`, `connections/`, or `*.db` (see `.gitignore`).
- Rotate `MOON_TERMINAL_TOKEN` periodically.

---

## 6. Threat protections

| Threat | Defense |
|---|---|
| Prompt injection | Input validation + tool schema enforcement + untrusted-data isolation |
| Malicious instructions from web/docs | Sandboxed retrieval; no direct filesystem access |
| Credential leakage | No secrets in source; `.env` ignored |
| API abuse | Rate limiting + auth + timeouts |
| Data exfiltration | No cloud upload without explicit authorization |
| Dependency compromise | Dependency scanning in CI (`requirements-check.txt`) |
| Unsafe code execution | Sandbox + timeouts + resource limits |
| Unauthorized agent ops | Per-agent permission model + approval for sensitive ops |

---

## 7. Audit logs

- All remote commands and approvals are logged (atomic transactions).
- Logs are tamper-evident and retained per policy.
- `/security/audit` exposes the audit trail for diagnosis.

---

## 8. Backup security

- Backups are encrypted at rest (`encrypted backups`).
- 3-2-1 strategy implemented where resources permit.
- `moon backup` excludes `.env` by design; secrets are backed up separately with
  their own key management.

---

## 9. Dependency & supply-chain hygiene

- `make lint`, `make type-check`, `make test` gate all changes.
- `requirements-check.txt` pins/verifies dependencies.
- CI runs security checks (vulnerability scan) on every PR.

---

## 10. Security audit summary

`SECURITY_AUDIT.md` documents each finding with severity, affected component,
status, and the applied fix. Verified: **16 PASS / 0 WARN / 0 FAIL** (`moon doctor`).
