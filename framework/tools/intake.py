#!/usr/bin/env python3
"""
intake.py — deterministic engagement intake from a chat-supplied program scope.

Turns "I'm on HackerOne / acme, scope is *.acme.com and api.acme.com"
into a ready workspace state in one command:

    scope.yaml            (platform, program, in_scope / out_of_scope, notes)
    policy.md             (placeholder, only if missing)
    brain/                (initialized)
    knowledge.db          (graph synced)
    plan.json             (initial objective queued, if the plan is empty)

Usage:
    python3 tools/intake.py --platform hackerone --program acme \
        --scope "*.acme.com" --scope "api.acme.com" \
        --exclude "blog.acme.com" --note "no DoS" \
        [--url https://hackerone.com/acme] [--dir PATH]

Run from the workspace directory (default: cwd). Never invents scope:
at least one --scope is required.

If the real program scope can be pulled from the platform API, prefer
`/sync <platform> <program>` (MCP sync_program) afterwards — it overwrites
scope.yaml with the authoritative data.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brain as brain_mod  # noqa: E402
import graph as graph_mod  # noqa: E402
import plan as plan_mod  # noqa: E402


def _asset_type(asset: str) -> str:
    a = asset.strip()
    if a.startswith("*."):
        return "wildcard_domain"
    if "/" in a or "://" in a:
        return "url"
    return "domain"


def _root_target(scope: list[str]) -> str:
    first = scope[0].strip()
    return first[2:] if first.startswith("*.") else first.split("/")[0]


def write_scope(platform: str, program: str, scopes: list[str], excludes: list[str],
                notes: list[str], url: str = "") -> Path:
    doc = {
        "program": program,
        "platform": platform,
        "url": url,
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "in_scope": [{"asset": s, "type": _asset_type(s), "eligible": True} for s in scopes],
        "out_of_scope": [{"asset": s, "reason": "operator-supplied exclusion"} for s in excludes],
        "notes": notes or ["Scope supplied by operator in chat; confirm against the program page."],
    }
    path = Path("scope.yaml")
    if yaml is not None:
        path.write_text(yaml.safe_dump(doc, sort_keys=False))
    else:  # pragma: no cover - minimal fallback
        lines = [f"program: {program}", f"platform: {platform}", f"url: {url}",
                 f"last_updated: {doc['last_updated']}", "in_scope:"]
        lines += [f"  - asset: {s}\n    type: {_asset_type(s)}\n    eligible: true" for s in scopes]
        lines += ["out_of_scope:"] + [f"  - asset: {s}\n    reason: operator-supplied exclusion" for s in excludes]
        lines += ["notes:"] + [f"  - {n}" for n in doc["notes"]]
        path.write_text("\n".join(lines) + "\n")
    return path


def write_policy(platform: str, program: str, notes: list[str]) -> Path | None:
    path = Path("policy.md")
    if path.exists():
        return None
    body = [
        f"# Program Policy — {program} ({platform})",
        "",
        "> Placeholder written by intake.py. Fill from the program page, or run",
        "> `/sync <platform> <program>` to fetch the authoritative policy.",
        "",
        "- Platform: " + platform,
        "- Program: " + program,
        "- Required headers / user-agent: TBD",
        "- Rate limit: TBD (default: testing 1 req/s, recon 10 req/s)",
        "- Account rules / aliases: TBD",
        "- Prohibited actions: DoS, social engineering, physical, customer PII exfiltration",
        "- Safe harbor: TBD",
        "",
    ]
    if notes:
        body.append("## Operator notes from intake")
        body += [f"- {n}" for n in notes]
    path.write_text("\n".join(body) + "\n")
    return path


def intake(platform: str, program: str, scopes: list[str], excludes: list[str],
           notes: list[str], url: str = "", root: Path | None = None) -> dict:
    if not scopes:
        raise ValueError("at least one --scope is required (scope is never inferred)")
    if root is not None:
        import os
        os.chdir(root)

    info: dict = {}
    info["scope_file"] = str(write_scope(platform, program, scopes, excludes, notes, url))
    pol = write_policy(platform, program, notes)
    info["policy_file"] = str(pol) if pol else "(existing policy.md kept)"

    brain_dir = brain_mod.get_brain_dir()
    if not brain_dir.exists() or not (brain_dir / "MEMORY.md").exists():
        brain_mod.init_brain(brain_dir)
        info["brain"] = "initialized"
    else:
        info["brain"] = "existing"
    brain_mod.append_session_log(brain_dir, f"Intake: {platform}/{program} scope={', '.join(scopes)}")

    nodes, edges = graph_mod.sync()
    info["graph"] = f"{nodes} nodes, {edges} edges"

    target = _root_target(scopes)
    plan = plan_mod.load()
    added = None
    if not any(o.get("target") == target for o in plan["objectives"]):
        added = plan_mod.add(
            plan, target, "recon",
            f"Map attack surface for {program} ({platform}) and rank P1/P2/Kill",
            budget_min=45, artifact="recon/", abort="recon complete or 45 min elapsed",
        )
        plan_mod.save(plan)
    info["plan_objective"] = f"#{added['id']} {added['objective']}" if added else "(plan already has an objective)"
    info["target"] = target
    return info


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Deterministic engagement intake (writes scope.yaml + state)")
    p.add_argument("--platform", required=True)
    p.add_argument("--program", required=True)
    p.add_argument("--scope", action="append", default=[], help="in-scope asset (repeatable)")
    p.add_argument("--exclude", action="append", default=[], help="out-of-scope asset (repeatable)")
    p.add_argument("--note", action="append", default=[], help="policy/scope note (repeatable)")
    p.add_argument("--url", default="")
    p.add_argument("--dir", default=None, help="workspace directory (default: cwd)")
    return p


def main():
    args = build_parser().parse_args()
    try:
        info = intake(args.platform, args.program, args.scope, args.exclude,
                      args.note, args.url, Path(args.dir) if args.dir else None)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)
    print(f"INTAKE OK — {args.platform}/{args.program}")
    for k, v in info.items():
        print(f"  {k}: {v}")
    print(f"\nNext: /pipeline {info['target']}   (or: /sync {args.platform} {args.program} for authoritative scope)")


if __name__ == "__main__":
    main()
