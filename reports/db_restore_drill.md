# DB Restore Drill

- Date: 2026-12-05T19:26:56Z
- Backup: `backups/20261205T192656Z` (manifest generated 2026-12-05T19:26:56Z)
- Databases: 2
- Result: **PASS**

| Source | Backup | Rows | Tables | Schema | Result |
| --- | --- | --- | --- | --- | --- |
| `/home/meow/Projects/MOON-AI/.ori/state.sqlite` | `.ori__state.sqlite.sqlite` | 1 | `{'ori_kv': 0, 'schema_version': 1}` | 1 | PASS |
| `/home/meow/Projects/MOON-AI/data/executions.db` | `data__executions.db.sqlite` | 152 | `{'executions': 151, 'schema_version': 1}` | 1 | PASS |

## Live-database untouched check

- Live hashes unchanged before/after drill: **yes**

```json
{
  "before": {
    "data/executions.db": "a811e09a5e7f5792cd96e4bf31f620840ccfc2afd0852427ec39afad9335af90",
    ".ori/state.sqlite": "df887569caf48dc9c61bc5628796fe01047b3f74598869d3a08abcfc7120a664"
  },
  "after": {
    "data/executions.db": "a811e09a5e7f5792cd96e4bf31f620840ccfc2afd0852427ec39afad9335af90",
    ".ori/state.sqlite": "df887569caf48dc9c61bc5628796fe01047b3f74598869d3a08abcfc7120a664"
  }
}
```

Restore drills must be repeated after any schema change and before any migration.
