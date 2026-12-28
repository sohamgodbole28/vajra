"""Tests for cost.py budget enforcement."""
from __future__ import annotations

from tools import cost


def test_budget_gate(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cost, "COST_DB", tmp_path / "cost-tracking.json")

    assert cost.budget(set_usd=1.0) == 0          # under cap
    cost.log_cost("rce-hunter", "deepseek-v4.1-flash", 1_000_000, 1_000_000)
    db = cost.load_db()
    assert db["entries"][0]["model"] == "deepseek"   # substring model match
    assert cost.budget() == 1                        # over cap -> stop gate
    assert cost.budget(clear=True) == 0              # cap removed
