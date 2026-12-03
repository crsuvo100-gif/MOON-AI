# DB Restore Drill

- Date: 2026-12-03T23:47:32Z
- Backup: `backups/20261203T234556Z` (manifest generated 2026-12-03T23:45:56Z)
- Databases: 2
- Result: **PASS**

| Source | Backup | Rows | Tables | Result |
| --- | --- | --- | --- | --- |
| `/home/meow/Projects/MOON-AI/.ori/state.sqlite` | `.ori__state.sqlite.sqlite` | 0 | `{'ori_kv': 0}` | PASS |
| `/home/meow/Projects/MOON-AI/data/executions.db` | `data__executions.db.sqlite` | 116 | `{'executions': 116}` | PASS |

## Live-database untouched check

- Live hashes unchanged before/after drill: **yes**

```json
{
  "before": {
    "data/executions.db": "a7c460410a77776cc6d2157f38ce46ffdd5069f3d3385a9b93798d2311f18675",
    ".ori/state.sqlite": "5f2e6ba4650cb756286b9c7e1690bed8aaeeb8c4f3d52a417f7400d0ca79172f"
  },
  "after": {
    "data/executions.db": "a7c460410a77776cc6d2157f38ce46ffdd5069f3d3385a9b93798d2311f18675",
    ".ori/state.sqlite": "5f2e6ba4650cb756286b9c7e1690bed8aaeeb8c4f3d52a417f7400d0ca79172f"
  }
}
```

Restore drills must be repeated after any schema change and before any migration.
