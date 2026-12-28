---
description: "Deterministic finding-validation gate (evidence/gates.json). Usage: /gate [list | show <key> | check <key> | clear <key> | record <key> --validator PASS --devil SURVIVES --quality 8 --evidence-score PASS --evidence <path> ... ]"
agent: vajra
---
Finding gate: $ARGUMENTS

Run `__VAJRA_HOME__/tools/finding_gate.py`.
State: `./evidence/gates.json` — read by `graph.py sync` and required by `/report` and `/submit`.

Route:
- `list` (default with no args): `python3 __VAJRA_HOME__/tools/finding_gate.py list`
- `show <key>`: show one record
- `check <key> [--client-side]`: exit 0 = all gates pass, 1 = blocked, 2 = no record — **run this before drafting or submitting any report**
- `record <key> ...`: merge gate results for a finding. Fields:
  `--title "..." --target <host> --severity <sev> --validator PASS|KILL|CHAIN --browser CONFIRMED|N/A|REJECTED --devil SURVIVES|DOWNGRADE|KILL --quality 0-10 --evidence-score PASS|DOWNGRADE|KILL --evidence <path> [--evidence <path> ...] [--client-side]`
- `clear <key>`: delete a record (ask the user first)

A `check` PASS requires: `validator=PASS`, `devil=SURVIVES|DOWNGRADE` (and `--severity` when DOWNGRADE), `quality>=7`, `evidence-score=PASS`, at least one evidence path that exists on disk, and `browser=CONFIRMED` when the finding is client-side.

If a gate is missing, tell the user exactly which gate and what to run (`/validate`, `/quality`, or the specific `record ...` flags). Do not talk past a failed check.

## Top-Tier Gate Bar

A gate record is evidence discipline, not paperwork: never set `--quality` or `--devil` to a value the respective agent didn't produce. If the devil's-advocate verdict changed (DOWNGRADE/KILL), re-record with the final severity so the gate matches the report.
