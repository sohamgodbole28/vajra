#!/usr/bin/env python3
"""
finding_gate.py — deterministic finding-validation gate (file-backed).

Turns "the validator / browser-verifier / devil's-advocate / quality-check said
PASS" from prose into a machine-checked record. `/report` and `/submit` must be
able to pass `finding_gate.py check <key>` — a model cannot self-certify past it.

Records live in evidence/gates.json, keyed by finding fingerprint (or any stable
key such as the finding slug). `graph.py sync` reads the same file and exposes
the gate state as Finding-node props so `graph.py evidence-gaps` agrees.

Workflow:
    # as each gate finishes
    finding_gate.py record <key> --title "..." --target host --severity high \\
        --validator PASS --devil SURVIVES --quality 8 --evidence-score PASS \\
        --evidence evidence/host/poc1.png --evidence poc/reproduce.sh
    finding_gate.py record <key> --browser CONFIRMED --client-side
    # before writing / submitting the report
    finding_gate.py check <key>            # exit 0 = PASS, 1 = blocked, 2 = no record

Usage: finding_gate.py {record,check,show,list,clear} ...
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

GATES_PATH = Path("evidence/gates.json")

_VALIDATOR = {"PASS", "KILL", "CHAIN"}
_BROWSER = {"CONFIRMED", "N/A", "REJECTED"}
_DEVIL = {"SURVIVES", "DOWNGRADE", "KILL"}
_EVIDENCE_SCORE = {"PASS", "DOWNGRADE", "KILL"}
_MIN_QUALITY = 7


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load() -> dict:
    if GATES_PATH.exists():
        try:
            data = json.loads(GATES_PATH.read_text())
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save(data: dict) -> None:
    GATES_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = GATES_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    tmp.replace(GATES_PATH)
    try:  # keep the attack-surface graph in sync with gate state
        _here = str(Path(__file__).resolve().parent)
        if _here not in sys.path:
            sys.path.insert(0, _here)
        import graph as _graph
        _graph.sync()
    except Exception:
        pass


def _norm_key(key: str) -> str:
    return key.strip()


def record(key: str, **fields) -> dict:
    data = load()
    rec = data.get(key, {})
    for name, value in fields.items():
        if value is None:
            continue
        if name == "validator":
            value = str(value).upper()
            if value not in _VALIDATOR:
                raise ValueError(f"validator must be one of {sorted(_VALIDATOR)}")
        elif name == "browser":
            value = str(value).upper()
            if value not in _BROWSER:
                raise ValueError(f"browser must be one of {sorted(_BROWSER)}")
        elif name == "devil":
            value = str(value).upper()
            if value not in _DEVIL:
                raise ValueError(f"devil must be one of {sorted(_DEVIL)}")
        elif name == "evidence_score":
            value = str(value).upper()
            if value not in _EVIDENCE_SCORE:
                raise ValueError(f"evidence_score must be one of {sorted(_EVIDENCE_SCORE)}")
        elif name == "quality":
            value = int(value)
            if not 0 <= value <= 10:
                raise ValueError("quality must be 0..10")
        elif name == "evidence":
            existing = list(rec.get("evidence") or [])
            for ev in value:
                if ev not in existing:
                    existing.append(str(ev))
            value = existing
        rec[name] = value
    rec["updated_at"] = _now()
    data[key] = rec
    save(data)
    return rec


def evaluate(rec: dict, client_side: bool | None = None) -> list[str]:
    """Return list of failing reason(s); empty list = PASS."""
    problems: list[str] = []
    if not rec:
        return ["no gate record"]
    if str(rec.get("validator", "")).upper() != "PASS":
        problems.append(f"validator={rec.get('validator', 'missing')} (need PASS)")
    devil = str(rec.get("devil", "")).upper()
    if devil not in ("SURVIVES", "DOWNGRADE"):
        problems.append(f"devil={rec.get('devil', 'missing')} (need SURVIVES or DOWNGRADE)")
    if devil == "DOWNGRADE" and not rec.get("severity"):
        problems.append("devil=DOWNGRADE but final severity not recorded (--severity)")
    if str(rec.get("evidence_score", "")).upper() != "PASS":
        problems.append(f"evidence_score={rec.get('evidence_score', 'missing')} (need PASS)")
    try:
        quality = int(rec.get("quality", 0) or 0)
    except (TypeError, ValueError):
        quality = 0
    if quality < _MIN_QUALITY:
        problems.append(f"quality={quality} (need >= {_MIN_QUALITY})")
    cs = rec.get("client_side", False) if client_side is None else client_side
    if cs and str(rec.get("browser", "")).upper() != "CONFIRMED":
        problems.append(f"client-side finding needs browser=CONFIRMED (got {rec.get('browser', 'missing')})")
    ev = rec.get("evidence") or []
    if not ev:
        problems.append("no evidence paths recorded")
    else:
        missing = [p for p in ev if not Path(p).exists()]
        if missing:
            problems.append("evidence path(s) missing on disk: " + ", ".join(missing))
    return problems


def cmd_record(args) -> int:
    fields = {
        "title": args.title, "target": args.target, "severity": args.severity,
        "validator": args.validator, "browser": args.browser, "devil": args.devil,
        "quality": args.quality, "evidence_score": args.evidence_score,
        "evidence": args.evidence,
    }
    if args.client_side:
        fields["client_side"] = True
    if args.not_client_side:
        fields["client_side"] = False
    try:
        rec = record(_norm_key(args.key), **{k: v for k, v in fields.items() if v is not None})
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"gate recorded for {args.key}: " + ", ".join(
        f"{k}={v}" for k, v in rec.items() if k not in ("evidence", "updated_at")))
    return 0


def cmd_check(args) -> int:
    data = load()
    rec = data.get(args.key)
    if rec is None:
        print(f"FAIL: no gate record for {args.key} — run finding_gate.py record first")
        return 2
    problems = evaluate(rec, client_side=True if args.client_side else None)
    if problems:
        print(f"GATE: FAIL — {args.key}")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"GATE: PASS — {args.key}")
    print(f"  validator={rec.get('validator')} devil={rec.get('devil')} "
          f"quality={rec.get('quality')} evidence_score={rec.get('evidence_score')} "
          f"browser={rec.get('browser', 'n/a')}")
    return 0


def cmd_show(args) -> int:
    rec = load().get(args.key)
    if rec is None:
        print(f"no gate record for {args.key}")
        return 2
    print(json.dumps(rec, indent=2))
    return 0


def cmd_list(_args) -> int:
    data = load()
    if not data:
        print("no gate records.")
        return 0
    for key, rec in data.items():
        problems = evaluate(rec)
        state = "BLOCK" if problems else "PASS "
        print(f"{state} {key:<40} q={rec.get('quality', '-')} "
              f"v={rec.get('validator', '-')} d={rec.get('devil', '-')} ev={len(rec.get('evidence') or [])}")
    return 0


def cmd_clear(args) -> int:
    data = load()
    if args.key in data:
        del data[args.key]
        save(data)
        print(f"cleared {args.key}")
        return 0
    print(f"no gate record for {args.key}")
    return 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Deterministic finding-validation gate")
    sub = p.add_subparsers(dest="command")

    r = sub.add_parser("record", help="Record/merge gate results for a finding")
    r.add_argument("key")
    r.add_argument("--title")
    r.add_argument("--target")
    r.add_argument("--severity")
    r.add_argument("--validator", choices=sorted(_VALIDATOR))
    r.add_argument("--browser", choices=sorted(_BROWSER))
    r.add_argument("--devil", choices=sorted(_DEVIL))
    r.add_argument("--quality", type=int)
    r.add_argument("--evidence-score", dest="evidence_score", choices=sorted(_EVIDENCE_SCORE))
    r.add_argument("--client-side", action="store_true")
    r.add_argument("--not-client-side", action="store_true")
    r.add_argument("--evidence", action="append", default=None)

    c = sub.add_parser("check", help="Exit 0 only if every gate passes")
    c.add_argument("key")
    c.add_argument("--client-side", action="store_true")

    s = sub.add_parser("show", help="Show one gate record")
    s.add_argument("key")

    sub.add_parser("list", help="List gate records and status")

    cl = sub.add_parser("clear", help="Delete a gate record")
    cl.add_argument("key")

    return p


def main():
    args = build_parser().parse_args()
    if args.command == "record":
        rc = cmd_record(args)
    elif args.command == "check":
        rc = cmd_check(args)
    elif args.command == "show":
        rc = cmd_show(args)
    elif args.command == "list":
        rc = cmd_list(args)
    elif args.command == "clear":
        rc = cmd_clear(args)
    else:
        build_parser().print_help()
        rc = 0
    sys.exit(rc)


if __name__ == "__main__":
    main()
