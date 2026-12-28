# Tools, skills, agents

## Unified MCP server `vajra` (141 tools)

| Backend | Tools | Notes |
|---|---|---|
| engine (130) | `nmap_scan`, `httpx_probe`, `nuclei_scan`, `ffuf_scan`, `sqlmap_scan`, `dalfox_xss_scan`, `katana_crawl`, `gau_discovery`, `wafw00f_scan`, `dirsearch_scan`, `arjun_scan`, `paramspider_discovery`, `x8_parameter_discovery`, `jaeles_vulnerability_scan`, `hakrawler_crawl`, `trivy_scan`, `prowler_scan`, `checkov_iac_scan`, `kube_hunter_scan`, `rustscan_fast_scan`, `pwntools_exploit`, `server_health`, … | runs against `hexstrike_server.py :8888`; ~81/127 underlying binaries available on the reference setup |
| platform (7) | `list_platforms`, `get_program_scope`, `get_program_policy`, `search_hacktivity`, `sync_program`, `draft_report`, `submit_report` | needs credentials in `vajra.env` |
| writeup (4) | `search_writeups`, `get_writeup`, `search_techniques`, `search_payloads` | `search_payloads`/`search_techniques` work from `rules/payloads.md`; `search_writeups` needs your corpus |

The engine wrappers whose binaries are not installed were pruned — run
`vajra doctor` or `curl -s :8888/health | jq .tools_status` to see current
availability. Add tools with `scripts/install-tools.sh`.

## Framework CLI (`framework/tools/`)

state: `graph.py` `plan.py` `finding_gate.py` `intake.py` `route.py` `brain.py`
`global_brain.py` `journal.py` `response_tracker.py`
scope: `scope_check.py` `file_safety.py`
hunting: `intel_engine.py` `chain_plan.py` `coverage_record.py` `dedup_findings.py` `capture.py`
ops: `statusline.py` `cost.py` `scaffold.py` `camofox_ctl.sh` `file_path_guard`-style guards removed.

## Skills (~247)

- top-level (15 in repo): `hunt-xss`, `hunt-idor`, `hunt-rce`, `hunt-oauth`, `hunt-business-logic`,
  `hunt-info-disclosure`, `hunt-llm-ai`, `hunting-methodology`, `recon-methodology`,
  `report-writing`, `sast-methodology`, `triage-validation`, `vuln-classes`,
  `null200ok-bug-bounty`, `bugskill-ai` (router)
- claude-bughunter class skills (67): `hunt-sqli`, `hunt-ssrf`, `hunt-csrf`, `hunt-ssti`,
  `hunt-xxe`, `hunt-graphql`, `hunt-race-condition`, `hunt-api-misconfig`, `hunt-jwt-crypto`,
  `hunt-saml`, `hunt-mfa-bypass`, `hunt-k8s`, `hunt-cloud-misconfig`, `hunt-cicd`, `hunt-spa-api`,
  `hunt-source-leak`, `hunt-websocket`, `hunt-grpc`, `hunt-ldap`, `hunt-nosqli`, …
- bugskill-ai playbooks (162, hidden until loaded via router): `sqli-sql-injection`,
  `ssrf-server-side-request-forgery`, `ssti-server-side-template-injection`,
  `deserialization-insecure`, `path-traversal-lfi`, `request-smuggling`, `clickjacking-testing`,
  `open-redirect`, `prototype-pollution-advanced`, plus AD/cloud/binary/mobile/crypto/AI/DevSecOps.

## Agents

- primary: `vajra`
- subagents (49): hunters (`xss-hunter`, `idor-hunter`, `sqli-hunter`, `ssrf-hunter`, `ssti-hunter`,
  `rce-hunter`, `oauth-hunter`, `csrf-hunter`, `cors-hunter`, `open-redirect`, `file-upload`,
  `xxe-hunter`, `graphql-audit`, `race-condition`, `business-logic`, `privilege-escalation`,
  `info-disclosure`, `subdomain-takeover`, `llm-ai-hunter`, `auth-tester`, `cloud-recon`,
  `web3-auditor`, `vuln-scanner`), recon/analysis (`recon`, `recon-ranker`, `js-analyzer`,
  `config-auditor`, `waf-profiler`, `correlator`, `monitor`, `nuclei-writer`, `browser-stealth-agent`,
  `browser-verifier`), validation/report (`validator`, `dast-devils-advocate`, `quality-check`,
  `chain-builder`, `poc-builder`, `report-writer`, `brain`, `scope-check`), SAST (8: `sast-*`).

## Missing tools

See [OPTIONAL-TOOLS.md](OPTIONAL-TOOLS.md): what is installed by default, what is
optional (writeup corpus, semantic RAG, camofox, apt-only tools), and how to
install each. Engine wrappers for unavailable binaries are pruned, so no MCP
tool errors on a missing binary.
