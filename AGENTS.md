<!-- graphify-rules-start (managed by `graphify init`) -->
## Use Graphify before grep

This repository is indexed by Graphify: a code graph over its call, dependency, and test structure, exposed through a connected Graphify MCP server. Before reaching for grep or reading files, use the Graphify tools your MCP client lists (their exact names and descriptions are in the server's tool list) for what the graph knows and a text search does not:

- find where a symbol, function, or class is defined (instead of grepping for it)
- understand how something works, or where a behavior is handled
- find who calls a function, or what it calls
- see what a change affects (its blast radius) and which tests cover it
- map a file's dependencies and dependents

Fall back to grep or file reads only for what the graph does not model: literal string or comment matches, non-indexed files, or reading a file you have already located. If no Graphify tools are listed, check the MCP server connection.
<!-- graphify-rules-end -->

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- `graphify-out/` is generated and gitignored. Never hand-edit or commit it: it embeds `built_at_commit`, so committing it makes the graph report itself stale at the next commit.
- It self-heals instead: `scripts/graphify-mcp.sh` (the MCP server command) rebuilds a missing/stale graph on startup via `scripts/graphify-ensure.sh` (`graphify update .`, AST-only, no LLM; falls back to `extract . --code-only` + `cluster-only` when there is no graph yet). `make graph` does the same check; `make graph-fresh` forces `graphify update . --force`. `--bg` starts a detached rebuild and returns at once (the MCP keeps serving the current graph until it lands); `--strict` exits 1 when a needed rebuild fails or times out, and exits 0 otherwise so hooks never block. The per-build cap is `GRAPHIFY_BUILD_TIMEOUT` (default 600 s); a timeout is rc=2 and skips the rebuild (old graph kept, or none built). Rebuilds serialize on graphify's own `graphify-out/.rebuild.lock`, and background rebuilds are single-flight (a `--force-bg` pgrep guard), so a hook rebuild and an MCP startup never race.
- Git hooks (`graphify hook install`: post-commit/post-checkout/post-merge/post-rewrite) rebuild in the background after commits and branch switches. They live in `.git/hooks`, so run `graphify hook install` after a fresh clone (or just let the MCP wrapper heal the graph).
- On a fresh checkout with no graph and no hooks: `graphify extract . --code-only && graphify cluster-only .` (offline, no API key).
