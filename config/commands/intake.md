---
description: "Engagement intake from chat: platform + program + scope -> scope.yaml, policy.md, brain, graph, OPPLAN. Usage: /intake <platform> <program> --scope '*.x.com' [--scope ...] [--exclude ...] [--note ...]"
agent: vajra
---
Engagement intake: $ARGUMENTS

Turn the operator's platform + program + scope into ready workspace state.

1. Parse: `<platform> <program>`, plus repeatable `--scope <asset>`, `--exclude <asset>`, `--note "<text>"`, optional `--url <program-url>`.
   If no `--scope` was supplied, try the platform API first: call the `vajra` MCP tool `sync_program` for this platform/program. If that works, use the returned scope and stop here (report what `/sync` wrote). If it cannot (no creds / no data), ask the user ONCE for the scope and stop — never invent scope.
2. Run the deterministic intake in the workspace directory:
   ```bash
   python3 __VAJRA_HOME__/tools/intake.py \
     --platform <platform> --program <program> \
     --scope '<asset>' [--scope '<asset>' ...] \
     [--exclude '<asset>' ...] [--note '<note>' ...]
   ```
   This writes `scope.yaml`, a `policy.md` placeholder (if missing), initializes the brain, syncs `knowledge.db`, and queues the initial recon objective in `plan.json`.
   If the current directory is not an engagement workspace and the user wants the full Claude-style workspace, also run `python3 __VAJRA_HOME__/tools/scaffold.py <platform> <program>` (creates `~/bounties/<platform>-<program>`).
3. Confirm scope hard: `python3 __VAJRA_HOME__/tools/scope_check.py --list` and `scope_check.py <target>`.
4. Load the doctrine skills (`null200ok-bug-bounty`, `bugskill-ai`) if not already loaded in this session.
5. Continue into the workflow without asking again: execute the steps of `/pipeline <target>` (recon → scan → rank, ending in P1/P2/Kill), then suggest `/hunt <target> --vuln-class <best>` and `/plan next`.
6. Report: scope summary, policy highlights (or "policy placeholder — run /sync to fetch authoritative policy"), the queued objective id, and the first P1 target/class.

## Intake bar

Intake is not a formality — after it runs, the workspace must be able to support evidence-grade hunting: scope.yaml populated, scope_check resolves the target IN_SCOPE, brain initialized, graph synced, and an objective in the OPPLAN. If any of those is missing, say exactly which one and fix it before proceeding.
