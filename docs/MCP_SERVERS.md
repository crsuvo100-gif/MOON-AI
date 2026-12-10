# MCP servers used by MOON-AI

MOON-AI exposes itself to editors and to agents through the Model Context Protocol
(MCP) rather than only through the web UI. This page records what is wired, what
to run, and how to change it.

## Servers in this repo

| Server | Transport | Command | What it gives the agent |
| --- | --- | --- | --- |
| `gitnexus` | stdio | `gitnexus mcp` | Code graph: symbol search, call relationships, impact analysis over the whole checkout |

`.vscode/mcp.json` holds the current client configuration (gitnexus with its
local install path). The path is machine-specific, so a checked-in copy should
use the example below and be edited on each machine.

## Running it

```bash
# npm package (preferred)
npx -y gitnexus@latest mcp

# or a local install
gitnexus mcp
```

The MCP server must run from the repository root so its index covers
`app/`, `scripts/`, `tests/` and the workflow files. It reads `.gitnexus/`,
which is generated (do not hand-edit).

## Client configuration

VS Code: `.vscode/mcp.json` — entries under `servers` (newer CLI) or `mcp`
(compatibility shape). Example:

```json
{
  "servers": {
    "gitnexus": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "gitnexus@latest", "mcp"]
    }
  }
}
```

If the editor is older and expects `mcp` instead of `servers`, use that key with
the same object.

## Adding another server

Add one entry per server with the same shape: `type: "stdio"` (local command) or
`type: "http"` (remote URL plus headers). Keep credentials in the client's secret
store, not in the JSON committed to the repo. The MOON backend itself is reachable
over HTTP on `127.0.0.1:8777`; if you expose it to an MCP client, use localhost
binding and never commit a token.

## Verification

1. Start the server: `gitnexus mcp` in a terminal — it must print the MCP
   initialization handshake, not an error.
2. Ask the client to list tools: `gitnexus` should expose graph/query tools.
3. Re-index after a large refactor: `gitnexus analyze` (or the editor's
   re-index action), then re-run a query that should have changed.
