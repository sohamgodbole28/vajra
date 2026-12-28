"""Tests for intake.py (chat-scope -> workspace state)."""
from __future__ import annotations

import json

from tools import intake


def test_intake_creates_state(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(intake.plan_mod, "PLAN_PATH", tmp_path / ".claude/agent-memory-local/plan.json")

    info = intake.intake(
        "hackerone", "acme",
        scopes=["*.acme.com", "api.acme.com"],
        excludes=["blog.acme.com"],
        notes=["no DoS", "rate limit 10 rps"],
    )

    scope = (tmp_path / "scope.yaml").read_text()
    assert "platform: hackerone" in scope and "acme.com" in scope
    assert "blog.acme.com" in scope
    assert (tmp_path / "policy.md").exists()
    assert (tmp_path / ".claude/agent-memory-local/brain/MEMORY.md").exists()
    assert (tmp_path / ".claude/agent-memory-local/knowledge.db").exists()
    plan = json.loads((tmp_path / ".claude/agent-memory-local/plan.json").read_text())
    assert len(plan["objectives"]) == 1
    assert plan["objectives"][0]["vuln_class"] == "recon"
    assert info["target"] == "acme.com"

    # idempotent: second intake does not queue a duplicate objective
    info2 = intake.intake("hackerone", "acme", ["*.acme.com"], [], [])
    assert len(plan["objectives"]) == 1
    assert info2["plan_objective"].startswith("(plan already has")


def test_intake_requires_scope(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    try:
        intake.intake("hackerone", "acme", [], [], [])
    except ValueError as exc:
        assert "scope" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("intake should refuse empty scope")
