# DB Restore Drill

- Date: 2026-12-05T19:34:38Z
- Backup: `backups/20261205T193437Z` (manifest generated 2026-12-05T19:34:37Z)
- Databases: 2
- Result: **PASS**

| Source | Backup | Rows | Tables | Schema | Result |
| --- | --- | --- | --- | --- | --- |
| `/home/meow/Projects/MOON-AI/.ori/state.sqlite` | `.ori__state.sqlite.sqlite` | 1 | `{'ori_kv': 0, 'schema_version': 1}` | 1 | PASS |
| `/home/meow/Projects/MOON-AI/data/executions.db` | `data__executions.db.sqlite` | 153 | `{'executions': 152, 'schema_version': 1}` | 1 | PASS |

## Live-database untouched check

- Live hashes unchanged before/after drill: **yes**

```json
{
  "before": {
    "data/executions.db": "99439c41e681ed5b43f1ab91232b9ec562f706a302614328bd96827639a7e028",
    ".ori/state.sqlite": "df887569caf48dc9c61bc5628796fe01047b3f74598869d3a08abcfc7120a664"
  },
  "after": {
    "data/executions.db": "99439c41e681ed5b43f1ab91232b9ec562f706a302614328bd96827639a7e028",
    ".ori/state.sqlite": "df887569caf48dc9c61bc5628796fe01047b3f74598869d3a08abcfc7120a664"
  }
}
```

Restore drills must be repeated after any schema change and before any migration.
