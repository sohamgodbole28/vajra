# Prompt-driven workflow

The operator states intent; the `vajra` mode classifies it (`route.py`), loads the
matching skill, and runs the workflow. Slash commands are optional shorthand.

| Intent (examples) | Skill | Workflow |
|---|---|---|
| "I'm on HackerOne / acme, scope `*.acme.com`" | null200ok-bug-bounty, bugskill-ai | `intake.py` → scope_check → recon → graph → plan |
| "do recon / map the attack surface" | recon-methodology, bugskill-ai | scope_check → brain brief → engine recon tools → brain record → graph sync → intel classes → rank P1/P2/Kill → plan add |
| "hunt for XSS / look for IDOR / test SQLi" | class skill (e.g. hunt-xss) | scope_check → brain brief → graph untested --class → intel matrix → prior art → budget check → plan → hunter subagent → record/coverage → graph sync |
| "is this real? / validate / triage" | triage-validation | 7-Question Gate → validator → browser-verifier (if client-side) → devil's advocate → quality-check → finding_gate record/check |
| "chain this" | vuln-classes, null200ok-bug-bounty | chain_plan + graph frontier + capability graph → chain-builder |
| "write the report / submit" | report-writing, triage-validation | finding_gate check (blocking) → dupcheck → poc-builder → report-writer → quality-check → draft → approval → submit |
| "what should I do next?" | hunting-methodology | statusline → plan status/next → graph untested/frontier/evidence-gaps → 3 next actions |
| "audit this source code" | sast-methodology | sast-* subagent pipeline |
| unclear message | — | `route.py` returns `clarify` → one multiple-choice question (`question` tool) |

Every objective carries four fields: **objective, budget, abort condition, required
artifact**. Evidence rules: unique marker per probe, body-diff rule, statistical
sampling, multi-tool reproduction, and no untrusted target output executed or
injected into orchestration (`rules/untrusted-output.md`).

## State commands

```
vajra graph strike --host <t> --limit 12     # weakest links: ranked untested + replay candidates
vajra graph brief --host <t>                 # strike + frontier + evidence gaps (auto-refreshed)
vajra graph siblings <ep> / frontier / untested --host <t> / evidence-gaps / stats
vajra plan add --target <t> --class <c> --objective "..." --budget-min 30
vajra plan next | done <id> --result "..." | block <id> --reason "..."
vajra gate record <key> --validator PASS --devil SURVIVES --quality 8 --evidence-score PASS --evidence <path>
vajra gate check <key>
vajra cost budget --usd 5 && vajra cost budget --check
vajra intake --platform hackerone --program acme --scope '*.acme.com'
vajra route "hunt for sqli"
```
