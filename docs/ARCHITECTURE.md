# Architecture

```
opencode
  └─ primary agent: vajra  (config/agents/vajra.md)
       │  natural-language routing (route.py) + clarification protocol
       ├─ skills: hunt-*, triage-validation, report-writing, bugskill-ai router (+162), claude-bughunter class skills
       ├─ subagents: 49 (hunters, validators, recon, SAST, chain, report, browser)
       ├─ framework CLI: brain.py, graph.py, plan.py, finding_gate.py, intake.py, route.py,
       │                 scope_check.py, intel_engine.py, coverage_record.py, cost.py, chain_plan.py, …
       └─ MCP server "vajra" (unified, 141 tools)
             ├─ engine  (130 events)  → hexstrike_server.py :8888 (Flask) — recon/scan/exploit
             ├─ platform (7 tools)    → HackerOne/Bugcrowd/Intigriti/YesWeHack APIs
             └─ writeup  (4 tools)    → FAISS/SQLite prior-art corpus + rules/payloads.md
```

## State (per workspace, not in conversation)

| Path | Purpose |
|---|---|
| `.claude/agent-memory-local/brain/` | target files, tested vectors, exhausted techniques, capability graph, session log |
| `.claude/agent-memory-local/knowledge.db` | SQLite attack-surface graph (nodes: host/endpoint/class/tech/finding/capability/evidence) |
| `.claude/agent-memory-local/plan.json` | OPPLAN objective queue |
| `evidence/gates.json` | deterministic finding-gate records |
| `evidence/<host>/coverage/<class>.json` | per-host×class coverage (attempts, blocker, evidence) |
| `findings.json`, `scope.yaml`, `policy.md`, `cost-tracking.json` | findings DB, scope, program policy, spend |

`graph.py sync` rebuilds `knowledge.db` from those artifacts; it is derived state —
safe to delete. `brain.py` / `findings.json` remain the source of truth.

## Engines and boundaries

- `vajra` (the unified MCP server) only multiplexes: it imports the three backend
  servers from `mcp/hexstrike`, `mcp/bounty`, `mcp/writeup`.
- The engine (`mcp/hexstrike/hexstrike_server.py`) runs on `http://127.0.0.1:8888`
  and shells out to local tools. Only the MCP client (`hexstrike_mcp.py`) talks to it.
- Credentials: `~/.config/opencode/vajra.env` (600). The unified server loads it.
- Network scope is enforced by `scope_check.py` and the operator's `scope.yaml`.
