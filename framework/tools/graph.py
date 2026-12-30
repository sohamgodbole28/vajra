#!/usr/bin/env python3
"""
graph.py — lightweight, rebuildable attack-surface knowledge graph (SQLite).

It is a *projection* of artifacts the framework already writes — it is NOT a
source of truth and holds no state the other tools don't:

    findings.json                               -> Finding nodes
    evidence/<host>/coverage/<class>.json       -> Coverage (host x class)
    .claude/agent-memory-local/brain/targets/*  -> Host / Tech / Endpoint
    brain/patterns/capability-graph.json        -> Capability nodes + ENABLES
    .autonomy-telemetry.json                    -> Class outcome stats
    evidence/gates.json                         -> Finding gate status / Evidence

Everything lives in one file: .claude/agent-memory-local/knowledge.db
(stdlib sqlite3, zero infrastructure, safe to delete — `graph.py sync` rebuilds).

Usage:
    python3 tools/graph.py sync
    python3 tools/graph.py stats
    python3 tools/graph.py untested [--host H] [--limit 15] [--class C]
    python3 tools/graph.py frontier
    python3 tools/graph.py siblings <endpoint-or-param>
    python3 tools/graph.py evidence-gaps
    python3 tools/graph.py show <id-or-substring>
    python3 tools/graph.py path <from> <to>
    python3 tools/graph.py export [--mermaid]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

BRAIN_DIR = Path(".claude/agent-memory-local/brain")
DB_PATH = Path(".claude/agent-memory-local/knowledge.db")
EVIDENCE_DIR = Path("evidence")
FINDINGS_PATH = Path("findings.json")
TELEMETRY_PATH = Path(".autonomy-telemetry.json")
GATES_PATH = Path("evidence/gates.json")

# Canonical classes (mirrors intel_engine.CANONICAL_VULN_CLASSES) with priors.
try:  # pragma: no cover - import path when run as a script
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from intel_engine import CANONICAL_VULN_CLASSES, DEFAULT_CLASS_PRIORS  # type: ignore
except Exception:  # pragma: no cover
    CANONICAL_VULN_CLASSES = {
        "idor", "xss", "ssrf", "sqli", "csrf", "rce", "ssti", "auth-bypass",
        "open-redirect", "graphql", "race-condition", "xxe", "file-upload",
        "info-disclosure", "cors", "oauth", "business-logic",
        "prototype-pollution", "deserialization", "lfi",
    }
    DEFAULT_CLASS_PRIORS = {c: 5.0 for c in CANONICAL_VULN_CLASSES}

# keyword -> canonical class (first match wins, order matters)
_CLASS_KEYWORDS: list[tuple[str, str]] = [
    ("prototype", "prototype-pollution"),
    ("deserial", "deserialization"),
    ("open redirect", "open-redirect"),
    ("open-redirect", "open-redirect"),
    ("redirect", "open-redirect"),
    ("business", "business-logic"),
    ("race", "race-condition"),
    ("toctou", "race-condition"),
    ("graphql", "graphql"),
    ("upload", "file-upload"),
    ("xxe", "xxe"),
    ("xml external", "xxe"),
    ("oauth", "oauth"),
    ("saml", "oauth"),
    ("jwt", "oauth"),
    ("oidc", "oauth"),
    ("ssti", "ssti"),
    ("template", "ssti"),
    ("sqli", "sqli"),
    ("sql injection", "sqli"),
    ("sql", "sqli"),
    ("ssrf", "ssrf"),
    ("csrf", "csrf"),
    ("cors", "cors"),
    ("xss", "xss"),
    ("cross-site scripting", "xss"),
    ("idor", "idor"),
    ("bola", "idor"),
    ("insecure direct", "idor"),
    ("traversal", "lfi"),
    ("lfi", "lfi"),
    ("command inject", "rce"),
    ("cmd", "rce"),
    ("rce", "rce"),
    ("auth bypass", "auth-bypass"),
    ("auth-bypass", "auth-bypass"),
    ("authentication", "auth-bypass"),
    ("info", "info-disclosure"),
    ("disclosure", "info-disclosure"),
    ("exposure", "info-disclosure"),
]

_STATUS_CONFIRMED = {"confirmed", "reported", "triaged", "resolved", "validated"}
_ENDPOINT_LINE = re.compile(
    r"^\[(?P<ts>[^\]]+)\]\s+\[(?P<status>[A-Z_]+)\]\s+(?P<ep>.+?)\s*(?:\((?P<cls>[^)]*)\))?\s*—\s*(?P<details>.*)$"
)
_PARAM_TOKEN = re.compile(r"\{[^}]+\}|:[A-Za-z_][A-Za-z0-9_]*|(?<=/)\d+(?=/|$)|\b[0-9a-f]{8}-[0-9a-f-]{27,}\b")


def canonical_class(text: str) -> str | None:
    if not text:
        return None
    t = text.strip().lower()
    if t in CANONICAL_VULN_CLASSES:
        return t
    for needle, cls in _CLASS_KEYWORDS:
        if needle in t:
            return cls
    return None


def endpoint_host(ep: str) -> str:
    m = re.match(r"^https?://([^/]+)", ep.strip())
    if m:
        return m.group(1)
    return ep.split("/")[0].split(":")[0]


def endpoint_path(ep: str) -> str:
    s = ep.strip()
    s = re.sub(r"^https?://[^/]+", "", s)
    return s or "/"


def path_skeleton(path: str) -> str:
    return _PARAM_TOKEN.sub("{*}", path.split("?")[0])


def param_names(path: str) -> set[str]:
    names = set()
    if "?" in path:
        for part in path.split("?", 1)[1].split("&"):
            if part:
                names.add(part.split("=", 1)[0].lower())
    for tok in _PARAM_TOKEN.findall(path.split("?")[0]):
        names.add(tok.strip("{}:").lower())
    return names


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


# ---------------------------------------------------------------------------
# Graph storage
# ---------------------------------------------------------------------------

def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE IF NOT EXISTS nodes (id TEXT PRIMARY KEY, type TEXT, label TEXT, props TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS edges (src TEXT, dst TEXT, type TEXT, props TEXT, PRIMARY KEY (src, dst, type))")
    return conn


def _nodes_and_edges(root: Path) -> tuple[dict, list]:
    nodes: dict[str, dict] = {}
    edges: list[tuple[str, str, str, dict]] = []

    def add_node(nid: str, ntype: str, label: str = "", props: dict | None = None):
        n = nodes.setdefault(nid, {"type": ntype, "label": label or nid, "props": {}})
        if props:
            n["props"].update(props)
        return nid

    def add_edge(src: str, dst: str, etype: str, props: dict | None = None):
        edges.append((src, dst, etype, props or {}))

    # --- seed canonical classes -------------------------------------------------
    for c in sorted(CANONICAL_VULN_CLASSES):
        add_node(f"class:{c}", "class", c, {"prior": DEFAULT_CLASS_PRIORS.get(c, 5.0)})

    # --- findings.json ----------------------------------------------------------
    raw = _read_json(FINDINGS_PATH, {})
    findings = raw.get("findings", []) if isinstance(raw, dict) else raw
    if isinstance(findings, dict):
        iter_findings = [dict(v, fingerprint=k) for k, v in findings.items()]
    else:
        iter_findings = findings or []
    for f in iter_findings:
        if not isinstance(f, dict):
            continue
        fp = str(f.get("fingerprint") or f.get("id") or f.get("title") or "unknown")
        title = str(f.get("title") or f.get("name") or f.get("template-id") or f.get("vulnerability") or fp)
        status = str(f.get("status") or "new").lower()
        sev = str(f.get("severity") or "")
        vt = str(f.get("vulnerability_type") or f.get("type") or f.get("vuln_class") or f.get("template-id") or title)
        url = str(f.get("url") or f.get("matched-at") or f.get("host") or f.get("asset") or f.get("target") or "")
        fid = add_node(f"finding:{fp}", "finding", title, {
            "fingerprint": fp, "title": title, "status": status, "severity": sev,
            "vuln_type": vt, "url": url,
        })
        cls = canonical_class(vt) or canonical_class(title)
        if cls:
            add_edge(fid, f"class:{cls}", "in_class")
        if url:
            host = endpoint_host(url)
            path = endpoint_path(url)
            eid = add_node(f"endpoint:{host}{path}", "endpoint", f"{host}{path}", {"host": host, "path": path})
            add_node(f"host:{host}", "host", host)
            add_edge(eid, f"host:{host}", "on_host")
            add_edge(fid, eid, "at")
        for ev in f.get("evidence") or []:
            evid = add_node(f"evidence:{ev}", "evidence", str(ev), {"path": str(ev)})
            add_edge(fid, evid, "supported_by")

    # --- coverage records (evidence/<host>/coverage/<class>.json) --------------
    for rec_path in sorted(EVIDENCE_DIR.glob("*/coverage/*.json")) if EVIDENCE_DIR.exists() else []:
        rec = _read_json(rec_path, None)
        if not isinstance(rec, dict):
            continue
        host = str(rec.get("host") or rec_path.parent.parent.name)
        cls = canonical_class(str(rec.get("class") or rec_path.stem))
        if not cls:
            continue
        eid = add_node(f"class:{cls}", "class", cls)
        hid = add_node(f"host:{host}", "host", host)
        ev = rec.get("evidence")
        props = {
            "attempts": rec.get("attempts", 0),
            "kind": rec.get("kind", "dispatched"),
            "surface_status": rec.get("surface_status", ""),
            "blocker": rec.get("blocker", ""),
            "evidence": ev or "",
            "record": str(rec_path),
        }
        add_edge(eid, hid, "tested_on", props)
        if ev:
            evid = add_node(f"evidence:{ev}", "evidence", str(ev), {"path": str(ev)})
            add_edge(hid, evid, "has_evidence")

    # --- brain target files -----------------------------------------------------
    targets_dir = BRAIN_DIR / "targets"
    for tf in sorted(targets_dir.glob("*.md")) if targets_dir.exists() else []:
        text = tf.read_text(errors="replace")
        m = re.search(r"^target:\s*(.+)$", text, re.MULTILINE)
        target = (m.group(1).strip() if m else tf.stem.replace("-", "."))
        hid = add_node(f"host:{target}", "host", target, {"target_file": str(tf)})

        # Tech stack
        sec = re.search(r"^## Tech Stack\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
        if sec:
            for line in sec.group(1).splitlines():
                line = line.strip().lstrip("-").strip()
                if not line or "not yet identified" in line.lower():
                    continue
                val = line.split(":", 1)[1].strip() if ":" in line else line
                for item in [v.strip().lower() for v in val.split(",") if v.strip()]:
                    tid = add_node(f"tech:{item}", "tech", item)
                    add_edge(hid, tid, "runs")

        # Tested Endpoints (structured, from `brain.py endpoint`)
        sec = re.search(r"^## Tested Endpoints\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
        if sec:
            for line in sec.group(1).splitlines():
                mm = _ENDPOINT_LINE.match(line.strip())
                if not mm:
                    continue
                ep = mm.group("ep").strip()
                if re.match(r"^https?://", ep):
                    ep_host = endpoint_host(ep)
                    path = endpoint_path(ep)
                else:
                    ep_host = target
                    path = ep if ep.startswith("/") else "/" + ep
                eid = add_node(f"endpoint:{ep_host}{path}", "endpoint", f"{ep_host}{path}",
                               {"host": ep_host, "path": path})
                add_edge(eid, f"host:{ep_host}", "on_host")
                cls = canonical_class(mm.group("cls") or "")
                if cls:
                    add_edge(f"class:{cls}", eid, "tested_on",
                             {"status": mm.group("status"), "source": "brain-endpoint"})

        # Tested Vectors (prose sections: ### XSS / - [STATUS] detail)
        sec = re.search(r"^## Tested Vectors\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
        if sec:
            current = None
            for line in sec.group(1).splitlines():
                h = re.match(r"^###\s+(.+)$", line.strip())
                if h:
                    current = h.group(1).strip()
                    continue
                v = re.match(r"^\s*-\s*\[(CONFIRMED|EXHAUSTED|ACTIVE|PARTIAL)\]\s*(.+)$", line)
                if v and current:
                    cls = canonical_class(current)
                    if cls:
                        add_edge(f"class:{cls}", hid, "tested_on", {
                            "status": v.group(1).lower(),
                            "source": "brain-vector",
                            "detail": v.group(2).strip()[:300],
                        })

    # --- capability graph -------------------------------------------------------
    cap = _read_json(BRAIN_DIR / "patterns" / "capability-graph.json", {})
    for key, node in (cap.get("nodes") or {}).items():
        label = str(node.get("label") or key)
        obs = node.get("observations") or []
        max_conf = max([float(o.get("confidence", 0)) for o in obs] or [0])
        cid = add_node(f"cap:{key}", "capability", label, {
            "key": key, "observations": len(obs), "confidence": max_conf,
            "targets": sorted({o.get("target", "") for o in obs if o.get("target")}),
        })
        for o in obs:
            tgt = o.get("target")
            if tgt and o.get("source"):
                fid = add_node(f"finding:{o.get('source')}", "finding", str(o.get("source")))
                add_edge(fid, cid, "yields")
    for e in cap.get("edges") or []:
        add_edge(f"cap:{e.get('from')}", f"cap:{e.get('to')}", "enables", {
            "confidence": e.get("confidence", 0), "target": e.get("target", ""),
            "details": e.get("details", ""),
        })

    # --- telemetry --------------------------------------------------------------
    tel = _read_json(TELEMETRY_PATH, {})
    for cls_raw, stats in (tel.get("by_class") or {}).items():
        cls = canonical_class(str(cls_raw))
        if not cls or not isinstance(stats, dict):
            continue
        add_node(f"class:{cls}", "class", cls, {
            "attempts": stats.get("attempts", 0),
            "confirmed": stats.get("confirmed", 0),
            "killed": stats.get("killed", 0),
            "elapsed_minutes": stats.get("elapsed_minutes", 0),
        })

    # --- deterministic gate records (evidence/gates.json) ----------------------
    gates = _read_json(GATES_PATH, {})
    for key, rec in (gates.items() if isinstance(gates, dict) else []):
        if key.startswith("_") or not isinstance(rec, dict):
            continue
        fid = add_node(f"finding:{key}", "finding", str(rec.get("title") or key), {
            "fingerprint": key,
            "gates": {k: rec.get(k) for k in ("validator", "browser", "devil", "quality", "evidence_score", "client_side")},
        })
        for ev in rec.get("evidence") or []:
            evid = add_node(f"evidence:{ev}", "evidence", str(ev), {"path": str(ev)})
            add_edge(fid, evid, "supported_by")

    return nodes, edges


# ---------------------------------------------------------------------------
# sync
# ---------------------------------------------------------------------------

def sync(db_path: Path = DB_PATH) -> tuple[int, int]:
    nodes, edges = _nodes_and_edges(Path.cwd())
    tmp = db_path.with_suffix(".db.tmp")
    if tmp.exists():
        tmp.unlink()
    conn = _connect(tmp)
    with conn:
        for nid, n in nodes.items():
            conn.execute(
                "INSERT OR REPLACE INTO nodes(id, type, label, props) VALUES (?,?,?,?)",
                (nid, n["type"], n["label"], json.dumps(n["props"])),
            )
        for src, dst, etype, props in edges:
            conn.execute(
                "INSERT OR REPLACE INTO edges(src, dst, type, props) VALUES (?,?,?,?)",
                (src, dst, etype, json.dumps(props)),
            )
    conn.close()
    os.replace(tmp, db_path)
    return len(nodes), len(edges)


def _source_files(root: Path) -> list[Path]:
    """Files whose changes make knowledge.db stale."""
    fs: list[Path] = []
    for rel in ("findings.json", ".autonomy-telemetry.json", "evidence/gates.json"):
        f = root / rel
        if f.exists():
            fs.append(f)
    ev = root / "evidence"
    if ev.is_dir():
        fs.extend(ev.glob("*/coverage/*.json"))
    brain = root / ".claude" / "agent-memory-local" / "brain"
    if (brain / "targets").is_dir():
        fs.extend((brain / "targets").glob("*.md"))
    cg = brain / "patterns" / "capability-graph.json"
    if cg.exists():
        fs.append(cg)
    return fs


def is_stale(db_path: Path = DB_PATH) -> bool:
    """True when the DB is missing or older than any source artifact."""
    if not db_path.exists():
        return True
    try:
        db_m = db_path.stat().st_mtime
    except OSError:
        return True
    for f in _source_files(Path.cwd()):
        try:
            if f.stat().st_mtime > db_m:
                return True
        except OSError:
            continue
    return False


def ensure_fresh(db_path: Path = DB_PATH) -> bool:
    """Auto-refresh the projection if any source changed. Returns True if synced.

    This is what makes the graph self-updating: queries call it on read, and
    brain.py / coverage_record.py / finding_gate.py call sync() on write, so
    agents never have to remember a manual `graph.py sync`.
    """
    if not is_stale(db_path):
        return False
    try:
        n, e = sync(db_path)
        print(f"↻ graph auto-refreshed ({n} nodes, {e} edges)", file=sys.stderr)
        return True
    except Exception as exc:  # pragma: no cover - never block a query on rebuild
        print(f"warning: graph auto-refresh failed: {exc}", file=sys.stderr)
        return False


def _read_mod():
    """Return a module namespace for workspace-relative reads (tests patch cwd)."""
    return Path.cwd()


def _load(db_path: Path = DB_PATH):
    if not db_path.exists():
        print("no knowledge graph yet — run: graph.py sync", file=sys.stderr)
        sys.exit(2)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def _rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


# ---------------------------------------------------------------------------
# queries
# ---------------------------------------------------------------------------

def q_stats(conn) -> int:
    print("📊 Knowledge graph")
    print("=" * 50)
    for r in _rows(conn, "SELECT type, COUNT(*) c FROM nodes GROUP BY type ORDER BY c DESC"):
        print(f"  {r['type']:<12} {r['c']}")
    for r in _rows(conn, "SELECT type, COUNT(*) c FROM edges GROUP BY type ORDER BY c DESC"):
        print(f"  e/{r['type']:<10} {r['c']}")
    return 0


def q_untested(conn, host: str | None, limit: int, only_class: str | None) -> int:
    """Endpoints x classes with no per-endpoint OR per-host coverage record."""
    endpoints = _rows(conn, "SELECT id, label, props FROM nodes WHERE type='endpoint'")
    if not endpoints:
        print("no endpoints recorded. Run `brain.py endpoint <target> <endpoint> <status> <class>` "
              "or add URLs to findings.json, then `graph.py sync`.")
        return 0
    classes = sorted(CANONICAL_VULN_CLASSES)
    if only_class:
        c = canonical_class(only_class) or only_class
        classes = [c] if c in CANONICAL_VULN_CLASSES else []

    # host-level coverage (coverage records)
    host_cov = {}
    for r in _rows(conn, "SELECT src, dst FROM edges WHERE type='tested_on'"):
        if r["src"].startswith("class:") and r["dst"].startswith("host:"):
            host_cov.setdefault(r["dst"][5:], set()).add(r["src"][6:])
    # endpoint-level coverage (brain endpoint / gates)
    ep_cov = {}
    for r in _rows(conn, "SELECT src, dst FROM edges WHERE type='tested_on' AND dst LIKE 'endpoint:%'"):
        ep_cov.setdefault(r["dst"], set()).add(r["src"][6:])
    # confirmed classes per host (bonus weight — proven class surface)
    host_confirmed = {}
    for r in _rows(conn, """SELECT e1.dst AS ep, e2.dst AS cls FROM edges e1
                             JOIN edges e2 ON e1.src=e2.src AND e1.type='at' AND e2.type='in_class'
                             JOIN nodes n ON n.id=e1.src AND n.type='finding'
                             WHERE json_extract(n.props,'$.status') IN ('confirmed','reported','triaged')"""):
        h = endpoint_host(r["ep"].split(":", 1)[1])
        host_confirmed.setdefault(h, set()).add(r["cls"][6:])

    rows = []
    for ep in endpoints:
        props = json.loads(ep["props"] or "{}")
        eh = props.get("host") or endpoint_host(ep["label"])
        if host and host.lower() not in eh.lower():
            continue
        path = props.get("path") or endpoint_path(ep["label"])
        weight = 1.0
        if param_names(path) or "{" in path:
            weight *= 2.0
        if re.search(r"(^|/)(upload|import|admin|export|share|billing|pay|webhook|invite|callback|token|reset)", path, re.I):
            weight *= 1.5
        for cls in classes:
            if cls in ep_cov.get(ep["id"], set()):
                continue
            if cls in host_cov.get(eh, set()):
                continue
            prior = float(DEFAULT_CLASS_PRIORS.get(cls, 5.0))
            if cls in host_confirmed.get(eh, set()):
                prior *= 1.5
            rows.append((prior * weight, ep["label"], eh, path, cls, prior, weight))
    rows.sort(key=lambda r: -r[0])
    if not rows:
        print("nothing untested for the current endpoints/classes.")
        return 0
    print(f"🎯 Untested endpoint × class ({len(rows)} candidates, top {min(limit, len(rows))})")
    print(f"{'score':>6}  {'class':<16} {'endpoint':<55} reason")
    for score, label, eh, path, cls, prior, weight in rows[:limit]:
        print(f"{score:6.1f}  {cls:<16} {label[:55]:<55} prior={prior:.0f} weight={weight:.1f}")
    return 0


def q_frontier(conn) -> int:
    """Confirmed findings -> candidate next links (chain anchors) + capability edges."""
    print("⛓  Chain frontier")
    print("=" * 60)
    try:
        import chain_plan as cp
        anchors = getattr(cp, "ANCHORS_BY_CLASS", {})
    except Exception:
        anchors = {}

    confirmed = _rows(conn, """SELECT n.id, n.label, n.props FROM nodes n WHERE n.type='finding'
                               AND json_extract(n.props,'$.status') IN ('confirmed','reported','triaged','validated')""")
    if not confirmed:
        print("  no confirmed findings yet — prove one first (graph.py untested).")
    for f in confirmed:
        props = json.loads(f["props"] or "{}")
        cls = canonical_class(props.get("vuln_type", "")) or canonical_class(props.get("title", ""))
        print(f"\n• [{props.get('severity','?')}] {props.get('title', f['label'])}  ({cls or 'unclassified'})")
        if cls and cls in anchors:
            for desc, agent in anchors[cls][:3]:
                print(f"    → {desc}  [{agent}]")

    caps = _rows(conn, "SELECT src, dst, props FROM edges WHERE type='enables'")
    if caps:
        print("\n  Capability edges (cap A → cap B):")
        for c in caps:
            print(f"    {c['src'][4:]}  →  {c['dst'][4:]}   ({json.loads(c['props'] or '{}').get('confidence','?')})")
    elif not confirmed:
        print("  no capability edges recorded yet (`brain.py capability <t> '<cap>' --from-capability ...`).")
    return 0


def q_siblings(conn, needle: str) -> int:
    """Endpoints sharing path skeleton / parameter names / host with `needle`."""
    endpoints = _rows(conn, "SELECT id, label, props FROM nodes WHERE type='endpoint'")
    if not endpoints:
        print("no endpoints recorded.")
        return 0
    needle_path = endpoint_path(needle)
    needle_host = endpoint_host(needle)
    needle_skel = path_skeleton(needle_path)
    needle_params = param_names(needle_path)

    hits = []
    for ep in endpoints:
        props = json.loads(ep["props"] or "{}")
        path = props.get("path") or endpoint_path(ep["label"])
        eh = props.get("host") or endpoint_host(ep["label"])
        reasons = []
        if needle_skel and path_skeleton(path) == needle_skel and path != needle_path:
            reasons.append("same path skeleton")
        shared = param_names(path) & needle_params if needle_params else set()
        if shared:
            reasons.append("shared param: " + ",".join(sorted(shared)))
        if eh == needle_host:
            reasons.append("same host")
        if reasons:
            hits.append((len(reasons), ep["label"], reasons))
    hits.sort(key=lambda h: -h[0])
    if not hits:
        print(f"no related endpoints for {needle}")
        return 0
    print(f"🔗 Siblings of {needle} ({len(hits)})")
    for _, label, reasons in hits[:30]:
        print(f"  {label:<60} {', '.join(reasons)}")
    return 0


def _confirmed_facts(conn):
    """Confirmed/reported findings -> (by endpoint id, by host, classes, skeleton/params)."""
    confirmed = _rows(conn, """SELECT n.id, n.props FROM nodes n WHERE n.type='finding'
                               AND json_extract(n.props,'$.status') IN ('confirmed','reported','triaged','validated')""")
    by_ep: dict[str, set[str]] = {}
    by_host: dict[str, set[str]] = {}
    classes: set[str] = set()
    skels: set[str] = set()
    params: set[str] = set()
    titles: dict[str, str] = {}
    for f in confirmed:
        props = json.loads(f["props"] or "{}")
        titles[f["id"]] = props.get("title", f["id"])
        cls = canonical_class(props.get("vuln_type", "")) or canonical_class(props.get("title", ""))
        if cls:
            classes.add(cls)
        for e in _rows(conn, "SELECT src, dst, type FROM edges WHERE src=?", (f["id"],)):
            if e["type"] == "at":
                ep_id = e["dst"]
                by_ep.setdefault(ep_id, set())
                if cls:
                    by_ep[ep_id].add(cls)
                ep_path = endpoint_path(ep_id.split(":", 1)[1]) if ":" in ep_id else endpoint_path(ep_id)
                skels.add(path_skeleton(ep_path))
                params |= param_names(ep_path)
            elif e["type"] == "in_class":
                pass
    return by_ep, by_host, classes, skels, params, titles


def q_strike(conn, host: str | None, limit: int) -> int:
    """Weakest links & strike points: ranked untested endpoint×class + replay candidates."""
    endpoints = _rows(conn, "SELECT id, label, props FROM nodes WHERE type='endpoint'")
    if not endpoints:
        print("no endpoints yet — record some with `brain.py endpoint <target> <path> <status> --vuln-class <class>`")
        return 0
    by_ep, _by_host, _classes, cf_skels, cf_params, cf_titles = _confirmed_facts(conn)

    host_cov: dict[str, set[str]] = {}
    for r in _rows(conn, "SELECT src, dst FROM edges WHERE type='tested_on'"):
        if r["src"].startswith("class:") and r["dst"].startswith("host:"):
            host_cov.setdefault(r["dst"][5:], set()).add(r["src"][6:])
    ep_cov: dict[str, set[str]] = {}
    for r in _rows(conn, "SELECT src, dst FROM edges WHERE type='tested_on' AND dst LIKE 'endpoint:%'"):
        ep_cov.setdefault(r["dst"], set()).add(r["src"][6:])

    classes = sorted(CANONICAL_VULN_CLASSES)
    rows = []
    replay = []
    for ep in endpoints:
        props = json.loads(ep["props"] or "{}")
        eh = props.get("host") or endpoint_host(ep["label"])
        if host and host.lower() not in eh.lower():
            continue
        path = props.get("path") or endpoint_path(ep["label"])
        skel = path_skeleton(path)
        pnames = param_names(path)
        weight = 1.0
        if pnames or "{" in path:
            weight *= 2.0
        if re.search(r"(^|/)(upload|import|admin|export|share|billing|pay|webhook|invite|callback|token|reset)", path, re.I):
            weight *= 1.5
        shared = sorted(pnames & cf_params) if cf_params else []
        sibling = skel in cf_skels and skel not in ("", "/")
        bonus = 0.0
        reasons = []
        if sibling:
            bonus += 25.0; reasons.append("sibling-replay")
        if shared:
            bonus += 15.0; reasons.append("shared-param:" + ",".join(shared))
        for cls in classes:
            if cls in ep_cov.get(ep["id"], set()) or cls in host_cov.get(eh, set()):
                continue
            prior = float(DEFAULT_CLASS_PRIORS.get(cls, 5.0))
            if cls in by_ep.get(ep["id"], set()):
                reasons_c = reasons + ["confirmed-class"]
            else:
                reasons_c = list(reasons)
            rows.append((prior * weight + bonus, ep["label"], eh, path, cls, prior, weight, bonus, reasons_c))

        # replay candidates: this endpoint shares skeleton/params with a confirmed endpoint
        if ep["id"] not in by_ep and (sibling or shared):
            for cf_id, cf_classes in by_ep.items():
                cf_path = endpoint_path(cf_id.split(":", 1)[1]) if ":" in cf_id else endpoint_path(cf_id)
                if path_skeleton(cf_path) == skel or (param_names(cf_path) & pnames):
                    replay.append((ep["label"], sorted(cf_classes), cf_id, cf_titles.get(cf_id, "")))
                    break

    rows.sort(key=lambda r: -r[0])
    print(f"🎯 Strike points{' — ' + host if host else ''}")
    print("=" * 62)
    if rows:
        print(f"{'score':>6}  {'class':<18} {'endpoint':<50} reason")
        for score, label, eh, path, cls, prior, weight, bonus, reasons_c in rows[:limit]:
            why = f"prior={prior:.0f} weight={weight:.1f}" + (f" bonus=+{bonus:.0f}" if bonus else "")
            if reasons_c:
                why += " " + ",".join(reasons_c)
            print(f"{score:6.1f}  {cls:<18} {label[:50]:<50} {why}")
    else:
        print("  no untested endpoint×class candidates (everything covered or no endpoints)")

    if replay:
        print("\n↩ replay candidates (share skeleton/params with a confirmed finding):")
        seen = set()
        for label, cf_classes, cf_id, title in replay:
            if label in seen:
                continue
            seen.add(label)
            print(f"  {label:<55} ← replay {cf_classes or ['?']} on {title[:40]}")

    caps = _rows(conn, "SELECT src, dst FROM edges WHERE type='enables'")
    if caps:
        print(f"\n⛓  capability edges: {len(caps)} (run `graph.py frontier` for next-link detail)")
    return 0


def q_brief(conn, host: str | None, limit: int) -> int:
    """One-screen, graph-derived brief: state for the next decision."""
    n_nodes = _rows(conn, "SELECT COUNT(*) c FROM nodes")[0]["c"]
    n_edges = _rows(conn, "SELECT COUNT(*) c FROM edges")[0]["c"]
    confirmed = _rows(conn, """SELECT COUNT(*) c FROM nodes n WHERE n.type='finding'
                               AND json_extract(n.props,'$.status') IN ('confirmed','reported','triaged','validated')""")[0]["c"]
    print("🧭 Vajra graph brief" + (f" — {host}" if host else ""))
    print("=" * 62)
    print(f"  graph: {n_nodes} nodes / {n_edges} edges  |  confirmed findings: {confirmed}")
    print()
    q_strike(conn, host, max(5, limit))
    print()
    q_frontier(conn)
    print()
    q_evidence_gaps(conn)
    print()
    print("Next: pick the top strike point, record the test with `brain.py endpoint <target> <path> <status> --vuln-class <class>`,")
    print("      then re-run `graph.py strike` (the graph auto-refreshes from your notes).")
    return 0


def _gates_complete(rec: dict, client_side: bool = False) -> list[str]:
    missing = []
    if str(rec.get("validator", "")).upper() not in ("PASS",):
        missing.append("validator")
    if str(rec.get("devil", "")).upper() not in ("SURVIVES", "DOWNGRADE"):
        missing.append("devil")
    if str(rec.get("evidence_score", "")).upper() not in ("PASS",):
        missing.append("evidence_score")
    try:
        q = int(rec.get("quality", 0) or 0)
    except (TypeError, ValueError):
        q = 0
    if q < 7:
        missing.append("quality>=7")
    if client_side and str(rec.get("browser", "")).upper() != "CONFIRMED":
        missing.append("browser")
    return missing


def q_evidence_gaps(conn) -> int:
    """Confirmed findings lacking evidence or a complete deterministic gate record."""
    confirmed = _rows(conn, """SELECT id, label, props FROM nodes n WHERE type='finding'
                               AND json_extract(props,'$.status') IN ('confirmed','reported','triaged','validated')""")
    if not confirmed:
        print("no confirmed findings — nothing to gate.")
        return 0
    gaps = 0
    for f in confirmed:
        fp = f["id"][8:]
        props = json.loads(f["props"] or "{}")
        ev = _rows(conn, "SELECT COUNT(*) c FROM edges WHERE src=? AND type='supported_by'", (f["id"],))[0]["c"]
        gates = props.get("gates") or {}
        missing = _gates_complete(gates, bool(gates.get("client_side")))
        problems = []
        if ev == 0:
            problems.append("no evidence linked")
        if missing:
            problems.append("missing gates: " + ",".join(missing))
        if problems:
            gaps += 1
            print(f"⚠  {props.get('title', f['label'])}")
            print(f"     {fp} : {'; '.join(problems)}")
    if not gaps:
        print("ok — every confirmed finding has evidence and a complete gate record.")
    else:
        print(f"\n{gaps} finding(s) blocked from report. Record gates with `finding_gate.py record <key> ...`")
    return 0


def q_show(conn, needle: str) -> int:
    rows = _rows(conn, "SELECT id, type, label, props FROM nodes WHERE id LIKE ? OR label LIKE ?",
                 (f"%{needle}%", f"%{needle}%"))
    if not rows:
        print(f"no node matching {needle}")
        return 1
    for r in rows[:5]:
        print(f"\n[{r['type']}] {r['id']}")
        print(f"  label: {r['label']}")
        for k, v in json.loads(r["props"] or "{}").items():
            print(f"  {k}: {v}")
        for e in _rows(conn, "SELECT src, dst, type FROM edges WHERE src=? OR dst=?", (r["id"], r["id"])):
            other = e["dst"] if e["src"] == r["id"] else e["src"]
            arrow = "-->" if e["src"] == r["id"] else "<--"
            print(f"  {arrow} {e['type']}: {other}")
    return 0


def q_path(conn, a: str, b: str) -> int:
    from collections import deque
    adj: dict[str, set[str]] = {}
    for e in _rows(conn, "SELECT src, dst FROM edges"):
        adj.setdefault(e["src"], set()).add(e["dst"])
        adj.setdefault(e["dst"], set()).add(e["src"])
    starts = [n for n in adj if a.lower() in n.lower()]
    ends = [n for n in adj if b.lower() in n.lower()]
    for s in starts:
        q = deque([[s]])
        seen = {s}
        while q:
            path = q.popleft()
            if path[-1] in ends:
                print(" ↔ ".join(path))
                return 0
            for nxt in adj.get(path[-1], ()):
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(path + [nxt])
    print(f"no path between {a} and {b}")
    return 1


def q_export(conn, mermaid: bool) -> int:
    if mermaid:
        print("graph LR")
        for e in _rows(conn, "SELECT src, dst, type FROM edges LIMIT 300"):
            print(f'  {re.sub(r"[^A-Za-z0-9_]", "_", e["src"])}["{e["src"]}[{e["type"]}]] --> {re.sub(r"[^A-Za-z0-9_]", "_", e["dst"])}["{e["dst"]}"]')
    else:
        nodes = _rows(conn, "SELECT id, type, label, props FROM nodes")
        edges = _rows(conn, "SELECT src, dst, type, props FROM edges")
        print(json.dumps({"nodes": nodes, "edges": edges}, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Attack-surface knowledge graph (SQLite projection)")
    sub = p.add_subparsers(dest="command")

    s = sub.add_parser("sync", help="Rebuild knowledge.db from framework artifacts")
    s.add_argument("--db", default=str(DB_PATH))

    sub.add_parser("stats", help="Node/edge counts")

    u = sub.add_parser("untested", help="Ranked untested endpoint x class candidates")
    u.add_argument("--host")
    u.add_argument("--limit", type=int, default=15)
    u.add_argument("--class", dest="only_class")

    sub.add_parser("frontier", help="Chain frontier from confirmed findings + capabilities")
    sub.add_parser("evidence-gaps", help="Confirmed findings missing evidence/gates")

    st = sub.add_parser("strike", help="Weakest links & strike points (ranked untested + replay)")
    st.add_argument("--host")
    st.add_argument("--limit", type=int, default=12)

    br = sub.add_parser("brief", help="One-screen graph brief (strike + frontier + evidence gaps)")
    br.add_argument("--host")
    br.add_argument("--limit", type=int, default=12)

    sb = sub.add_parser("siblings", help="Endpoints related to an endpoint/param")
    sb.add_argument("needle")

    sh = sub.add_parser("show", help="Show a node and its edges")
    sh.add_argument("needle")

    pa = sub.add_parser("path", help="Shortest path between two nodes")
    pa.add_argument("a")
    pa.add_argument("b")

    ex = sub.add_parser("export", help="Export graph as JSON or Mermaid")
    ex.add_argument("--mermaid", action="store_true")

    return p


def main():
    args = build_parser().parse_args()
    if args.command == "sync":
        n, e = sync(Path(args.db))
        print(f"graph synced: {n} nodes, {e} edges -> {args.db}")
        return
    if not args.command:
        build_parser().print_help()
        return
    ensure_fresh()          # self-updating: rebuild if any source artifact changed
    conn = _load()
    try:
        if args.command == "stats":
            rc = q_stats(conn)
        elif args.command == "untested":
            rc = q_untested(conn, args.host, args.limit, args.only_class)
        elif args.command == "frontier":
            rc = q_frontier(conn)
        elif args.command == "strike":
            rc = q_strike(conn, args.host, args.limit)
        elif args.command == "brief":
            rc = q_brief(conn, args.host, args.limit)
        elif args.command == "siblings":
            rc = q_siblings(conn, args.needle)
        elif args.command == "evidence-gaps":
            rc = q_evidence_gaps(conn)
        elif args.command == "show":
            rc = q_show(conn, args.needle)
        elif args.command == "path":
            rc = q_path(conn, args.a, args.b)
        elif args.command == "export":
            rc = q_export(conn, args.mermaid)
        else:
            build_parser().print_help()
            rc = 1
    finally:
        conn.close()
    if rc:
        sys.exit(rc)


if __name__ == "__main__":
    main()
