# Tool Catalogue Policy (reference-only scope)

This repository contains an offline inventory and reference derived from a
cybersecurity asset/tool workbook. It is **not** a deployment instruction set,
not a test plan, and not a permission to act. This document explains what the
catalogue may be used for, what is prohibited, and how the optional scope gate
enforces the difference.

Nothing in this repository authorizes access to any system. Authorization must
come from the owner or operator of that system, in writing, before any action.

---

## 1. What this catalogue is

- A normalized inventory of records extracted from the source workbook
  (`ultimate_cybersecurity_asset_and_tool_master_registry.xlsx`), grouped by
  kind: master tool, RAT/spyware reference, device family, workflow phase,
  governance control, glossary term, inventory field, research reference, and
  start-here entry.
- A **reference** source: names, categories, and links for understanding the
  landscape. It is not a verified threat model, not a complete list, and not a
  validated execution plan.
- A set of offline tooling (`tools/`) that can ingest the workbook, validate the
  result, build a reproducible catalogue, and evaluate a proposed action
  against an explicit allowlist.

Every master-tool record carries `deployable: false`. The catalogue includes
RAT/spyware records for awareness and defensive purposes only; they are never
executable deployment guidance and must not be used to build or deploy malware.

## 2. Authorization requirements

Before any action associated with a catalogue entry, the requester must have:

1. **Written authorization** from the asset owner or an operator with explicit
   authority to permit that action, naming the asset, the method, the time
   window, and the expected scope.
2. A matching **allowlist entry** in `tools/config/allowlist.json` for the
   exact tool id, action, and target (host, CIDR, or wildcard domain). No
   entry means deny, by design.
3. An **approval record** in `tools/config/approvals.json` when the entry
   requires approval, signed off by an authorized approver, with an expiry
   before the action window closes.
4. A valid **session id** whose validity window covers the action time.

Verbal approval, "everyone does it", a generic blanket permission, or an
approval for a different target/action does not satisfy this policy. If any
element is missing or ambiguous, the correct decision is **deny**.

## 3. Prohibited without exception

- Accessing, scanning, probing, or testing any system without the authorization
  described above, including systems you do not own or administer.
- Covert or hidden deployment, stealth mechanisms, persistence, rootkits, or
  any technique whose purpose is to avoid detection or oversight.
- Credential theft, brute force, password spraying, credential capture, or
  harvesting credentials from any source.
- Evasion of logging, monitoring, or detection controls.
- Denial-of-service, destructive actions, data destruction, or actions that
  could affect availability beyond the authorized window.
- Deploying RATs, spyware, malware, or any unauthorized remote-access tool;
  using the RAT records to develop or distribute them.
- Exfiltrating, publishing, or sharing data beyond the authorized purpose,
  including third-party or personal data.
- Using the catalogue, its links, or its records as a supply of working
  exploit or attack code.
- Acting on a system you are merely curious about, or expanding scope during
  an operation without re-authorization.

These prohibitions are legal, ethical, and organizational constraints. They are
not suggestions, and the presence of a tool name in the catalogue does not
imply that using it is acceptable.

## 4. Reference-only and deployability

- Catalogue generation is normalization and validation only. It does not
  install, run, configure, or deploy anything.
- The gate never executes a tool. It records a decision and exits with a code.
- A decision of `allow` means "this proposed action matches an explicitly
  scoped reference entry". It is not an instruction to run anything, and it
  does not replace operational judgment or the authorization document.
- Tool names and links are third-party assets. Verify their current status,
  legality, and terms independently. Do not download or run anything from an
  unverified source.

## 5. The scope gate

`tools/governance/scope_check.py` is a default-deny evaluator.

Decision order:

1. If the tool is not in the catalogue, or its record is not a
   master-tool/RAT reference, or `deployable` is not `false`, deny.
2. If the tool or action is in the allowlist's denied lists, deny.
3. If the action has no matching allowlist entry, deny.
4. If the target does not match an entry target (exact host, wildcard domain,
   CIDR, or IP), deny.
5. If a session is required and is missing, unknown, or outside its validity
   window, deny (or require approval when approval is the only gap).
6. If the entry requires approval and no valid matching approval is supplied,
   the decision is `needs_approval`, never `allow`.
7. If the audit log cannot be verified or written, deny (fail closed).
8. If the per-minute rate limit for that tool/action is reached, deny.

Exit codes: `0` allow, `2` needs approval, `3` deny. The gate writes one
append-only record per evaluation to `audit/audit.log.jsonl` with a hash chain.

Wildcards: `*.example.com` matches `example.com` and its subdomains, but not
other domains. CIDR entries match IPv4/IPv6 networks. There is no implicit
"any" target; a broad entry is a security decision that must be reviewed and
time-limited.

## 6. Audit and evidence

The audit log is append-only JSON Lines. Each record contains a sequence
number, UTC timestamp, actor, decision, reasons, tool/action/target, optional
session/approval ids, catalogue id, and a SHA-256 hash over the canonical
record plus the previous hash. `audit.verify()` recomputes the chain and
detects edits, deletions, and reordering.

- Never edit, truncate, or backdate the log. Corrections are new records.
- Keep the log where the owner/operators can access it, with retention
  defined by policy.
- The log records decisions and identifiers, not tool payloads or secrets.
- A failed or missing audit trail means the action does not happen.

## 7. Data handling

- The workbook and generated catalogue contain third-party tool names,
  categories, and links. Treat them as internal reference material until the
  owner says otherwise.
- Do not publish the catalogue, excerpts, or link lists publicly without
  review; some entries may be sensitive, and links can change or become
  malicious.
- Do not commit credentials, tokens, host inventories, or personal data.
  Approval records contain approver identifiers; keep them access-controlled.
- Back up the workbook and the catalogue separately from the audit log, and
  verify backups by rebuilding from the workbook.

## 8. Change control

- Changes to the allowlist or approvals require a reviewer who is not the
  requester. Record the reason, the authorization reference, and an expiry.
- Regenerate the catalogue only through `tools/scripts/build.py`; review the
  diff before committing. The committed catalogue must match the workbook hash.
- Approval records are time-bound and target-specific. Expired approvals are
  invalid, even if the tool and target match.
- Add a negative test for every new restriction (deny-by-default, out-of-scope
  target, expired approval, tampered audit log).

## 9. Roles

- **Requester**: proposes a specific action with authorization.
- **Asset owner/authorizing operator**: grants written authorization.
- **Approver**: signs an approval record with scope and expiry.
- **Gate administrator**: maintains allowlist/approvals, runs the build, and
  reviews drift.
- **Auditor**: verifies the audit chain and reviews decisions; read-only.

One person should not be requester, approver, and sole gate administrator for
the same action.

## 10. Incident response

If something runs or exposes data without a valid authorization:

1. Stop the activity if it is safe to do so.
2. Preserve the audit log and relevant evidence; do not alter the log.
3. Notify the asset owner and the security contact immediately.
4. Revoke or expire the relevant approvals and sessions.
5. If credentials were exposed, rotate them and assume compromise.
6. Document what happened, what was affected, and what changed.
7. Re-run the build and the negative tests before resuming.

## 11. Review

Review this policy and the allowlist at least quarterly and after any incident,
new tool category, or change to the workbook. Verify the audit chain after any
suspected tampering. Retire entries that are no longer relevant; do not leave
broad scopes in place "just in case".

---

*This policy is a governance control for the repository tooling. It does not
constitute legal advice and does not replace the law, organizational policy, or
the written authorization of the asset owner.*