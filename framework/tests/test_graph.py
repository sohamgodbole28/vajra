"""Tests for graph.py (SQLite attack-surface projection) and finding_gate.py."""
from __future__ import annotations

import json
from pathlib import Path

from tools import graph, finding_gate


def _mk_workspace(root: Path) -> None:
    brain = root / ".claude/agent-memory-local/brain"
    (brain / "targets").mkdir(parents=True)
    (brain / "patterns").mkdir(parents=True)
    (brain / "targets" / "demo-com.md").write_text(
        "---\ntarget: demo.com\n---\n# demo.com\n\n"
        "## Tech Stack\n- Server: nginx\n- Framework: django\n\n"
        "## Tested Endpoints\n"
        "[2026-01-01] [TESTED] /api/users/{id} (idor) — 403 on other user\n"
        "[2026-01-01] [ACTIVE] /api/preview?url=http://x (ssrf) — reachable\n"
    )
    (root / "findings.json").write_text(json.dumps({
        "findings": {
            "fp1": {"title": "IDOR on /api/users", "severity": "high",
                    "status": "confirmed", "vulnerability_type": "idor",
                    "url": "https://demo.com/api/users/2"},
        }
    }))
    cov = root / "evidence" / "demo.com" / "coverage"
    cov.mkdir(parents=True)
    (cov / "xss.json").write_text(json.dumps({
        "host": "demo.com", "class": "xss", "attempts": 25, "kind": "dispatched",
        "evidence": "evidence/demo.com/coverage/xss-attempts.jsonl",
    }))
    (root / "evidence" / "demo.com" / "coverage" / "xss-attempts.jsonl").write_text("{}\n")


def test_canonical_class() -> None:
    assert graph.canonical_class("SSTI in Django template") == "ssti"
    assert graph.canonical_class("idor") == "idor"
    assert graph.canonical_class("totally-unknown") is None


def test_get_or_build_and_queries(tmp_path, monkeypatch, capsys) -> None:
    _mk_workspace(tmp_path)
    monkeypatch.chdir(tmp_path)

    n, e = graph.sync()
    assert n > 0 and e > 0
    assert (tmp_path / ".claude/agent-memory-local/knowledge.db").exists()

    conn = graph._load()
    try:
        rows = graph._rows(conn, "SELECT id FROM nodes WHERE id LIKE 'endpoint:%'")
        ids = {r["id"] for r in rows}
        assert any("demo.com/api/users/{id}" in i for i in ids)
        assert any("demo.com/api/preview" in i for i in ids)

        # untested: the SSRF endpoint with a URL param is a candidate for
        # other classes, but host-level xss coverage excludes xss.
        graph.q_untested(conn, "demo.com", 50, None)
        out = capsys.readouterr().out
        assert "idor" in out
        # host-level xss coverage excludes xss as a candidate row
        for line in out.splitlines():
            assert " xss " not in line

        graph.q_evidence_gaps(conn)
        gap_out = capsys.readouterr().out
        assert "no evidence linked" in gap_out

        graph.q_siblings(conn, "demo.com/api/users/{id}")
        sib_out = capsys.readouterr().out
        assert "api/preview" in sib_out or "api/users" in sib_out
    finally:
        conn.close()


def test_finding_gate_blocks_then_passes(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    ev = tmp_path / "evidence" / "poc.txt"
    ev.parent.mkdir(parents=True)
    ev.write_text("marker")

    rec = finding_gate.record("fp1", validator="PASS")
    assert finding_gate.evaluate(rec)  # many gates missing

    rec = finding_gate.record(
        "fp1", validator="PASS", devil="SURVIVES", quality=8,
        evidence_score="PASS", evidence=[str(ev)],
    )
    assert finding_gate.evaluate(rec) == []

    # client-side requires browser=CONFIRMED
    assert finding_gate.evaluate(rec, client_side=True)
    rec = finding_gate.record("fp1", browser="CONFIRMED")
    assert finding_gate.evaluate(rec, client_side=True) == []

    # missing evidence file on disk fails
    rec = finding_gate.record("fp1", evidence=[str(tmp_path / "nope.png")])
    assert finding_gate.evaluate(rec)


from tools import plan  # noqa: E402


def test_plan_lifecycle(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    plan.PLAN_PATH = tmp_path / ".claude/agent-memory-local/plan.json"
    p = plan.load()
    o = plan.add(p, "demo.com", "ssrf", "probe /api/preview", budget_min=20)
    plan.save(p)
    assert o["id"] == 1
    p = plan.load()
    assert p["objectives"][0]["status"] == "pending"
    o2 = plan.add(p, "demo.com", "idor", "test /api/users", budget_min=15)
    plan.save(p)
    assert o2["id"] == 2


def test_brain_write_autosyncs_graph(tmp_path, monkeypatch) -> None:
    from tools import brain
    monkeypatch.chdir(tmp_path)
    brain_dir = tmp_path / ".claude/agent-memory-local/brain"
    brain.init_brain(brain_dir)
    brain.record_endpoint(brain_dir, "demo.com", "/api/users/{id}", "tested", "idor", "403")
    # brain.record_endpoint must refresh knowledge.db without a manual graph.py sync
    assert (tmp_path / ".claude/agent-memory-local/knowledge.db").exists()


def test_query_autorefresh_and_strike(tmp_path, monkeypatch, capsys) -> None:
    from tools import brain
    monkeypatch.chdir(tmp_path)
    brain_dir = tmp_path / ".claude/agent-memory-local/brain"
    brain.init_brain(brain_dir)
    brain.record_endpoint(brain_dir, "demo.com", "/api/users/{id}", "tested", "idor", "403")
    (tmp_path / "findings.json").write_text(json.dumps({"findings": {"fp1": {
        "fingerprint": "fp1", "title": "IDOR /api/users/{id}", "severity": "high",
        "status": "confirmed", "vulnerability_type": "idor",
        "url": "https://demo.com/api/users/{id}"}}}))
    assert graph.is_stale() is True        # findings.json changed after last write
    assert graph.ensure_fresh() is True    # read path refreshes automatically
    conn = graph._load()
    try:
        graph.q_strike(conn, "demo.com", 10)
        out = capsys.readouterr().out
        assert "Strike points" in out
        graph.q_brief(conn, "demo.com", 3)
        assert "Vajra graph brief" in capsys.readouterr().out
    finally:
        conn.close()
