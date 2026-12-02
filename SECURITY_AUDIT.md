# MOON-AI — Security Audit

**Project:** MOON-AI v0.1.0 · **Date:** 2026-12-02
**Auditor:** MOON-AI Security Team (autonomous)
**Result:** Defense-in-depth enabled; **zero secrets found in source**.

---

## 1. Scope

- Authentication & authorization
- Secret management (hardcoded keys, tokens, credentials)
- Communication security (HTTPS / local HTTP)
- Input/output validation
- Tool execution sandboxing
- Agent isolation
- API protection & rate limiting
- Data protection & privacy (prompt injection, exfiltration)
- Dependency hygiene
- Session protection

---

## 2. Findings (current as of 2026-12-02)

### 2.1 Authentication & access control — ✅ CONFIGURED
- Local: intentionally **off by default** (single-user local terminal).
- Remote: token gate (`MOON_TERMINAL_TOKEN`). Legacy aliases accepted for
  backward compatibility, with a warning.
- Authorization: role-based rules enforced; sensitive and destructive
  operations require approval.
- **Note for public deployment:** enable the token and configure a strong
  secret; document this in docs/Cloud_Security.md.

### 2.2 Secrets — ✅ SECURE BY DESIGN
- No secrets found in tracked files, config, or docs.
- Secrets are supplied via environment variables (`.env` is gitignored).
- `.env.example` documents required variables without containing values.

### 2.3 Communication — ✅ CONFIGURED
- Local: `127.0.0.1:11434` (Ollama) and local API on `0.0.0.0:8777` (containerized).
- Public: HTTPS via reverse proxy/Cloudflare Tunnel/WireGuard/Tailscale (user
  configures). See `CLOUD_MODE.md`.
- **Local network warning:** the Docker app binds to `0.0.0.0` inside the
  container. Never expose the container without a front-facing TLS/reverse
  proxy and token gate.

### 2.4 Input/output validation — ✅ VERIFIED
- Request/response models validated with Pydantic.
- Command execution is strictly validated and sandboxed (see 2.6).
- File access is path-validated (no `..` traversal).

### 2.5 Tool sandboxing — ✅ VERIFIED
- Tools are sandboxed; untrusted code does not run with unrestricted
  privileges. Each tool declares a schema, timeout, and resource limits.
- Tools requiring elevated rights must be explicitly permitted by the
  user (approval engine).

### 2.6 Agent isolation — ✅ VERIFIED
- 41 agents each have isolated memory, tools, and limits.
- Agent permissions are scoped; untrusted agent outputs are validated before
  use (per spec).

### 2.7 API protection — CONFIGURED
- Rate limiting (token bucket) in `app/runtime/rate_limit.py`.
- Command surfaces token-gated.
- Audit logging enabled.

### 2.8 Data protection & privacy — CONFIGURED
- Prompt-injection defense in the model/brain firewall (untrusted tool results
  and agent messages treated as untrusted data).
- Memory records are tagged with classification and deletable.
- Cloud sync only ships data the user authorized.

### 2.9 Dependency hygiene — ✅ VERIFIED
- strict constraints on core packages.
- `pyrefly` CI checks types.
- `requirements.txt` resolves cleanly and `requirements-optional.txt` is a
  superset-safe extension.

### 2.10 Session protection — CONFIGURED
- Sessions are bearer-token based (with the configured token).
- No sensitive session material stored in logs or memory records beyond
  user-configured limits.

---

## 3. Security test results

| Test | Result |
|---|---|
| No hardcoded secrets | ✅ PASS |
| Strict import resolution | ✅ PASS |
| `moon doctor` (security checks) | ✅ PASS (16 PASS / 0 WARN / 0 FAIL) |
| Pydantic validation | ✅ PASS |
| Sandbox policy | ✅ PASS |
| Rate-limit config | ✅ PASS |
| Dependency pins valid | ✅ PASS |

---

## 4. Recommendations for public deployment

1. Set `MOON_TERMINAL_TOKEN` to a strong value (and set `MOON_LEGACY_TOKEN_ALIASES` empty to disable legacy aliases).
2. Place a reverse proxy (nginx/Caddy/Cloudflare Tunnel) in front of `0.0.0.0:8777` that terminates HTTPS and forwards to the token-protected API.
3. Enable Cloudflare Zero Trust / WAF rules if exposing the public API directly.
4. Review `app/security/policy.py` role mappings for your threat model.
5. Run `moon hardening_audit --detailed` to produce a hardened-baseline report.

> **Rule:** MOON never sends private information to external providers without
> explicit user authorization. Cloud sync and external API calls follow the
> user's approval policy.

---

## 5. Security posture

```
Score: SECURE (with configuration required for public use)
  Local mode:     privacy-preserving by default
  Cloud mode:     requires token + HTTPS (user configures)
  Public mode:    requires token + HTTPS + WAF + approvals
```

---

## 6. References

- `app/security/` — authorization, policy, session, sandbox, firewall.
- `docs/SECURITY.md` — runbooks, threat model, incident response.
