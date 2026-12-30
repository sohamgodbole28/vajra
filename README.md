# Vajra — वज्र

**A prompt-driven bug-bounty and penetration-testing framework for [OpenCode](https://opencode.ai).**

[![CI](https://github.com/sohamgodbole28/vajra/actions/workflows/ci.yml/badge.svg)](https://github.com/sohamgodbole28/vajra/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/sohamgodbole28/vajra)](https://github.com/sohamgodbole28/vajra/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org)

Vajra (*Sanskrit: vajra, "thunderbolt" — the indestructible weapon of Indra*) turns an
LLM chat session into a disciplined offensive-security workflow. You describe
intent in plain language; the framework routes it to the right skill, runs the right
tools, and records everything it learns in durable workspace state — attack-surface
graph, finding gates, and an objective queue.

> **Lineage.** Vajra is built on the **HexStrike AI MCP** execution engine and
> several public offensive-security references (listed under
> [Lineage & acknowledgements](#lineage--acknowledgements)). The tooling is not a
> fresh rewrite of those projects: Vajra wires them together and reworks them into a
> **prompt-driven bug-bounty framework** — natural-language routing, a durable
> knowledge/state layer, deterministic validation gates, and a single unified MCP
> server. It is an independent, personalised integration and is not affiliated with
> or endorsed by the upstream authors.

---

## Highlights

- **Prompt-driven, not command-driven** — say *"hunt for XSS on api.example.com"* or
  *"do in-depth recon and map the attack surface"*; Vajra loads the matching skill,
  runs the workflow, and records the result. Slash commands exist only as optional
  shorthand. Unclear requests get one multiple-choice clarifying question.
- **One unified MCP server (`vajra`)** — **141 tools** behind a single endpoint:
  130 execution tools (HexStrike-compatible engine), 7 bug-bounty platform tools
  (HackerOne / Bugcrowd / Intigriti / YesWeHack), 4 prior-art/writeup search tools.
- **State on disk, not in the chat** — a rebuildable SQLite attack-surface graph,
  an OPPLAN objective queue, a deterministic finding-validation gate, and an
  engagement brain. Resuming a session is `vajra plan next` + `vajra graph untested`.
- **Deterministic validation gates** — `validator`, `browser-verifier`,
  `devil's-advocate`, `quality-check`, `evidence-score` are recorded to
  `evidence/gates.json`; `/report` and `/submit` are blocked until `vajra gate check`
  exits 0. The model cannot self-certify past it.
- **Curated skill corpus** — 15 core + 67 class-hunting skills + 122 BugSkill AI
  domain playbooks (deduplicated), 50 agents, 10 doctrine/rule files and 6 wordlists.
- **Reproducible single-command install** — OS/user-independent, no hardcoded paths;
  one `./install.sh` sets up config, venv, engine, MCP server, CLI and tools.
- **Measured, not hoped** — 66 framework unit tests in CI; a benchmark scoreboard
  (`framework/benchmark/score.py`) for comparing runs against a case set.

---

## Lineage & acknowledgements

Vajra is an integration and personalisation layer on top of open-source work:

| Project | Role in Vajra | License / source |
|---|---|---|
| **[HexStrike AI](https://github.com/0x4m4/hexstrike-ai)** | Execution engine (`mcp/hexstrike/hexstrike_server.py`) and the MCP client wrappers (pruned build) — the 130 execution tools on `:8888`. | MIT, 0x4m4 |
| **[pentest-agents](https://github.com/H-mmer/pentest-agents)** | Methodology and framework foundations: rules, `brain.py`, `scope_check.py`, coverage/intel tooling, tests, benchmark harness; extended here with the graph, OPPLAN, intake and finding-gate layer. | MIT, H-mmer |
| **Claude-BugHunter skill pack** | 67 vulnerability-class hunting skills (`config/claude-bughunter/skills/`), de-duplicated against the core skills. | see upstream repo |
| **[BugSkill AI](https://github.com/SecurityTalent/bugskill-ai)** | 122 domain playbooks (recon → AI/LLM → DevSecOps → mobile/Web3) + public HackerOne hacktivity report references. | MIT, SecurityTalent |
| **HackerOne public hacktivity** | Prior-art / severity-calibration data (`config/bugskill-ai/hackerone_public_reports.json`). The writeup search corpus is distributed as a Release asset, not committed. | public data |

**What Vajra adds / changes on top of the references:** natural-language intent
routing and clarification (`route.py`), engagement intake (`intake.py`), the SQLite
attack-surface graph (`graph.py`), durable OPPLAN (`plan.py`), the deterministic
finding gate (`finding_gate.py`), budget checks (`cost.py budget`), the unified MCP
server (`mcp/vajra/server.py`), the `vajra` CLI, single-command portability, and
this curated/packaged repository.

See [`NOTICE`](NOTICE) for full attribution details.

---

## Architecture

```
                         OpenCode  ──  primary mode: vajra
                              │
                 prompt-driven routing  (route.py + clarify)
               ┌──────────────┼──────────────────────┐
        skills            framework CLI            subagents
  (hunt-*, triage,     (graph, plan, gate,      (xss-hunter, validator,
   bugskill-ai, …)      intake, brain, cost,      chain-builder, …)
                        scope, intel, …)
                              │
                   ┌──────────┴──────────┐
                   │  MCP server "vajra" │  141 tools · single endpoint
                   └──────────┬──────────┘
          ┌───────────────────┼────────────────────┐
     engine (130)        platform (7)         writeup (4)
   hexstrike_server     H1/Bugcrowd/          FAISS/SQLite prior art
   :8888 (Flask)        Intigriti/YesWeHack   + rules/payloads.md
```

Detailed docs: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) ·
[`docs/WORKFLOW.md`](docs/WORKFLOW.md) · [`docs/TOOLS.md`](docs/TOOLS.md) ·
[`docs/OPTIONAL-TOOLS.md`](docs/OPTIONAL-TOOLS.md)

---

## Requirements

- Linux (Kali / Debian / Ubuntu tested), **Python 3.10+** (3.14 tested)
- [OpenCode](https://opencode.ai) CLI — the chat entry point
- `git`, `curl`, `tar`
- Optional: Node.js ≥ 22 (camofox stealth browser), `go`, `gem`, `pipx` (for the
  user-space security-tool installer)

## Installation

```bash
git clone https://github.com/sohamgodbole28/vajra.git ~/Projects/vajra
cd ~/Projects/vajra
./install.sh
```

`install.sh` is idempotent and does the wiring end to end:

1. backs up an existing `~/.config/opencode` to a `.tar.gz`
2. installs the framework to `~/.vajra` and renders all paths for the current user
3. installs the OpenCode config: primary mode `vajra`, 29 commands, 50 agents,
   15 top-level skills, the BugSkill AI and Claude-BugHunter packs, and
   `opencode.json` with the single `vajra` MCP server
4. migrates `pentest.env` → `vajra.env` (chmod 600) or creates it from the template
5. creates `~/.vajra/venv` and installs runtime deps (`mcp`, `flask`, `requests`,
   `psutil`, `beautifulsoup4`, `aiohttp`)
6. starts the engine API on `:8888` via a `systemd --user` unit (`vajra-engine.service`),
   falling back to `nohup` if systemd user services are unavailable
7. installs the `vajra` CLI shim and runs `vajra doctor`

| Option | Effect |
|---|---|
| `--skip-tools` | Skip the user-space security-tool installation |
| `--with-camofox` | Also install the optional stealth browser |
| `--no-backup` | Skip the OpenCode config backup |

Environment overrides: `VAJRA_HOME` (default `~/.vajra`),
`OPENCODE_DIR` (default `~/.config/opencode`), `PYTHON_BIN`.

Then **restart OpenCode** to load the config and the `vajra` MCP server.

### Writeup corpus (plug & play)

The corpus (`metadata.db` ~213 MB + `index.faiss` ~95 MB) is too large for git; it
ships as a **GitHub Release asset**:

```bash
bash ~/.vajra/scripts/install-writeup-corpus.sh
# downloads vajra-writeup-corpus.tar.gz from the latest Release and extracts it to
# ~/.local/share/vajra/writeups/   (override with VAJRA_CORPUS_URL or a local path)
```

Keyword search works from `metadata.db` alone; semantic search (FAISS +
sentence-transformers) is optional via `scripts/install-writeup-rag.sh`.
`search_payloads` / `search_techniques` work without the corpus from
`rules/payloads.md`.

### Optional tools

`scripts/install-tools.sh` installs the user-space tool set (pipx/go/git/GitHub
releases/gem, no sudo). Heavy/apt-only/GUI tools that are **not installed by
default** (metasploit, ghidra, angr, wireless suites, sleuthkit/autopsy, recon-ng,
spiderfoot, wfuzz/xsser/uro/pwninit/hashpump, …) are documented with install
commands in **[`docs/OPTIONAL-TOOLS.md`](docs/OPTIONAL-TOOLS.md)**. Engine wrappers
for unavailable binaries were pruned, so the MCP server never exposes a tool that
would fail on a missing binary.

### Updating an existing install

```bash
cd ~/Projects/vajra          # your clone
git pull --ff-only
./scripts/update.sh          # = git pull + ./install.sh --skip-tools (idempotent)
# then restart OpenCode
```

`scripts/update.sh` re-installs config/venv/code into `~/.vajra` and refreshes the
OpenCode config; it **preserves** `~/.config/opencode/vajra.env`, your extra skills,
and all workspace state (`scope.yaml`, `.claude/agent-memory-local/`, `findings.json`,
`evidence/`). The attack-surface graph auto-rebuilds from your artifacts on the next
`graph.py` read — no migration step. `vajra doctor` confirms the new version.

### Verify & uninstall

```bash
vajra doctor                                          # full end-to-end check
cd ~/.vajra/framework && python3 -m pytest tests -q   # 66 unit tests
./uninstall.sh                                        # remove install (keeps backups + env)
```

---

## Quickstart (prompt-driven)

Open OpenCode in a workspace (state is created on first use) and speak:

```
"I'm on HackerOne, program acme, scope is *.acme.com and api.acme.com"
"do an in-depth recon and map the attack surface"
"hunt for XSS on api.acme.com"
"is this finding real?" / "validate this"
"chain this open redirect"
"write the report" / "submit it"
"what should I do next?"
```

Each line maps to a skill + workflow + state update: intake → scope check → recon →
graph sync → class hypotheses → hunter subagent → evidence/coverage → validation
gates → report. See [`docs/WORKFLOW.md`](docs/WORKFLOW.md) for the routing table.
Slash commands (`/hunt`, `/graph`, `/plan`, `/gate`, `/intake`, `/validate`,
`/report`, `/submit`, …) remain available as optional shorthand.

## Unified MCP server — `vajra`

| Backend | Tools | Notes |
|---|---|---|
| engine | 130 | HexStrike-compatible execution API on `:8888` (pruned build: unavailable wrappers removed) |
| platform | 7 | `list_platforms`, `get_program_scope`, `get_program_policy`, `search_hacktivity`, `sync_program`, `draft_report`, `submit_report` |
| writeup | 4 | `search_writeups`, `get_writeup`, `search_techniques`, `search_payloads` |

Credentials live in `~/.config/opencode/vajra.env` (chmod 600, git-ignored).
`WRITEUP_DB_DIR` and `HEXSTRIKE_URL` (default `http://localhost:8888`) are optional.

## CLI

```bash
vajra doctor            # verify config, venv, MCP server (141 tools), engine, tests
vajra graph sync        # rebuild the attack-surface graph (knowledge.db)
vajra graph untested --host example.com --limit 15
vajra graph frontier    # chain frontier from confirmed findings
vajra plan next         # pop the next OPPLAN objective
vajra gate check <key>  # exit 0 only when validator/devil/quality/evidence pass
vajra intake --platform hackerone --program acme --scope '*.acme.com'
vajra route "hunt for sqli"
vajra scope <target>    # IN_SCOPE / OUT_OF_SCOPE / UNCERTAIN (exit 0/1/2)
vajra cost budget --check
vajra status
```

## Workspace state

```
.claude/agent-memory-local/
  brain/          targets, tested vectors, exhausted techniques, capability graph, session log
  plan.json       OPPLAN objective queue (target/class/budget/artifact/abort)
  knowledge.db    SQLite attack-surface graph (rebuilt by `graph.py sync`)
evidence/gates.json                     deterministic validation-gate records
evidence/<host>/coverage/<class>.json   per-host×class coverage
findings.json  scope.yaml  policy.md  cost-tracking.json
```

## Skills, agents & rules

- **Skills:** 15 core (hunt-xss/idor/rce/oauth/business-logic/info-disclosure/llm-ai,
  recon-methodology, hunting-methodology, report-writing, triage-validation,
  sast-methodology, vuln-classes, null200ok-bug-bounty, bugskill-ai router),
  67 Claude-BugHunter class skills, 122 BugSkill AI playbooks (router-loaded).
  Overlapping skills were de-duplicated, keeping the most comprehensive version per class.
- **Agents:** primary `vajra` + 49 subagents (hunters, validators, recon,
  browser-verifier, SAST pipeline, chain/report pipeline).
- **Rules:** hunting rules, mistakes, never-submit list, chain table, payloads,
  WAF-bypass ladder, untrusted-output discipline, identities, vendor status,
  techniques — plus 6 wordlists.

## Repository layout

```
vajra/
├── install.sh  uninstall.sh  verify.sh
├── bin/vajra (+ doctor.py)            CLI
├── config/                            agents, commands, skills, claude-bughunter, bugskill-ai,
│                                      opencode.json.template, vajra.env.example
├── framework/                         tools/ (20) · rules/ (10) · wordlists/ (6) · tests/ · benchmark/
├── mcp/                               vajra/ (unified server) · hexstrike/ · bounty/ · writeup/ · requirements.txt
├── scripts/                           install-tools.sh · install-apt-tools.sh · install-camofox.sh
│                                      install-writeup-corpus.sh · install-writeup-rag.sh
├── docs/                              ARCHITECTURE · WORKFLOW · TOOLS · OPTIONAL-TOOLS
└── .github/workflows/ci.yml
```

## Testing

```bash
cd ~/.vajra/framework && python3 -m pytest tests -q
```

CI runs the same suite plus shell and Python syntax checks on every push.

## License

The Vajra glue (routing, state layer, unified MCP server, installer, docs) is
released under the **MIT License** — see [`LICENSE`](LICENSE). Bundled third-party
components remain under their own licenses — see [`NOTICE`](NOTICE).

Use Vajra only against systems you own or are explicitly authorized in writing to test.
