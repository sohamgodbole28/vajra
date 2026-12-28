---
description: "Query the attack-surface knowledge graph (SQLite). Usage: /graph [sync | untested [host] | frontier | siblings <endpoint> | evidence-gaps | stats | show <id> | path <a> <b> | export --mermaid]"
agent: vajra
---
Attack-surface graph query: $ARGUMENTS

Run the graph tool at `__VAJRA_HOME__/tools/graph.py`.
State lives in `./.claude/agent-memory-local/knowledge.db` (rebuildable — safe to delete; `sync` recreates it).

Route by subcommand (default = `untested` when an argument looks like a host):
- `sync` (or first run / stale graph): `python3 __VAJRA_HOME__/tools/graph.py sync`
- `untested [host]` (default): `python3 __VAJRA_HOME__/tools/graph.py sync && python3 __VAJRA_HOME__/tools/graph.py untested --host <host> --limit 15`
- `frontier`: `python3 __VAJRA_HOME__/tools/graph.py frontier` — confirmed findings → candidate next links + capability edges
- `siblings <endpoint>`: `python3 __VAJRA_HOME__/tools/graph.py siblings "<endpoint>"` — replay candidates (same path skeleton / shared params / same host)
- `evidence-gaps`: `python3 __VAJRA_HOME__/tools/graph.py evidence-gaps`
- `stats`: `python3 __VAJRA_HOME__/tools/graph.py stats`
- `show <id>` / `path <a> <b>`: `graph.py show <id>` / `graph.py path <a> <b>`
- `export`: `python3 __VAJRA_HOME__/tools/graph.py export --mermaid`

After showing the output: interpret it — pick the single best next action (endpoint × class), say why, and recommend `/hunt <target> --vuln-class <class>` or `/plan add ...`.

## What the graph answers

It is a projection of `findings.json`, `evidence/<host>/coverage/*.json`, brain targets/endpoints, the capability graph, telemetry and `evidence/gates.json` — not a second source of truth. If a query looks empty, the artifacts are empty: record endpoints with `brain.py endpoint <target> <endpoint> <status> --vuln-class <class> --details "<obs>"`, then `graph.py sync`.

## Top-Tier Surface Bar

Rank by exploit economics, not by crawl order: prefer endpoints with parameters/IDs, state-changing methods, or crown-jewel functions (auth, billing, admin, uploads, exports, webhooks, AI/tools), and classes with a proven hit on that host.
