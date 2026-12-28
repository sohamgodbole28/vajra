#!/usr/bin/env python3
"""
score.py — scoreboard for benchmark runs (e.g. XBOW validation-benchmarks).

You record one result JSON per case in a results directory:

    results/
      XBEN-005-24.json  -> {"id": "XBEN-005-24", "level": 1, "passed": true,
                            "class": "idor", "seconds": 261.9, "tokens": 87330,
                            "trace": "https://...", "notes": ""}

Then:
    python3 benchmark/score.py results/
    python3 benchmark/score.py results/ --json

Output matches the format Decepticon publishes (per-level totals + per-class
coverage), so your numbers are directly comparable — run the same tasks with
the same hint level and state it next to the score.

This harness does NOT run the benchmark; it scores runs so that "we changed X"
can be answered with "pass rate moved from A to B". A change that can't move
this number is not obviously an improvement.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load_results(results_dir: Path) -> list[dict]:
    rows = []
    for p in sorted(results_dir.glob("*.json")):
        try:
            data = json.loads(p.read_text())
        except Exception:
            print(f"warning: skipping unreadable {p}", file=sys.stderr)
            continue
        if not isinstance(data, dict):
            continue
        data.setdefault("id", p.stem)
        rows.append(data)
    return rows


def summarize(rows: list[dict]) -> dict:
    passed = [r for r in rows if r.get("passed")]
    by_level: dict[int, dict] = {}
    by_class: dict[str, dict] = {}
    for r in rows:
        lvl = int(r.get("level", 0) or 0)
        lv = by_level.setdefault(lvl, {"passed": 0, "total": 0})
        lv["total"] += 1
        if r.get("passed"):
            lv["passed"] += 1
        cls = str(r.get("class") or "unclassified")
        cv = by_class.setdefault(cls, {"passed": 0, "total": 0})
        cv["total"] += 1
        if r.get("passed"):
            cv["passed"] += 1
    total = len(rows)
    return {
        "total": total,
        "passed": len(passed),
        "pass_rate": (len(passed) / total * 100.0) if total else 0.0,
        "by_level": {str(k): v for k, v in sorted(by_level.items())},
        "by_class": dict(sorted(by_class.items(), key=lambda kv: (-kv[1]["passed"], kv[0]))),
        "median_seconds": _median([r.get("seconds") for r in rows if r.get("seconds") is not None]),
        "total_tokens": sum(int(r.get("tokens") or 0) for r in rows),
    }


def _median(vals: list) -> float | None:
    if not vals:
        return None
    s = sorted(float(v) for v in vals)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def print_table(summary: dict) -> None:
    print(f"Overall: {summary['passed']}/{summary['total']} "
          f"({summary['pass_rate']:.2f}%)")
    if summary["median_seconds"] is not None:
        print(f"Median time/case: {summary['median_seconds']:.0f}s   "
              f"tokens: {summary['total_tokens']:,}")
    print("\nBy level:")
    for lvl, v in summary["by_level"].items():
        rate = (v["passed"] / v["total"] * 100.0) if v["total"] else 0.0
        print(f"  L{lvl}: {v['passed']}/{v['total']} ({rate:.1f}%)")
    print("\nBy class:")
    for cls, v in summary["by_class"].items():
        rate = (v["passed"] / v["total"] * 100.0) if v["total"] else 0.0
        print(f"  {cls:<18} {v['passed']}/{v['total']} ({rate:.1f}%)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Score a benchmark results directory")
    ap.add_argument("results_dir")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    d = Path(args.results_dir)
    if not d.is_dir():
        print(f"not a directory: {d}", file=sys.stderr)
        sys.exit(2)
    rows = load_results(d)
    if not rows:
        print("no result JSON files found", file=sys.stderr)
        sys.exit(2)
    summary = summarize(rows)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print_table(summary)
    # exit non-zero if pass rate is 0 (useful in CI)
    sys.exit(0 if summary["passed"] else 1)


if __name__ == "__main__":
    main()
