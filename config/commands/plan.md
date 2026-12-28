---
description: "Durable OPPLAN objective queue. Usage: /plan [status | list | add --target T --class C --objective '...' [--budget-min N] | next | done <id> --result '...' | block <id> --reason '...' | skip <id> | reset]"
agent: vajra
---
OPPLAN objective queue: $ARGUMENTS

Run `__VAJRA_HOME__/tools/plan.py`.
State: `./.claude/agent-memory-local/plan.json` — persists across sessions and fresh-context subagents.

Route:
- `status` (default with no args): `python3 __VAJRA_HOME__/tools/plan.py status`
- `list [--status ...]`: `python3 __VAJRA_HOME__/tools/plan.py list`
- `add ...`: `python3 __VAJRA_HOME__/tools/plan.py add --target <T> --class <C> --objective "<one line>" [--budget-min N] [--artifact <path>] [--abort "<condition>"]`
- `next [--target T]`: `python3 __VAJRA_HOME__/tools/plan.py next` — pops the next pending objective into `in_progress` and prints it. Use the printed objective as the dispatch brief (its target, class, budget, artifact, abort).
- `done <id> --result "..."` / `block <id> --reason "..."` / `skip <id>`: close the objective
- `reset`: clear the queue (ask the user first)

After running a transition, show the new status (at most 8 lines).

## Top-Tier OPPLAN Bar

Every objective needs four fields: objective, budget, abort condition, required artifact. Reject an objective that has none. Do not leave objectives `in_progress` when a session ends — mark `done` with a one-line result or `block` with the reason. A resumed session starts with `plan.py next`, not with questions.
