---
name: BugSkill AI — HackerOne Intelligence Skill Pack
description: >-
  Entry-point router for the vendored BugSkill AI skill pack (162 offensive-security skills across
  10 domains) plus the offline 9,950-report HackerOne dataset. Load this whenever Vajra starts or
  when a task needs a domain playbook (recon, web injection, auth/BOLA, AD, cloud/container, binary/RE,
  mobile/Web3, crypto, AI/LLM, DevSecOps) or evidence from real disclosed reports. It tells you which
  sub-skill to load by exact ID, how to query the dataset, and how the pack defers to the NULL200OK
  doctrine and HexStrike tool nomenclature. AUTHORIZED TESTING ONLY — scope discipline governs everything.
---

# BugSkill AI — Entry Router

> **Consolidation note (current install):** several overlapping web/auth playbooks were merged into the canonical class skills — if an ID below is absent, load the class skill instead: `hunt-xss`, `hunt-idor`, `sqli-sql-injection`, `ssrf-server-side-request-forgery`, `ssti-server-side-template-injection`, `request-smuggling`, `clickjacking-testing`, `open-redirect`, `path-traversal-lfi`, `deserialization-insecure`, `prototype-pollution-advanced`, `hunt-csrf`, `hunt-cors`, `hunt-xxe`, `hunt-race-condition`, `hunt-graphql`, `hunt-host-header`, `hunt-websocket`, `hunt-saml`, `hunt-jwt-crypto`, `hunt-auth-bypass`. Use `route.py` for the current class→skill map.



This is the **only visible skill** of the pack. The 162 domain sub-skills are registered but hidden
from the model's catalog (`opencode/autoinvoke: false`) to keep every prompt small. Load a sub-skill
explicitly with the `skill` tool using its **exact, case-sensitive directory name as the ID**.

## 0. Bootstrap (every Vajra session)

1. In Vajra the doctrine load order is: `null200ok-bug-bounty` (judgment, evidence discipline,
   triage) → `bugskill-ai` (this router, coverage, real-world corpus).
2. Do **not** bulk-load sub-skills. Load 1–3 relevant ones per phase, immediately before that phase.
3. Root of the pack (base for all paths below):
   `__OPENCODE__/bugskill-ai/`
4. Dataset + tools:
   - `hackerone_public_reports.json` — 9,950 disclosed HackerOne reports, $3.26M in bounties.
   - `search_reports.py` — offline search CLI (Python stdlib, no deps).
   - `hackerone_public.py` — refresher against the HackerOne Hacktivity API (needs
     `H1_API_IDENTIFIER` / `H1_API_TOKEN`; only run when the user asks to refresh).
5. Refresh the vendored copy only on request: `__OPENCODE__/bugskill-ai/update.sh`
   (pulls `Security-Talent/bugskill-ai`, re-copies, and re-applies `metadata.opencode/autoinvoke: false`
   to every `SKILL.md` — without that step 162 descriptions flood the catalog).

## 1. Routing table — load by domain

IDs are exact. Pass them verbatim to the `skill` tool.

### 01 Reconnaissance & OSINT
`recon-for-sec` (P1 domain router) · `recon-and-methodology` · `ApexDiscovery` · `AsnRecon` · `SubdomainEnum`
· `subdomain-takeover` · `web-fingerprinting` · `api-recon-and-docs` · `crawl` · `JsAnalyzer` · `jsa`
· `osint-enrich` · `network-protocol-attacks` · `traffic-analysis-pcap` · `pulse-template`

### 02 Web application exploitation
`injection-checking` (P1 router) · `file-access-vuln` (P1 router) ·
SQLi `sql-injection` / `sqli-sql-injection` · XSS `xss-cross-site-scripting` / `xss-reflected` / `xss-stored` / `dom-xss` ·
SSRF `ssrf` / `ssrf-server-side-request-forgery` · SSTI `ssti` / `ssti-server-side-template-injection` ·
XXE `xxe` / `xxe-xml-external-entity` · CMDi `cmd-injection` / `cmdi-command-injection` ·
`jndi-injection` · `expression-language-injection` · `xslt-injection` · `crlf-injection` ·
`http-request-smuggling` / `request-smuggling` · `http2-specific-attacks` · `http-host-header-attacks` ·
`http-parameter-pollution` · `cache-deception` → `web-cache-deception` / `CacheDeception` ·
`cors-misconfig` / `cors-cross-origin-misconfiguration` · `csrf` / `csrf-cross-site-request-forgery` ·
`clickjacking` / `clickjacking-testing` · `open-redirect` / `open-redirect-testing` ·
`path-traversal-lfi` · `race-condition` · `prototype-pollution` / `prototype-pollution-advanced` ·
`websocket-security` · `dangling-markup-injection` · `csv-formula-injection` · `email-header-injection` ·
`type-juggling` · `cspt`

### 03 Authentication, authorization & access control
`auth-sec` (P1 router) · `api-sec` (P1 router) · `business-logic-vuln` (P1 router) ·
`401-403-bypass-techniques` · `403Bypass` · `auth-bypass` · `authbypass-authentication-flaws` · `authz-bypass` ·
`bac-analyzer` · `bola-idor` / `idor-broken-object-authorization` · `graphql-idor-via-introspection-leak` ·
`api-authorization-and-bola` · `api-auth-and-jwt-abuse` · `jwt-misconfig` / `jwt-oauth-token-attacks` ·
`oauth-oidc-misconfiguration` · `saml-sso-assertion-attacks` · `cookie-attacks` · `default-credentials` ·
`mass-assignment` · `password-reset-flaws` · `session-fixation` · `business-logic-flaws` / `business-logic-vulnerabilities`

### 04 Active Directory & Windows
`active-directory-kerberos-attacks` · `active-directory-acl-abuse` · `active-directory-certificate-services`
· `ntlm-relay-coercion` · `windows-privilege-escalation` · `windows-lateral-movement` · `windows-av-evasion`

### 05 Linux, containers & cloud
`linux-privilege-escalation` · `linux-lateral-movement` · `linux-security-bypass` · `container-escape-techniques`
· `kubernetes-pentesting` · `tunneling-and-pivoting`

### 06 Binary exploitation & reverse engineering
`binary-protection-bypass` · `stack-overflow-and-rop` · `heap-exploitation` · `format-string-exploitation` ·
`arbitrary-write-to-rce` · `kernel-exploitation` · `sandbox-escape-techniques` · `browser-exploitation-v8` ·
`anti-debugging-techniques` · `code-obfuscation-deobfuscation` · `symbolic-execution-tools` ·
`vm-and-bytecode-reverse` · `memory-forensics-volatility` · `ghost-bits-cast-attack` ·
`macos-security-bypass` · `macos-process-injection`

### 07 Mobile & smart contracts
`android-pentesting-tricks` · `ios-pentesting-tricks` · `mobile-ssl-pinning-bypass` · `mobile-auth-bypass` ·
`mobile-insecure-storage` · `mobile-network-security` · `mobile-platform-interaction` · `mobile-resilience` ·
`mobile-code-quality` · `mobile-weak-crypto` · `smart-contract-vulnerabilities` · `defi-attack-patterns`

### 08 Cryptography & cryptanalysis
`rsa-attack-techniques` · `lattice-crypto-attacks` · `hash-attack-techniques` · `symmetric-cipher-attacks` ·
`classical-cipher-analysis` · `steganography-techniques`

### 09 AI / LLM security & orchestration
`hack` (P0 router) · `skillabc` (orchestrator) · `llm-prompt-injection` · `ai-ml-security` · `skill-creator` ·
`amend-skill` · `observe-skill` · `distill-skill` · `mcp-builder` · `artifacts-builder`

### 10 DevSecOps, defense & workflow
`BugBountyWorkflow` · `code-security-auditor` · `waf-bypass-techniques` · `csp-bypass-advanced` ·
`graphql-and-hidden-parameters` · `deserialization-insecure` · `dependency-confusion` · `dns-rebinding-attacks` ·
`insecure-source-code-management` · `cicd-bot-command-injection` · `github-actions-script-injection` ·
`github-actions-cache-poisoning` · `pwn-request` · `self-hosted-runner-poisoning` · `webapp-testing` ·
`java-backend-architect` · `TabletopExercise`

### Personal — HackerOne report-derived deep skills
`otp-bruteforce-testing` (H1 #3265780, rate-limit/oracle bypass, multi-threaded PoC) ·
`url-parser-confusion-testing` (H1 #3923212, parser differentials / SSRF allowlist bypass) ·
`stack-bounds-format-auditing` (H1 #2551512, `snprintf`/`swprintf`/`memcpy` bounds arithmetic)

## 2. Real-report intelligence (use before inventing payloads)

```bash
cd __OPENCODE__/bugskill-ai
python3 search_reports.py "OTP"                                 # keyword
python3 search_reports.py "bypass" --severity critical --min-bounty 2500
python3 search_reports.py --cwe "CWE-307" --limit 10            # CWE filter
python3 search_reports.py --program "shopify" --severity high   # program filter
python3 search_reports.py --id 3265780                          # full report details
python3 search_reports.py --stats                               # corpus overview
python3 search_reports.py "RCE" --severity critical --json      # machine-readable
```

Use it to: confirm a bug class is accepted in the wild, copy the triager's acceptance criteria,
calibrate severity/bounty, and find the exact endpoint pattern that paid. Quote the report ID as
supporting evidence — never as proof for the current target.

## 3. Precedence & discipline

- **Doctrine:** `null200ok-bug-bounty` decides *judgment* (kill list, impact test, evidence bar,
  chain-first, triage). This pack adds *coverage and corpus*. On conflict, NULL200OK wins.
- **Tooling:** HexStrike nomenclature wins. Sub-skills name generic binaries (`nuclei`, `ffuf`,
  `sqlmap`, `frida`, …); map each to the exact `tools["vajra"].<tool>` signature. If no
  equivalent exists, use the closest tool or record the gap — never invent a tool name.
- **Scope:** every sub-skill is authorized-testing-only. The Vajra authorization gate
  (target, authorization, in-scope, exclusions, intensity) is checked before any of them run.
- **Scripts:** Personal-pack scripts are stdlib Python 3; run them only against in-scope targets and
  under rate limits. `otp_bruteforce.py` is a brute-forcer — requires explicit per-action approval.
- **Output:** confirmed vs suspected split, evidence + reproduction, severity-ordered findings table.
