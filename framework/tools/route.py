#!/usr/bin/env python3
"""
route.py — map a natural-language request to skills + tools + workflow.

The primary-mode prompts carry the same routing table; this script is the
deterministic lookup when the classification is not obvious. It does not run
anything — it prints what to load (`skill` tool) and what to execute (tools).

Usage:
    python3 tools/route.py "hunt for xss on api.example.com"
    python3 tools/route.py "do an in-depth recon and map the attack surface"
    python3 tools/route.py "is this finding real?"
    python3 tools/route.py --json "chain this open redirect"
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

T = "__VAJRA_HOME__/tools"
R = "__VAJRA_HOME__/rules"

# canonical vuln class (graph.canonical_class vocabulary) -> skill ids
CLASS_SKILLS = {
    "idor": ["hunt-idor"],
    "xss": ["hunt-xss"],
    "ssrf": ["ssrf-server-side-request-forgery"],
    "sqli": ["sqli-sql-injection"],
    "csrf": ["hunt-csrf"],
    "rce": ["hunt-rce"],
    "ssti": ["ssti-server-side-template-injection"],
    "auth-bypass": ["hunt-auth-bypass"],
    "open-redirect": ["open-redirect"],
    "graphql": ["hunt-graphql", "hunt-fintech-graphql"],
    "race-condition": ["hunt-race-condition"],
    "xxe": ["hunt-xxe"],
    "file-upload": ["hunt-file-upload"],
    "info-disclosure": ["hunt-info-disclosure", "hunt-source-leak"],
    "cors": ["hunt-cors"],
    "oauth": ["hunt-oauth"],
    "business-logic": ["hunt-business-logic"],
    "prototype-pollution": ["prototype-pollution-advanced"],
    "deserialization": ["deserialization-insecure"],
    "lfi": ["path-traversal-lfi"],
}

# extra keyword -> skill ids (classes outside the canonical 20)
EXTRA_KEYWORDS = [
    (r"\bllm\b|prompt inject|ai\b|chatbot|rag\b|agentic|mcp\b", ["hunt-llm-ai"]),
    (r"\bjwt\b", ["hunt-jwt-crypto"]),
    (r"\bmfa\b|\b2fa\b|\botp\b|\btotp\b", ["hunt-mfa-bypass"]),
    (r"\bsaml\b|\bsso\b", ["hunt-saml"]),
    (r"cache poison|cache deception|web cache", ["hunt-cache-poison"]),
    (r"smuggl|desync|request smuggling", ["request-smuggling"]),
    (r"host header", ["hunt-host-header"]),
    (r"\bclickjack", ["clickjacking-testing"]),
    (r"\bcaptcha", ["hunt-captcha-bypass"]),
    (r"\bldap\b", ["hunt-ldap"]),
    (r"\bgrpc\b", ["hunt-grpc"]),
    (r"websocket|socket\.io|cs?wsh", ["hunt-websocket"]),
    (r"subdomain take|dangling|takeover", ["hunt-subdomain"]),
    (r"k8s|kubernetes|docker", ["hunt-k8s"]),
    (r"cloud|s3 bucket|gcs|azure blob", ["hunt-cloud-misconfig"]),
    (r"cicd|ci/cd|github action|jenkins|gitlab ci", ["hunt-cicd"]),
    (r"next\.?js", ["hunt-nextjs"]),
    (r"spring ?boot|actuator", ["hunt-springboot"]),
    (r"laravel", ["hunt-laravel"]),
    (r"node\.?js|express", ["hunt-nodejs"]),
    (r"asp\.?net|\.aspx|viewstate", ["hunt-aspnet"]),
    (r"sharepoint", ["hunt-sharepoint"]),
    (r"source ?code|repo\b|\bgithub\b|\bsast\b|code audit", ["sast-methodology"]),
    (r"spa\b|javascript bundle|js bundle|api route", ["hunt-spa-api"]),
    (r"source map|\.env\b|\.git\b|secret leak", ["hunt-source-leak"]),
    (r"no ?sql|mongo|nosql", ["hunt-nosqli"]),
    (r"bypass|auth logic|auth bypass", ["hunt-auth-bypass"]),
    (r"ato|account takeover|takeover", ["hunt-ato"]),
    (r"exhaust|blind|time-based", ["sqli-sql-injection"]),
]

RECON = {
    "intent": "recon",
    "skills": ["recon-methodology", "bugskill-ai"],
    "workflow": "recon -> map -> rank (steps of /pipeline)",
    "tools": [
        f"{T}/scope_check.py --list", f"{T}/scope_check.py <target>", f"{T}/brain.py brief <target>",
        "HexStrike: subfinder_scan, amass_scan, dnsenum_scan, gau_discovery, waybackurls_discovery, httpx_probe, katana_crawl, nmap_scan",
        f"{T}/brain.py record <target> recon ...", f"{T}/graph.py sync", f"{T}/graph.py untested --host <target> --limit 15",
        f"{T}/intel_engine.py classes --tech-stack ... --target <target> --limit 8",
        f"{T}/intel_engine.py budget --tech-stack ... --target <target> --total-minutes 120 --total-tokens 30000",
        f"{T}/plan.py add --target <target> --class recon --objective 'map surface + rank P1/P2/Kill'",
        "subagent recon-ranker / recon",
    ],
    "rules": [f"{R}/hunting.md", f"{R}/mistakes.md", f"{R}/untrusted-output.md"],
}

NEXT_STEPS_RE = re.compile(r"(what.*(next|now|do)|where am i|status|resume|summary|progress)", re.I)



_CLASS_NAMES = list(CLASS_SKILLS) + ["llm-ai", "jwt", "mfa", "saml", "cache-poison",
                                     "http-smuggling", "host-header", "clickjacking",
                                     "captcha", "ldap", "grpc", "websocket", "subdomain",
                                     "k8s", "cloud-misconfig", "cicd", "nextjs",
                                     "springboot", "laravel", "nodejs", "aspnet",
                                     "sharepoint", "spa-api", "source-leak", "nosqli", "ato"]

_INTENT_WORDS = ["recon", "hunt", "validate", "triage", "chain", "report", "submit",
                 "duplicate", "status", "resume", "learn", "cost", "sast", "intake",
                 "exploit", "test"]


def _option(intent: str, label: str, description: str) -> dict:
    return {"label": label, "description": description, "intent": intent}


def _class_options(classes: list[str]) -> list[dict]:
    out = []
    for c in classes[:5]:
        out.append(_option(
            f"hunt-class:{c}",
            f"Hunt {c.upper() if len(c) <= 5 else c}",
            f"Load {', '.join(CLASS_SKILLS.get(c, ['hunt-' + c]))} and dispatch the specialist hunter for {c}",
        ))
    return out


_GENERIC_OPTIONS = [
    _option("recon", "Recon & map surface", "Run recon tools, sync the graph, rank P1/P2/Kill"),
    _option("validate", "Validate a finding", "7-Question Gate + browser/DA/quality checks + gate record"),
    _option("chain", "Chain a finding", "Walk capability -> next-link chain"),
    _option("report", "Write/submit report", "Gate check -> dupcheck -> PoC -> report draft"),
    _option("status/resume", "Status / next steps", "Show current state and 3 recommended next actions"),
    _option("sast", "Audit source code", "SAST pipeline on a repository"),
]


def _fuzzy_classes(text: str) -> list[str]:
    """Spelling-tolerant class match (e.g. 'xsss' -> xss, 'idor' -> idor)."""
    words = re.findall(r"[a-z][a-z0-9-]{2,}", text.lower())
    if not words:
        return []
    hits = []
    for c in _CLASS_NAMES:
        for w in words:
            if w == c or (len(c) >= 4 and c in w) or difflib.SequenceMatcher(None, w, c).ratio() >= 0.82:
                hits.append(c)
                break
    return hits


def _clarify(text: str, options: list[dict], reason: str) -> dict:
    snippet = " ".join(text.split())[:80]
    return {
        "intent": "clarify",
        "needs_clarification": True,
        "question": f"I'm not sure which workflow you mean by \"{snippet}\". Which is closest?",
        "options": options,
        "reason": reason,
        "skills": [],
        "workflow": "ASK the operator: call the `question` tool with question + options (one short question, one option per best match). Do not guess and do not start a workflow on an unclear intent.",
        "tools": ["question tool (question + options; the UI always adds a free-text answer)"],
        "rules": [],
    }



def route(text: str) -> dict:
    t = text.strip().lower()

    # 1. intake (platform + program + scope)
    if re.search(r"\b(new program|new engagement|new target|i'?m on|i am on|on hackerone|on bugcrowd|on intigriti|scope (is|:)|my scope|program\b.*scope|going to hunt on)\b", t) or (
        ("platform" in t and "scope" in t) or ("hackerone" in t and "scope" in t)
    ):
        return {
            "intent": "intake",
            "skills": ["null200ok-bug-bounty", "bugskill-ai"],
            "workflow": "intake -> scope check -> recon/pipeline -> plan",
            "tools": [
                f"{T}/intake.py --platform <platform> --program <program> --scope '<asset>' [--scope ...] [--exclude ...] [--note '...']",
                f"{T}/scope_check.py --list", f"{T}/scope_check.py <target>",
                f"{T}/brain.py brief <target>", f"{T}/graph.py sync", f"{T}/plan.py status",
                "vajra MCP sync_program (when only platform+program given)",
            ],
            "rules": [f"{R}/hunting.md", f"{R}/untrusted-output.md"],
        }

    # 2. explicit intents (non-class)
    if re.search(r"(\bvalidate\b|\btriage\b|false positive|\bprove\b|is (this|it)[^.?]{0,25}(real|valid|exploitable|true|a bug|a vuln)|really a (bug|vuln)|confirm (this|the) (bug|finding|issue))", t):
        return {"intent": "validate", "skills": ["triage-validation"],
                "workflow": "7-Question Gate -> validator -> (browser-verifier if client-side) -> dast-devils-advocate -> quality-check -> gate record",
                "tools": [f"{T}/finding_gate.py record <key> ...", f"{T}/finding_gate.py check <key>", f"{T}/capture.py screenshot",
                          "subagent validator, browser-verifier, dast-devils-advocate, quality-check, poc-builder"],
                "rules": [f"{R}/hunting.md", f"{R}/mistakes.md", f"{R}/never-submit.md"]}
    if re.search(r"\b(chain|escalat|what can i do with|cannot|impact of)\b", t):
        return {"intent": "chain", "skills": ["vuln-classes", "null200ok-bug-bounty"],
                "workflow": "chain builder: A -> B -> ... until terminal impact",
                "tools": [f"{T}/chain_plan.py <target>", f"{T}/graph.py frontier", f"{T}/brain.py capability <target> '<cap>' --source <id>",
                          f"{T}/brain.py record <target> confirmed ...", "subagent chain-builder", f"read {R}/chain-table.md"],
                "rules": [f"{R}/chain-table.md", f"{R}/never-submit.md"]}
    if re.search(r"\b(report|write.?up|writeup|submit|draft)\b", t):
        return {"intent": "report", "skills": ["report-writing", "triage-validation"],
                "workflow": "gate check -> dupcheck -> poc-builder -> report-writer -> quality-check -> (approval) submit",
                "tools": [f"{T}/finding_gate.py check <key>", f"{T}/dedup_findings.py --stats --db findings.json",
                          f"{T}/capture.py screenshot", "subagent dupcheck, poc-builder, report-writer, quality-check",
                          "vajra MCP draft_report / submit_report (after explicit approval)"],
                "rules": [f"{R}/never-submit.md", f"{R}/identities.md", f"{R}/mistakes.md"]}
    if re.search(r"\b(source ?code|repo|repository|sast|code audit|review the code|github repo)\b", t):
        return {"intent": "sast", "skills": ["sast-methodology"],
                "workflow": "sast pipeline: file rank -> entry map -> danger map -> flow trace -> gap analysis -> hunter",
                "tools": ["subagent sast-file-ranker, sast-entry-mapper, sast-danger-mapper, sast-flow-tracer, sast-gap-analyzer, sast-devils-advocate, sast-hunter",
                          f"{T}/brain.py record sast-<repo> analyzed ..."],
                "rules": [f"{R}/untrusted-output.md"]}
    if re.search(r"\b(duplicate|dupcheck|already reported|same bug)\b", t):
        return {"intent": "duplicate", "skills": ["null200ok-bug-bounty"],
                "workflow": "dup check: local findings + platform hacktivity + writeup corpus",
                "tools": ["vajra MCP search_hacktivity", f"{T}/dedup_findings.py --stats --db findings.json",
                          "vajra MCP search_writeups"], "rules": [f"{R}/never-submit.md"]}
    if re.search(r"\b(learn|remember|save (this|the) lesson|record (this|that))\b", t):
        return {"intent": "learn", "skills": ["triage-validation"],
                "workflow": "persist the lesson",
                "tools": [f"{T}/brain.py record <target> <status> ...", f"{T}/response_tracker.py log ...",
                          f"{T}/global_brain.py sync-from-local"], "rules": []}
    if re.search(r"\b(cost|budget|spend|how much)\b", t):
        return {"intent": "cost", "skills": [], "workflow": "spend check",
                "tools": [f"{T}/cost.py summary", f"{T}/cost.py budget --check", f"{T}/cost.py roi"], "rules": []}
    if NEXT_STEPS_RE.search(t):
        return {"intent": "status/resume", "skills": ["hunting-methodology"],
                "workflow": "resume by value: chain front > partials > new surface > next objective",
                "tools": [f"{T}/statusline.py", f"{T}/brain.py brief <target>", f"{T}/brain.py exhausted <target>",
                          f"{T}/graph.py sync", f"{T}/graph.py untested --host <target> --limit 10", f"{T}/graph.py frontier",
                          f"{T}/graph.py evidence-gaps", f"{T}/plan.py status", f"{T}/plan.py next",
                          f"{T}/chain_plan.py <target>"], "rules": []}

    # 3. recon / surface mapping
    if re.search(r"\b(recon|reconnaissance|map (the )?(attack )?surface|surface map|enumerat|footprint|osint|subdomain)\b", t):
        return dict(RECON)

    # 4. hunt a vuln class (canonical first)
    try:
        from graph import canonical_class  # local module
        cls = canonical_class(t)
    except Exception:
        cls = None
    if cls:
        return _class_route(cls, t)

    for pattern, skills in EXTRA_KEYWORDS:
        if re.search(pattern, t):
            return {
                "intent": "hunt-class:" + skills[0].removeprefix("hunt-"),
                "skills": skills,
                "workflow": "hunt: scope_check -> brain brief -> graph untested -> matrix -> prior art -> dispatch specialist -> record/gate",
                "tools": [f"{T}/scope_check.py <target>", f"{T}/brain.py brief <target>", f"{T}/graph.py sync",
                          f"{T}/graph.py untested --host <target> --limit 15", f"{T}/intel_engine.py matrix <class>",
                          "vajra MCP search_techniques/search_payloads", f"{T}/cost.py budget --check",
                          f"{T}/plan.py add/next", "subagent " + ", ".join(skills),
                          f"{T}/brain.py record ...", f"{T}/coverage_record.py ...", f"{T}/graph.py sync", f"{T}/plan.py done <id>"],
                "rules": [f"{R}/hunting.md", f"{R}/mistakes.md", f"{R}/payloads.md", f"{R}/untrusted-output.md", f"{R}/waf-bypass-protocol.md"],
            }

    # 5. fuzzy class match (e.g. "hunt xsss", "test for sqlii")
    fuzzy = _fuzzy_classes(t)
    if fuzzy:
        return _clarify(text, _class_options(fuzzy), f"fuzzy class match: {', '.join(fuzzy)}")

    # 6. generic hunt with no class named -> ask which class
    if re.search(r"\b(hunt|test|look for|check for|find|pentest|attack)\b", t):
        try:
            from intel_engine import DEFAULT_CLASS_PRIORS
            top = sorted(DEFAULT_CLASS_PRIORS, key=lambda c: -DEFAULT_CLASS_PRIORS[c])[:5]
        except Exception:
            top = ["idor", "auth-bypass", "ssrf", "sqli", "xss"]
        return _clarify(text, _class_options(top), "hunt intent but no vulnerability class named")

    # 7. fuzzy intent word (e.g. "reprot", "validat")
    words = re.findall(r"[a-z][a-z0-9-]{2,}", t)
    intent_hits = []
    for w in words:
        for cand in difflib.get_close_matches(w, _INTENT_WORDS, n=2, cutoff=0.8):
            if cand not in intent_hits:
                intent_hits.append(cand)
    if intent_hits:
        opts = [o for o in _GENERIC_OPTIONS if any(k in o["intent"] for k in intent_hits)]
        if not opts:
            for k in intent_hits:
                opts.append(_option(k, k.title(), f"Run the {k} workflow"))
        return _clarify(text, opts, "fuzzy intent match: " + ", ".join(intent_hits))

    # 8. nothing understood -> ask, with the main workflows as options
    return _clarify(text, _GENERIC_OPTIONS, "no intent matched")


def _class_route(cls: str, text: str) -> dict:
    skills = CLASS_SKILLS.get(cls, [f"hunt-{cls}"])
    return {
        "intent": f"hunt-class:{cls}",
        "skills": skills,
        "workflow": "hunt: scope_check -> brain brief -> graph untested --class -> matrix -> prior art -> dispatch specialist -> record/gate",
        "tools": [f"{T}/scope_check.py <target>", f"{T}/brain.py brief <target>", f"{T}/graph.py sync",
                  f"{T}/graph.py untested --host <target> --class {cls} --limit 15", f"{T}/intel_engine.py matrix {cls}",
                  f"vajra MCP search_techniques/search_payloads '{cls}'", f"{T}/cost.py budget --check",
                  f"{T}/plan.py add --target <target> --class {cls} --objective '<objective>' --budget-min 30",
                  f"subagent <{cls}-hunter> ({cls}) with policy preamble + structured JSON output contract",
                  f"{T}/brain.py record <target> <status> '<technique>' '<details>'",
                  f"{T}/coverage_record.py --host <target> --class {cls} ...", f"{T}/graph.py sync",
                  f"{T}/finding_gate.py record/check <key> (on confirmed finding)"],
        "rules": [f"{R}/hunting.md", f"{R}/mistakes.md", f"{R}/payloads.md", f"{R}/untrusted-output.md", f"{R}/waf-bypass-protocol.md"],
    }


def main():
    ap = argparse.ArgumentParser(description="Route a natural-language request to skills + tools + workflow")
    ap.add_argument("request")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    out = route(args.request)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print(f"intent:   {out['intent']}")
        if out.get("needs_clarification"):
            print(f"question: {out['question']}")
            print("options:")
            for o in out.get("options", []):
                print(f"  - {o['label']}: {o['description']}  [intent={o['intent']}]")
        print(f"skills:   {', '.join(out['skills']) or '(none)'}")
        print(f"workflow: {out['workflow']}")
        print("tools:")
        for x in out["tools"]:
            print(f"  - {x}")
        if out.get("rules"):
            print("rules:")
            for x in out["rules"]:
                print(f"  - {x}")


if __name__ == "__main__":
    main()
