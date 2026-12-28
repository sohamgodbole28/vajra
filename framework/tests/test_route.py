"""Tests for route.py — natural-language intent -> skills + workflow."""
from __future__ import annotations

from tools import route


def test_intake_route() -> None:
    r = route.route("I'm on HackerOne, program acme, scope is *.acme.com")
    assert r["intent"] == "intake"
    assert "intake.py" in " ".join(r["tools"])


def test_recon_route() -> None:
    r = route.route("do an in-depth recon and map the attack surface")
    assert r["intent"] == "recon"
    assert "recon-methodology" in r["skills"]
    assert "graph.py" in " ".join(r["tools"])


def test_class_route() -> None:
    assert route.route("hunt for xss on api.acme.com")["intent"] == "hunt-class:xss"
    assert "hunt-xss" in route.route("hunt for xss on api.acme.com")["skills"]
    assert route.route("look for IDOR in /api/users")["intent"] == "hunt-class:idor"


def test_validate_route() -> None:
    assert route.route("is this finding real?")["intent"] == "validate"
    assert route.route("validate this")["intent"] == "validate"


def test_chain_and_report_and_next() -> None:
    assert route.route("chain this open redirect")["intent"] == "chain"
    assert route.route("write the report for finding 1")["intent"] == "report"
    assert route.route("what should i do next")["intent"] == "status/resume"
    assert route.route("audit this source code repo")["intent"] == "sast"


def test_clarify_when_unclear() -> None:
    r = route.route("yo do the thing")
    assert r["intent"] == "clarify" and r["needs_clarification"] is True
    assert r["question"] and len(r["options"]) >= 3
    assert all({"label", "description", "intent"} <= set(o) for o in r["options"])


def test_clarify_generic_hunt_offers_classes() -> None:
    r = route.route("hunt the target")
    assert r["intent"] == "clarify"
    intents = [o["intent"] for o in r["options"]]
    assert all(i.startswith("hunt-class:") for i in intents)


def test_fuzzy_spelling_routes() -> None:
    assert route.route("hunt xsss")["intent"] == "hunt-class:xss"
    assert route.route("reprot the finding")["intent"] == "clarify"
    assert route.route("reprot the finding")["options"][0]["intent"] == "report"
