#!/usr/bin/env python3
"""
plan.py — durable OPPLAN objective queue for a hunt (lightweight).

Keeps the hunt's working set on disk instead of in conversation context, so a
resumed session (or a fresh-context subagent) can pick up the next objective
without re-reading a long transcript.

File: .claude/agent-memory-local/plan.json

An objective is one unit of work:
    {id, target, vuln_class, objective, budget_min, artifact, abort,
     status, result, created_at, updated_at}

status: pending -> in_progress -> done | blocked | skipped

Usage:
    python3 tools/plan.py add --target T --class C --objective "..." \
        [--budget-min 30] [--artifact PATH] [--abort "condition"]
    python3 tools/plan.py list [--status pending|in_progress|done|blocked|skipped]
    python3 tools/plan.py next [--target T]      # pop one pending -> in_progress
    python3 tools/plan.py done <id> [--result "..."]
    python3 tools/plan.py block <id> --reason "..."
    python3 tools/plan.py skip <id>
    python3 tools/plan.py status
    python3 tools/plan.py reset
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PLAN_PATH = Path(".claude/agent-memory-local/plan.json")
STATUSES = ("pending", "in_progress", "done", "blocked", "skipped")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load() -> dict:
    if PLAN_PATH.exists():
        try:
            data = json.loads(PLAN_PATH.read_text())
            if isinstance(data, dict) and isinstance(data.get("objectives"), list):
                return data
        except Exception:
            pass
    return {"version": 1, "next_id": 1, "objectives": []}


def save(plan: dict) -> None:
    PLAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = PLAN_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(plan, indent=2) + "\n")
    tmp.replace(PLAN_PATH)


def add(plan: dict, target: str, vuln_class: str, objective: str,
        budget_min: int | None = None, artifact: str = "", abort: str = "") -> dict:
    obj = {
        "id": plan["next_id"],
        "target": target,
        "vuln_class": vuln_class,
        "objective": objective,
        "budget_min": budget_min,
        "artifact": artifact,
        "abort": abort,
        "status": "pending",
        "result": "",
        "created_at": _now(),
        "updated_at": _now(),
    }
    plan["next_id"] += 1
    plan["objectives"].append(obj)
    return obj


def _find(plan: dict, obj_id: int) -> dict | None:
    for o in plan["objectives"]:
        if o["id"] == obj_id:
            return o
    return None


def cmd_add(args) -> int:
    plan = load()
    obj = add(plan, args.target, args.vuln_class, args.objective,
              args.budget_min, args.artifact or "", args.abort or "")
    save(plan)
    print(f"+ #{obj['id']} {obj['target']} [{obj['vuln_class']}] {obj['objective']}")
    return 0


def cmd_list(args) -> int:
    plan = load()
    objs = plan["objectives"]
    if args.status:
        objs = [o for o in objs if o["status"] == args.status]
    if args.target:
        objs = [o for o in objs if args.target.lower() in o["target"].lower()]
    if not objs:
        print("no objectives.")
        return 0
    print(f"{'id':>3}  {'status':<12} {'target':<24} {'class':<14} objective")
    for o in objs:
        print(f"{o['id']:>3}  {o['status']:<12} {o['target'][:24]:<24} {o['vuln_class'][:14]:<14} {o['objective'][:70]}")
        if o.get("result"):
            print(f"       result: {o['result'][:100]}")
    return 0


def cmd_next(args) -> int:
    plan = load()
    for o in plan["objectives"]:
        if o["status"] != "pending":
            continue
        if args.target and args.target.lower() not in o["target"].lower():
            continue
        o["status"] = "in_progress"
        o["updated_at"] = _now()
        save(plan)
        print(json.dumps(o, indent=2))
        return 0
    print("no pending objectives — add one with: plan.py add --target T --class C --objective '...'")
    return 1


def _transition(args, new_status: str, extra: str = "") -> int:
    plan = load()
    o = _find(plan, args.id)
    if not o:
        print(f"no objective #{args.id}", file=sys.stderr)
        return 1
    o["status"] = new_status
    if extra:
        o["result"] = extra
    o["updated_at"] = _now()
    save(plan)
    print(f"#{o['id']} -> {new_status}" + (f": {extra}" if extra else ""))
    return 0


def cmd_status(_args) -> int:
    plan = load()
    counts = {s: sum(1 for o in plan["objectives"] if o["status"] == s) for s in STATUSES}
    print("📋 OPPLAN")
    print("=" * 40)
    print(f"  total: {len(plan['objectives'])}  " + "  ".join(f"{k}={v}" for k, v in counts.items()))
    for o in plan["objectives"]:
        if o["status"] in ("in_progress", "blocked"):
            print(f"  {o['status']:<12} #{o['id']} {o['target']} [{o['vuln_class']}] {o['objective'][:60]}")
    return 0


def cmd_reset(_args) -> int:
    save({"version": 1, "next_id": 1, "objectives": []})
    print("plan cleared")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Durable OPPLAN objective queue")
    sub = p.add_subparsers(dest="command")

    a = sub.add_parser("add", help="Add an objective")
    a.add_argument("--target", required=True)
    a.add_argument("--class", dest="vuln_class", required=True)
    a.add_argument("--objective", required=True)
    a.add_argument("--budget-min", type=int, default=None)
    a.add_argument("--artifact", default="")
    a.add_argument("--abort", default="")

    l = sub.add_parser("list", help="List objectives")
    l.add_argument("--status", choices=STATUSES)
    l.add_argument("--target")

    n = sub.add_parser("next", help="Pop the next pending objective")
    n.add_argument("--target")

    for name, hlp in (("done", "Mark an objective done"), ("block", "Mark an objective blocked"),
                      ("skip", "Mark an objective skipped")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("id", type=int)
        if name == "done":
            s.add_argument("--result", default="")
        if name == "block":
            s.add_argument("--reason", required=True)

    sub.add_parser("status", help="Summary")
    sub.add_parser("reset", help="Clear the plan")
    return p


def main():
    args = build_parser().parse_args()
    if args.command == "add":
        rc = cmd_add(args)
    elif args.command == "list":
        rc = cmd_list(args)
    elif args.command == "next":
        rc = cmd_next(args)
    elif args.command == "done":
        rc = _transition(args, "done", args.result)
    elif args.command == "block":
        rc = _transition(args, "blocked", args.reason)
    elif args.command == "skip":
        rc = _transition(args, "skipped")
    elif args.command == "status":
        rc = cmd_status(args)
    elif args.command == "reset":
        rc = cmd_reset(args)
    else:
        build_parser().print_help()
        rc = 0
    sys.exit(rc)


if __name__ == "__main__":
    main()
