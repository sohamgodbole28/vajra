# Vajra — वज्र

> **Vajra** (Sanskrit: *vajra*, "thunderbolt / diamond") — the indestructible weapon of Indra.
> An LLM-driven bug-bounty & penetration-testing framework for
> [OpenCode](https://opencode.ai) — prompt-driven hunting, an attack-surface
> knowledge graph, a durable OPPLAN, deterministic validation gates, and one
> unified MCP server for all tooling.

*Alternative names considered: **Astra** (divine weapon), **Vyūha** (battle formation — attack-surface mapping), **Dṛṣṭi** (sight), **Kavacha** (armour).* **Vajra** won for being short, unmistakable, and offensive.

---

## What's inside

| Layer | What it is |
|---|---|
| **Primary mode** | `vajra` (in OpenCode) — a prompt-driven operator: you speak intent, it loads the right skill and runs the right tools. No slash commands required. |
| **Unified MCP server** | One MCP server named **`vajra`** multiplexing **141 tools**: 130 execution tools (HexStrike-compatible engine: recon/scan/exploit), 7 platform tools (HackerOne / Bugcrowd / Intigriti / YesWeHack scope, policy, hacktivity, report draft/submit), 4 prior-art tools (writeup / technique / payload search). |
| **Framework CLI** | 21 stateful tools in `framework/tools/` — `brain.py`, `graph.py` (SQLite attack-surface graph), `plan.py` (OPPLAN queue), `finding_gate.py` (deterministic validation gate), `intake.py`, `route.py`, `scope_check.py`, `intel_engine.py`, `coverage_record.py`, `cost.py`, `chain_plan.py`, `dedup_findings.py`, `statusline.py`, `scaffold.py`, … |
| **Skills** | 18 top-level skills + 67 Claude-BugHunter class skills + 162 BugSkill AI domain playbooks (10 domains, MIT) — ~247 skill files. |
| **Agents** | `vajra` primary + 49 subagents (hunters, validators, SAST pipeline, recon, browser-verifier, report pipeline). |
| **Rules & wordlists** | 10 doctrine files (hunting rules, mistakes, never-submit, chain table, payloads, WAF bypass ladder, untrusted-output, identities, vendor status, techniques) + 6 wordlists. |
| **State (per workspace)** | `.claude/agent-memory-local/` (`brain/`, `plan.json`, `knowledge.db`) + `findings.json` + `evidence/gates.json` + `scope.yaml` / `policy.md`. |
| **Engine** | HexStrike-compatible execution API on `:8888` (Flask), vendored in `mcp/hexstrike/`. |

---

## Architecture

```
                         opencode ── primary mode: vajra
                              │
                    prompt-driven routing (route.py)
                    │            │             │
              skills         framework CLI    subagents
        (hunt-xss, triage,   (graph.py,      (xss-hunter, validator,
         bugskill-ai, …)      plan.py,        chain-builder, …)
                              gate, brain…)
                              │
                     ╔════════╧═════════╗
                     ║  MCP: "vajra"    ║  ← single unified MCP server (141 tools)
                     ╚════════╤═════════╝
          ┌───────────────────┼────────────────────┐
     engine (130)        platform (7)         writeup (4)
     hexstrike_server    bounty APIs          FAISS / SQLite corpus
     :8888 (Flask)       scope/policy/         search_writeups/payloads/
                          hacktivity/report      techniques
```

**State layer** (lives in the workspace, not in chat context):

```
.claude/agent-memory-local/
  brain/          MEMORY.md, targets/, techniques/, patterns/capability-graph.json, sessions/
  plan.json       OPPLAN objective queue (target/class/budget/artifact/abort)
  knowledge.db    SQLite attack-surface graph (rebuilt by `graph.py sync`)
evidence/gates.json   deterministic validation gate records
evidence/<host>/coverage/<class>.json   per-host×class coverage
findings.json, scope.yaml, policy.md, cost-tracking.json
```

---

## Requirements

- Linux (Kali / Debian / Ubuntu tested), **Python 3.10+** (3.14 tested)
- **OpenCode** CLI (`opencode`) — the chat entry point
- `git`, `curl`, `tar`
- Optional: `uv` (used by some framework paths), Node.js ≥ 22 (only for camofox), `go` + `gem` + `pipx` (for the security-tool installer)

## Install (one command)

```bash
git clone https://github.com/<you>/vajra.git ~/Projects/vajra
cd ~/Projects/vajra
./install.sh
```

`install.sh` does everything, idempotently:

1. backs up your existing `~/.config/opencode` (tar.gz)
2. copies the repo to `~/.vajra` and renders absolute paths (no hardcoded user)
3. installs the OpenCode config: primary mode `vajra`, 29 commands, 51 agents, skills, `opencode.json` with **one MCP server `vajra`**
4. migrates `pentest.env` → `vajra.env` (chmod 600) or creates it from the template
5. creates `~/.vajra/venv` with the runtime deps (`mcp`, `flask`, `requests`, `psutil`, `bs4`, `aiohttp`)
6. starts the engine API on `:8888` (systemd `--user` unit `vajra-engine.service`, or `nohup` fallback)
7. installs user-space security tools (pipx / go / GitHub releases / git / gem) — skip with `--skip-tools`
8. installs the `vajra` CLI at `~/.local/bin/vajra` and runs `vajra doctor`

Options: `--skip-tools`, `--with-camofox`, `--no-backup`.
Overrides: `VAJRA_HOME` (default `~/.vajra`), `OPENCODE_DIR` (default `~/.config/opencode`), `PYTHON_BIN`.

Then restart OpenCode so it loads the new config and the `vajra` MCP server.

### Optional components

```bash
# 1) Writeup corpus — plug & play (GitHub Release asset, ~157 MB compressed)
bash ~/.vajra/scripts/install-writeup-corpus.sh
#    -> downloads vajra-writeup-corpus.tar.gz from the repo's latest Release and
#       extracts metadata.db + index.faiss to ~/.local/share/vajra/writeups/
#    (no release yet? set VAJRA_CORPUS_URL=<url>, or pass a local .tar.gz path)

# 2) Semantic writeup search (faiss + sentence-transformers + torch CPU, ~1.5 GB)
bash ~/.vajra/scripts/install-writeup-rag.sh

# 3) Stealth browser (camofox-browser + Camoufox engine, Node ≥ 22, ~10 min)
bash ~/.vajra/scripts/install-camofox.sh
# or: ./install.sh --with-camofox

# 4) Optional apt/sudo tools (heavy/forensics/wireless/AD)
bash ~/.vajra/scripts/install-apt-tools.sh
```

**Writeup corpus without a release:** keyword search works from just
`metadata.db`; `search_payloads` / `search_techniques` work out of the box from
`rules/payloads.md`; `search_writeups` activates as soon as `metadata.db` is in
`~/.local/share/vajra/writeups/` (or set `WRITEUP_DB_DIR`). The corpus is not
committed to git (213 MB DB + 95 MB index — over GitHub's 100 MB file limit);
it is distributed as a Release asset. Maintainers package it with
`scripts/package-writeup-corpus.sh` and `gh release create v1.0.0 vajra-writeup-corpus.tar.gz`.

**Tools not installed by default:** see [`docs/OPTIONAL-TOOLS.md`](docs/OPTIONAL-TOOLS.md)
for the full list with install commands (metasploit, ghidra, angr, wireless
suites, sleuthkit/autopsy, recon-ng/spiderfoot, GUI apps, wfuzz/xsser/uro/
pwninit/hashpump, …). Engine wrappers for missing binaries were pruned, so the
MCP server never exposes a broken tool; `vajra doctor` and
`curl -s :8888/health | jq .tools_status` show what is present.

---

## Quickstart (prompt-driven — no slash commands needed)

Open `opencode` in a workspace (or anywhere; state is created on first use) and talk:

```
"I'm on HackerOne, program acme, scope is *.acme.com and api.acme.com"
   → intake.py writes scope.yaml/policy.md, inits brain, syncs graph, queues recon objective
   → then runs recon → ranks P1/P2/Kill → plans the first hunt

"do an in-depth recon and map the attack surface"
   → recon skill + engine recon tools → graph.py untested → intel_engine.py classes → OPPLAN

"hunt for XSS on api.acme.com"
   → loads the class skill → scope_check → graph untested --class xss → test matrix
   → prior-art search → dispatch xss-hunter subagent → record + coverage

"is this finding real?"
   → 7-Question Gate → validator → browser-verifier (if client-side) → devil's advocate
   → quality check → finding_gate.py record/check

"chain this open redirect"        → chain_plan + graph frontier + chain-builder
"write the report"                → finding_gate check (blocking) → dupcheck → PoC → report writer
"what should I do next?"          → statusline + plan + graph untested/frontier/evidence-gaps
"<something unclear>"             → route.py returns clarify → asks one multiple-choice question
```

Slash commands remain available as optional shorthand (`/hunt`, `/graph`, `/plan`,
`/gate`, `/intake`, `/validate`, `/report`, `/submit`, … — see `commands/`).

## CLI

```bash
vajra doctor            # verify config, venv, MCP server (141 tools), engine, tests
vajra graph sync        # rebuild knowledge.db from findings/coverage/brain
vajra graph untested --host example.com --limit 15
vajra graph frontier    # chain frontier from confirmed findings
vajra plan next         # pop next OPPLAN objective
vajra gate check <key>  # exit 0 only if validator/devil/quality/evidence all pass
vajra intake --platform hackerone --program acme --scope '*.acme.com'
vajra route "hunt for sqli"   # intent → skills + tool workflow
vajra scope <target>    # IN_SCOPE / OUT_OF_SCOPE / UNCERTAIN (exit 0/1/2)
vajra cost budget --check
vajra status
```

## Configuration & secrets

Credentials live in `~/.config/opencode/vajra.env` (chmod 600, **never committed** —
see `config/vajra.env.example`). Supported variables: `HACKERONE_USERNAME`,
`HACKERONE_TOKEN`, `H1_API_KEY`, `BUGCROWD_*`, `INTIGRITI_*`, `YESWEHACK_*`.
The unified MCP server loads this file itself; no shell wrapper is needed.
`WRITEUP_DB_DIR` and `HEXSTRIKE_URL` (default `http://localhost:8888`) are optional.

## Repository layout

```
vajra/
├── install.sh                 one-command installer
├── uninstall.sh               remove installed config/state (keeps backups)
├── verify.sh                  quick self-check (delegates to vajra doctor)
├── bin/vajra                  CLI wrapper  (+ bin/doctor.py)
├── config/
│   ├── opencode.json.template single MCP server "vajra"
│   ├── vajra.env.example
│   ├── agents/                51 agents (primary `vajra` + 49 subagents)
│   ├── commands/              29 slash commands
│   ├── skills/                18 top-level skills
│   ├── claude-bughunter/      67 class skills (MIT)
│   └── bugskill-ai/           162 domain playbooks + HackerOne corpus (MIT)
├── framework/
│   ├── tools/                 21 Python CLI tools (+ tests/)
│   ├── rules/                 10 doctrine files
│   ├── wordlists/             6 wordlists
│   ├── tests/                 66 unit tests
│   └── benchmark/             scoreboard for validation benchmarks
├── mcp/
│   ├── vajra/server.py        unified MCP server (multiplexer)
│   ├── hexstrike/             engine API server + MCP client (130 tools)
│   ├── bounty/                platform APIs (7 tools)
│   ├── writeup/               prior-art search (4 tools)
│   └── requirements.txt       venv deps
├── scripts/
│   ├── install-tools.sh       user-space tool installer (pipx/go/git/gem)
│   ├── install-camofox.sh     stealth browser installer
│   └── install-writeup-rag.sh semantic search (optional)
└── docs/
```

## Dependencies

- **Python venv** (`~/.vajra/venv`): `mcp>=1.30,<2`, `flask`, `requests`, `psutil`, `beautifulsoup4`, `aiohttp`
- **Engine binaries** (installed by `scripts/install-tools.sh`, user-space): nmap, gobuster, feroxbuster, ffuf, sqlmap, nikto, wpscan, amass, subfinder, httpx, katana, nuclei, dalfox, gau, waybackurls, dirsearch, arjun, wafw00f, paramspider, x8, jaeles, hakrawler, anew, qsreplace, wfuzz, burpsuite, zaproxy; cloud: prowler, scout-suite, trivy, checkov, kube-hunter, kube-bench, terrascan, docker-bench-security; pwn: pwntools, ROPgadget, ropper, one_gadget, checksec, volatility3, libc-database; osint: theHarvester, sherlock, shodan, censys, fierce, dnsenum; AD: smbmap, netexec, enum4linux-ng; plus rustscan, searchsploit, dotdotpwn, ml/forensics tooling.
- **Not installed / wrappers pruned**: metasploit, msfvenom, ghidra, angr, falco, clair, cloudmapper, pacu, autorecon, xsser, hashpump, pwninit, uro, responder, nbtscan, arp-scan, enum4linux (classic), storm/apt-only forensics & wireless suites. Run `vajra doctor` to see what is available.

## What is NOT installed by default (quick list)

- **Heavy / apt-only**: metasploit, msfvenom, ghidra, angr, clair, falco, cloudmapper, pacu, autorecon
- **Wireless/AD**: aircrack-ng suite, kismet, responder, nbtscan, arp-scan, enum4linux (classic), evil-winrm
- **Forensics**: sleuthkit, autopsy, bulk-extractor, scalpel, outguess, stegsolve
- **Password**: medusa, patator, ophcrack, hashcat-utils, hash-identifier
- **OSINT**: recon-ng, spiderfoot, maltego; **GUI**: postman, insomnia
- **PyPI/Go issues on 3.14**: wfuzz, xsser, uro, pwninit, hashpump (use ffuf/dalfox or install manually)
- **Engine health false-negatives (work anyway)**: `api-schema-analyzer`, `graphql-scanner`, `jwt-analyzer` are pure Python/curl tools in the engine.
- **Optional add-ons**: writeup corpus (Release asset), semantic RAG deps, camofox.

Full table + install commands: **[`docs/OPTIONAL-TOOLS.md`](docs/OPTIONAL-TOOLS.md)**.

## Verify

```bash
vajra doctor                 # full end-to-end check
cd ~/.vajra/framework && python3 -m pytest tests -q   # 66 unit tests
curl -s http://127.0.0.1:8888/health | jq .total_tools_available
```

## Uninstall

```bash
./uninstall.sh               # removes ~/.vajra + opencode config items it installed (backup remains)
```

## Credits & license

Vajra (the glue, routing, state layer, unified MCP server, installer) is released
under the **MIT License** (see `LICENSE`). It builds on and bundles other
open-source projects — see `NOTICE` for attributions: HexStrike AI (engine API),
pentest-agents (methodology/framework), Claude-BugHunter skill pack,
BugSkill AI (MIT, SecurityTalent), and the public HackerOne hacktivity references.
Those components remain under their respective licenses.
