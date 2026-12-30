# Changelog

## v1.0.1 — 2026-12-30
- **Graph is now self-updating.** `brain.py` (`record`, `capability`, `endpoint`),
  `coverage_record.py` and `finding_gate.py` refresh `knowledge.db` on every write;
  every `graph.py` query auto-refreshes from disk first (`is_stale` / `ensure_fresh`).
  No more manual `graph.py sync`.
- **New graph queries:** `graph.py strike --host <t>` — weakest links (ranked
  untested endpoint×class + sibling-replay candidates, with shared-param/sibling
  bonuses from confirmed findings); `graph.py brief --host <t>` — one-screen brief
  (strike + chain frontier + evidence gaps).
- **Graph-first testing enforced in prompts:** `vajra` primary mode has a mandatory
  "Graph-first testing" section; `/hunt` adds a GRAPH CONTEXT dispatch block (strike
  output pasted into every hunter prompt) and endpoint-recording rule; `/correlate`,
  `/chain`, `/resume`, `/status`, `/graph` use strike/brief/siblings/frontier.
- fix: `scaffold.py` provider-asset guard now checks for both `.claude/agents` and
  `tools/installer` (prevents a stray `.claude/` dir from breaking scaffolding).
- docs: `scripts/update.sh`, this changelog.

## v1.0.0
- Initial release: rebranded prompt-driven bug-bounty framework on a unified `vajra`
  MCP server (141 tools), single-command installer, writeup corpus release asset,
  optional-tools documentation.
