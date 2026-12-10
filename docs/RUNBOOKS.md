# Runbooks

Two failure modes that look similar but need different fixes. Both start the
same way: prove the process is alive, then prove the model/message path works.

## 1. "API up but agents not responding"

Symptoms: `/api/interface/version` returns 200, but `/api/interface/run` or a
chat turn hangs, returns 500/502/504, or streams nothing.

### 1.1 Is the process actually serving?

```bash
curl -s localhost:8777/api/interface/version
curl -s localhost:8777/api/gateway/health
```

Both should return JSON with `error` absent. If they 401, the token is
wrong/missing — see the auth runbook below, not this one. If they 404, you
are hitting a different port or a stale process (check the listening socket,
not just the URL).

### 1.2 Is the model reachable?

```bash
curl -s "$MOON_MODEL_BASE_URL/models" | head -c 500
```

- Connection refused / timeout → the model server is down or on another host.
  Start it, or correct `MOON_MODEL_BASE_URL`.
- 200 but the run still fails → look at the model name the app is configured
  to use (`/api/interface/diagnostics` if exposed, otherwise the settings
  dump in your deploy config) and compare with what the server lists.
- A 401/403 from the model endpoint → provider credentials are missing or
  expired; this is not a MOON-AI bug.

### 1.3 Is it a queue/worker problem?

A hung run with a healthy model usually means the request is queued behind a
worker that died. Restart the worker/service and retry a single small request
(`/api/interface/run` with a trivial prompt) to separate "one stuck request"
from "everything is stuck". If one request is stuck, restart is the fix;
if everything is stuck, go back to 1.2 and check the service logs.

### 1.4 Logs

Look for the traceback's last frame before the generic 500 — MOON-AI logs the
full traceback to the service log and redacts secrets. A model timeout, a
provider 4xx, or a malformed response body are the three common causes; each
points to a different fix (retry, credentials, or a config/schema bug). If
the log shows only a 500 with no upstream detail, the failure is likely in
response parsing or a tool call, not the model connection.

### 1.5 Reset, don't improvise

If state is suspect (memory/context corrupted after a bad deploy), take a
snapshot first (`SNAPSHOTS_ENABLED=1 python main.py backup` — snapshots are
disabled by default), then restart the service. Only
restore a snapshot from a known-good point if the runbook's own checks show
corruption — restoring replaces runtime files, and `--confirm-overwrite` is
required on purpose.

## 2. Backup and restore

### Snapshot

Snapshot creation is disabled by default (owner decision); opt in for one
command with `SNAPSHOTS_ENABLED=1`.

```bash
SNAPSHOTS_ENABLED=1 python main.py backup
```

Writes `backups/moon_<timestamp>` (runtime data: memory, config/runtime files, the `data/` trees (every
`*.sqlite`/`.db` under `data/`), `moon_settings.json` and `.ori/state.sqlite`).
Every SQLite store's schema version is recorded in `BACKUP_MANIFEST.txt`
(`sqlite_schema_versions:` lines, read-only). SQLite stores are copied as
consistent single files, so a hot WAL is included and the snapshot never
contains `-wal`/`-shm` sidecars that could be replayed later. Verify the
directory is non-empty and contains the files you expect before relying on it.

### Restore

```bash
python main.py restore backups/moon_<timestamp>
```

Review what the snapshot contains first. If the target runtime files already
exist and you want them replaced, add `--confirm-overwrite`:

```bash
python main.py restore backups/moon_<timestamp> --confirm-overwrite
```

Restoring overlays the snapshot onto the project: snapshot files win for any
path that exists in both (which is why `--confirm-overwrite` is required — the
command refuses outright if it would clobber existing files), while files the
project currently has that are **not** in the snapshot are left untouched. If
you need the project to match the snapshot exactly, delete those paths first
(or restore into a clean checkout), then take a fresh backup immediately before
restoring so the current state is recoverable too.

If the snapshot's SQLite stores are on a newer schema than the live copies,
`restore` prints a `WARNING: ... schema_version=<N> is newer than the live
copy` line before writing. Stop and migrate the live stores (or restore into a
matching installation) instead of overwriting — a newer schema on an older
build will fail later, not now.

If the live copies carry a stale `-wal`/`-shm` (a crash, or writes made after
the snapshot), `restore` removes those sidecars next to the restored database
so old frames cannot be replayed onto it; the snapshot's data is authoritative.
The console says which sidecars were dropped.

### Verify after restore

1. Start the service and confirm `/api/interface/version` returns 200.
2. Run one small turn and confirm memory/context looks like the snapshot's
   era (not empty, not duplicated).
3. If the restore was for a bad deploy, roll the service config back with it
   — restoring data but keeping the bad config reproduces the failure.

### Cadence

Snapshot before upgrades, before schema/data migrations, and on a schedule
that matches how much work you would lose. Keep at least one snapshot off the
same machine if the data matters (copy `backups/` elsewhere).

## Auth (related, but different)

If every request returns `{"error": "Unauthorized", "status": 401}`, this is
the token, not the model: check `MOON_TERMINAL_TOKEN` / the configured token
on both the client and the server, and remember an empty token means the API
is open — which is the opposite failure (no 401 at all). In production the
startup validation refuses to boot without a token, so an open API should
never be what you see there.