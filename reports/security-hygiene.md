# Secret & dependency hygiene (R-04)

Read-only checks; no secrets were printed and no files were modified by the
scan itself.

## Secret scan

`git grep` over tracked files for credential-shaped strings
(AWS access keys, GitHub PATs, Slack tokens, OpenAI-style keys).

- Result: **no live credentials**. Every hit is a test fixture with an
  obviously truncated placeholder (`AKIAIO...MPLE`, `ghp_AB...6789`,
  `sk-123...ghij`) used to exercise the secret-detection code.
- The scanner in `tests/test_cognitive_memory*.py` is itself covered by
  allowlist-style fixtures, so future regressions in detection logic still
  get tested without real keys.

## Dependency audit

`pip-audit` against the installed set (231 pins in `requirements.lock`):

- **No known vulnerabilities found.**
- `moon-ai-agent 0.1.0` is skipped only because it is the local project and
  not published on PyPI — expected, not a finding.

## Environment file handling

| Check | Result |
| --- | --- |
| `.env` tracked in git | No (only `.env.example`) |
| `.env` in `.gitignore` | Yes (`.env`, `.env.*`) |
| `.env` present on disk | No |
| `.venv/`, `build/`, `dist/` ignored | Yes |

## Conclusion

Tracked tree is clean of credentials and the dependency set has no known
advisories. The remaining risk surface is operational: keep `.env` out of
backups that leave the machine, and re-run this scan in CI before each release.