---
description: Run the finding correlation engine to discover attack chains from individual findings.
agent: vajra
---
Find attack chains by correlating all known findings.

1. `python3 __VAJRA_HOME__/tools/statusline.py --compact` — show current state
2. **Read graph correlation signals first** (graph auto-refreshes; never rely on chat recall):
   - `python3 __VAJRA_HOME__/tools/graph.py brief --host <target>` — weakest links, frontier, evidence gaps
   - `python3 __VAJRA_HOME__/tools/graph.py strike --host <target> --limit 12`
   - `python3 __VAJRA_HOME__/tools/graph.py siblings <endpoint>` for each confirmed endpoint (shared path skeleton / params = correlated surface)
   - `python3 __VAJRA_HOME__/tools/graph.py frontier` — capability → next-link candidates
3. Launch `correlator` agent (include the graph output in its prompt): "Analyze ALL findings in brain and findings.json. Find attack chains where one finding enables another. Document each chain with combined CVSS 4.0 and end-to-end reproduction steps."
4. After agent returns, update brain with discovered chains (`brain.py capability … --from-capability …`, `brain.py record … confirmed/exhausted`).
5. Show the user any new high-impact chains found.

## Top-Tier Correlation Bar

Build a capability graph, not a list of related bugs.

- Nodes are capabilities: read tenant data, write config, trigger webhook, steal token, reach internal host, execute workflow.
- Edges require evidence that one capability enables the next. Shared component or same endpoint family is only a hint.
- Score each chain by final impact, proof reliability, policy safety, duplicate risk, and report clarity.
- Prefer chains that convert low-severity feeders into account takeover, tenant escape, stored XSS with privileged action, SSRF to credential disclosure, or config write to execution.
- Record killed chains too. The next correlation pass should know which attractive edges failed and why.
