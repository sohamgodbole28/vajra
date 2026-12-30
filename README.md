# Vajra — वज्र

**A prompt-driven bug-bounty and penetration-testing framework for AI coding agents.**

[![CI](https://github.com/sohamgodbole28/vajra/actions/workflows/ci.yml/badge.svg)](https://github.com/sohamgodbole28/vajra/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/sohamgodbole28/vajra)](https://github.com/sohamgodbole28/vajra/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org)

> *Vajra* (Sanskrit: **वज्र** — "thunderbolt", the indestructible weapon of Indra).
> One word for a tool that hits the weakest point and doesn't break.

Vajra turns an LLM chat session into a disciplined offensive-security workflow.
You describe intent in plain language; Vajra routes it to the right skill, runs the
right tools, and records everything it learns in durable workspace state — so the
next step is a graph query, not a guess or a memory of the chat.

Built and maintained by **[Soham Godbole](https://github.com/sohamgodbole28)** to
make bug-bounty hunting with an AI agent reproducible, evidence-driven, and
actually pleasant to use — one prompt, one MCP server, one command to install.

> **Lineage.** Vajra is built on the **HexStrike AI MCP** execution engine and
> several public offensive-security references (see [Lineage](#lineage--acknowledgements)).
> It is a personalised integration: the tooling is wired together and reworked into
> a prompt-driven bug-bounty framework with natural-language routing, a
> self-updating attack-surface graph, deterministic validation gates, and a single
> unified MCP server. Not affiliated with or endorsed by the upstream authors.

---

## Why Vajra

Typical "AI pentest" setups are a pile of tools plus chat context that forgets what
was tested. Vajra fixes the three things that actually matter:

1. **Prompt-driven, not command-driven.** Say *"hunt for XSS on api.example.com"* or
   *"do in-depth recon and map the attack surface"*. Vajra loads the matching skill,
   runs the workflow, records the result. Unclear requests get one multiple-choice
   clarifying question instead of a guess. Slash commands remain as optional shorthand.
2. **State that compounds.** A self-updating SQLite attack-surface graph, a durable
   OPPLAN objective queue, an engagement brain, and a deterministic finding-validation
   gate live on disk — not in a chat transcript. Resume any hunt with
   `vajra graph brief` / `vajra plan next`.
3. **One surface for everything.** A single MCP server (**`vajra`**, 141 tools)
   multiplexes the execution engine (130), bug-bounty platform APIs (7), and
   prior-art/writeup search (4). Install once; any MCP-capable coding agent can
   use it.

---

## Lineage & acknowledgements

Vajra stands on open-source work, and is explicit about it:

| Project | Role in Vajra | License / source |
|---|---|---|
| **[HexStrike AI](https://github.com/0x4m4/hexstrike-ai)** | Execution engine (`mcp/hexstrike/hexstrike_server.py`) + MCP client wrappers (pruned build) — the 130 execution tools on `:8888`. | MIT, 0x4m4 |
| **[pentest-agents](https://github.com/H-mmer/pentest-agents)** | Methodology & framework foundations: rules, brain, scope/intel tooling, coverage, tests, benchmark; extended here with the graph, OPPLAN, intake and finding-gate layer. | MIT, H-mmer |
| **Claude-BugHunter skill pack** | 67 vulnerability-class hunting skills (`config/claude-bughunter/skills/`), de-duplicated against the core skills. | see upstream repo |
| **[BugSkill AI](https://github.com/SecurityTalent/bugskill-ai)** | 122 domain playbooks (recon → AI/LLM → mobile/Web3 → DevSecOps) + public HackerOne hacktivity references. | MIT, SecurityTalent |
| **HackerOne public hacktivity** | Prior-art / severity-calibration data (`config/bugskill-ai/hackerone_public_reports.json`). Writeup corpus is a Release asset, not committed. | public data |

**What Vajra adds on top:** natural-language routing + clarification (`route.py`),
engagement intake (`intake.py`), the self-updating attack-surface graph (`graph.py`),
durable OPPLAN (`plan.py`), the deterministic finding gate (`finding_gate.py`), budget
stop checks (`cost.py budget`), the unified MCP server (`mcp/vajra/server.py`), the
`vajra` CLI, single-command portability, and this curated repository.

See [`NOTICE`](NOTICE) for full attribution.

---

## Highlights

- **Unified MCP server `vajra`** — **141 tools** behind one endpoint (engine + platform + writeup); works from OpenCode and any other MCP-capable coding agent.
- **Self-updating attack-surface graph** — `vajra graph strike` ranks weakest links (untested endpoint×class + sibling-replay candidates); `graph.py` refreshes from brain/coverage/gate writes and on every read. No manual sync.
- **Graph-first hunting** — prompts and `/hunt` require the graph-derived strike output in every hunter dispatch; testing and correlation use `strike` / `siblings` / `frontier`, not chat memory.
- **Deterministic validation gate** — validator, browser-verifier, devil's-advocate, quality-check and evidence-score are recorded to `evidence/gates.json`; `/report` and `/submit` are blocked until `vajra gate check <key>` exits 0.
- **Curated corpus** — 15 core skills + 67 class skills + 122 domain playbooks (deduplicated), 50 agents, 10 rule files, 6 wordlists, 20 framework CLI tools.
- **Reproducible** — one `./install.sh`; fast in-place updates (`./scripts/update.sh`) that never reinstall the venv/tools; 68 unit tests in CI.

---

## Architecture

```
                    any MCP-capable coding agent (OpenCode · Claude Code · Codex · Cursor · …)
                                         │  prompt / CLI
                       ┌─────────────────┴──────────────────┐
                 prompt-driven routing                framework CLI
                 (route.py + clarify)        (graph · plan · gate · intake · brain · cost · …)
                       │                                       │
                       └───────────────┬───────────────────────┘
                                       │
                            MCP server "vajra"  (141 tools, stdio)
                     ┌─────────────────┼──────────────────┐
                engine (130)      platform (7)       writeup (4)
           hexstrike_server :8888   H1/Bugcrowd/      FAISS/SQLite prior art
           (Flask execution API)    Intigriti/YesWeHack + rules/payloads.md
```

**State** (`./.claude/agent-memory-local/` + workspace files): `brain/`,
`knowledge.db` (graph), `plan.json` (OPPLAN), `evidence/gates.json`,
`evidence/<host>/coverage/*.json`, `findings.json`, `scope.yaml`, `policy.md`.

Details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) ·
[`docs/WORKFLOW.md`](docs/WORKFLOW.md) · [`docs/TOOLS.md`](docs/TOOLS.md) ·
[`docs/OPTIONAL-TOOLS.md`](docs/OPTIONAL-TOOLS.md) ·
[`docs/AGENT-INTEGRATION.md`](docs/AGENT-INTEGRATION.md) ·
[`AGENTS.md`](AGENTS.md).

---

## Requirements

- Linux (Kali / Debian / Ubuntu tested), **Python 3.10+** (3.14 tested)
- [OpenCode](https://opencode.ai) CLI (or any other MCP-capable agent — see [Using with other agents](#using-vajra-with-other-ai-coding-agents))
- `git`, `curl`, `tar`
- Optional: Node.js ≥ 22 (stealth browser), `go`, `gem`, `pipx` (for the user-space tool installer)

## Installation

```bash
git clone https://github.com/sohamgodbole28/vajra.git ~/Projects/vajra
cd ~/Projects/vajra
./install.sh
```

`install.sh` is idempotent and does the full wiring:

1. backs up an existing `~/.config/opencode` (`.tar.gz`)
2. installs the framework to `~/.vajra` and renders paths for the current user
3. installs the OpenCode config: primary mode `vajra`, 29 commands, 50 agents,
   15 core skills, the BugSkill AI and Claude-BugHunter packs, `opencode.json`
   with the single `vajra` MCP server
4. migrates `pentest.env` → `vajra.env` (chmod 600) or creates it from the template
5. creates `~/.vajra/venv` (`mcp`, `flask`, `requests`, `psutil`, `beautifulsoup4`, `aiohttp`)
6. starts the engine API on `:8888` (systemd `--user` `vajra-engine.service`, or `nohup`)
7. installs the `vajra` CLI and runs `vajra doctor`

| Option | Effect |
|---|---|
| `--skip-tools` | Skip the user-space security-tool installation |
| `--with-camofox` | Also install the optional stealth browser |
| `--no-backup` | Skip the OpenCode config backup |

Environment overrides: `VAJRA_HOME` (default `~/.vajra`), `OPENCODE_DIR`
(default `~/.config/opencode`), `PYTHON_BIN`.

Then **restart OpenCode** to load the config and the `vajra` MCP server.

### Writeup corpus (plug & play)

The corpus (`metadata.db` ~213 MB + `index.faiss` ~95 MB) ships as a **GitHub Release
asset**, not in git:

```bash
bash ~/.vajra/scripts/install-writeup-corpus.sh
# downloads vajra-writeup-corpus.tar.gz from the latest Release -> ~/.local/share/vajra/writeups/
# override with VAJRA_CORPUS_URL=<url> or pass a local .tar.gz path
```

Keyword search works from `metadata.db` alone; semantic view via
`scripts/install-writeup-rag.sh`; `search_payloads` / `search_techniques` work without
the corpus from `rules/payloads.md`.

### Optional tools

`scripts/install-tools.sh` installs the user-space tool set (pipx/go/git/GitHub
releases/gem, no sudo). Heavy/apt-only/GUI tools not installed by default
(metasploit, ghidra, angr, wireless suites, sleuthkit/autopsy, recon-ng, spiderfoot,
wfuzz/xsser/uro/pwninit/hashpump, …) are listed with install commands in
**[`docs/OPTIONAL-TOOLS.md`](docs/OPTIONAL-TOOLS.md)**. Engine wrappers for
unavailable binaries were pruned, so the MCP server never exposes a tool that
would fail on a missing binary.

---

## Updating (without reinstalling)

Already installed? Update **code + config only** — the venv, engine, tools, corpus,
credentials and your workspace state stay untouched:

```bash
cd ~/Projects/vajra
bash scripts/update.sh            # or: vajra update
# then restart OpenCode
```

What the fast update does:

- `git pull --ff-only` in your clone
- copies the changed repo files into `~/.vajra` (venv/engine/tools are **not** rebuilt)
- re-renders placeholders and refreshes the OpenCode config/skills/agents/commands
  (`vajra.env` is preserved; user-added skills are overlaid, not deleted)
- **never touches** `~/.config/opencode/vajra.env`, `scope.yaml`, `.claude/agent-memory-local/`,
  `findings.json`, `evidence/` — the graph rebuilds itself automatically on next read

Options: `vajra update --check` (update + `vajra doctor`), `vajra update --full`
(fall back to `install.sh --skip-tools` — rebuilds venv/config if dependencies changed).
After the update, `vajra version` shows the new version and `vajra doctor` verifies.

Manual equivalent if you prefer no script: `git pull --ff-only` then
`./install.sh --skip-tools` (the installer is idempotent).

---

## Quickstart (prompt-driven)

Open your agent in a workspace and talk:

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
graph strike/brief → class hypotheses → hunter subagent → evidence/coverage →
validation gates → report. See [`docs/WORKFLOW.md`](docs/WORKFLOW.md).

## Using Vajra with other AI coding agents

Vajra's engine is a standard stdio **MCP server** (`vajra`, 141 tools), so Claude
Code, Codex, Cursor or any MCP-capable agent can drive it too:

```bash
scripts/print-mcp-config.sh claude    # claude mcp add --scope user vajra -- ~/.vajra/venv/bin/python ~/.vajra/mcp/vajra/server.py
scripts/print-mcp-config.sh codex     # codex mcp add vajra -- <python> <server.py>
scripts/print-mcp-config.sh json      # generic {"mcpServers": {...}} JSON for Cursor/other clients
```

- Repository guidance for AI coding agents: **[`AGENTS.md`](AGENTS.md)**
- Full integration guide (tool catalogue, agent loop, state CLI, troubleshooting):
  **[`docs/AGENT-INTEGRATION.md`](docs/AGENT-INTEGRATION.md)**

Short version for an agent: connect the MCP server, call `server_health`, use
`vajra graph strike/brief` before choosing what to test, record endpoints with
`vajra brain endpoint …` (graph auto-refreshes), and require
`vajra gate check <key>` before reporting.

---

## Unified MCP server — `vajra`

| Backend | Tools | Notes |
|---|---|---|
| engine | 130 | HexStrike-compatible execution API on `:8888` (pruned build) |
| platform | 7 | `list_platforms`, `get_program_scope`, `get_program_policy`, `search_hacktivity`, `sync_program`, `draft_report`, `submit_report` |
| writeup | 4 | `search_writeups`, `get_writeup`, `search_techniques`, `search_payloads` |

Credentials live in `~/.config/opencode/vajra.env` (chmod 600, git-ignored).
`WRITEUP_DB_DIR` and `HEXSTRIKE_URL` (default `http://localhost:8888`) are optional.

## CLI

```bash
vajra doctor                     # verify config, venv, MCP server (141 tools), engine, tests
vajra update [--check|--full]    # fast in-place update from the git clone
vajra mcp-config [claude|codex|json]   # print MCP config for another agent
vajra graph strike --host <t>    # weakest links: ranked untested endpoint×class + replay candidates
vajra graph brief --host <t>     # strike + chain frontier + evidence gaps (auto-refreshed)
vajra graph untested --host <t> [--class c]
vajra graph siblings <endpoint>  # correlated endpoints (path skeleton / shared params)
vajra graph frontier             # chain frontier from confirmed findings
vajra plan next | add | done <id> --result "…"
vajra gate record <key> …  ·  vajra gate check <key>    # exit 0 required before reporting
vajra intake --platform hackerone --program acme --scope '*.acme.com'
vajra route "hunt for sqli"
vajra scope <target>             # IN_SCOPE / OUT_OF_SCOPE / UNCERTAIN (exit 0/1/2)
vajra cost budget --check
vajra brain brief <target>       # engagement memory
vajra status
```

## Workspace state

```
.claude/agent-memory-local/
  brain/          targets, tested vectors, exhausted techniques, capability graph, session log
  plan.json       OPPLAN objective queue (target/class/budget/artifact/abort)
  knowledge.db    SQLite attack-surface graph (self-updating; rebuilt on read/write)
evidence/gates.json                     deterministic validation-gate records
evidence/<host>/coverage/<class>.json   per-host×class coverage
findings.json  scope.yaml  policy.md  cost-tracking.json
```

## Skills, agents & rules

- **Skills:** 15 core (hunt-xss/idor/rce/oauth/business-logic/info-disclosure/llm-ai,
  recon-methodology, hunting-methodology, report-writing, triage-validation,
  sast-methodology, vuln-classes, null200ok-bug-bounty, bugskill-ai router);
  67 Claude-BugHunter class skills; 122 BugSkill AI domain playbooks (router-loaded).
  Overlapping skills were de-duplicated, keeping the most comprehensive per class.
- **Agents:** primary `vajra` + 49 subagents (hunters, validators, recon,
  browser-verifier, SAST pipeline, chain/report pipeline).
- **Rules:** hunting rules, mistakes, never-submit list, chain table, payloads,
  WAF-bypass ladder, untrusted-output discipline, identities, vendor status,
  techniques — plus 6 wordlists.

## Repository layout

```
vajra/
├── AGENTS.md                          guidance for AI coding agents (dev + MCP usage)
├── install.sh  uninstall.sh  verify.sh  CHANGELOG.md  VERSION
├── bin/vajra (+ doctor.py)            CLI
├── config/                            agents (50) · commands (29) · skills (15) · claude-bughunter · bugskill-ai
│                                      opencode.json.template · vajra.env.example
├── framework/                         tools/ (20) · rules/ (10) · wordlists/ (6) · tests/ (68) · benchmark/
├── mcp/                               vajra/ (unified server) · hexstrike/ · bounty/ · writeup/ · requirements.txt
├── scripts/                           install-tools.sh · install-apt-tools.sh · install-camofox.sh
│                                      install-writeup-corpus.sh · install-writeup-rag.sh
│                                      update.sh · print-mcp-config.sh · package-writeup-corpus.sh
├── docs/                              ARCHITECTURE · WORKFLOW · TOOLS · OPTIONAL-TOOLS · AGENT-INTEGRATION
└── .github/workflows/ci.yml
```

## Testing

```bash
cd ~/.vajra/framework && python3 -m pytest tests -q      # 68 tests
cd ~/Projects/vajra/framework && python3 -m pytest tests -q
```

CI runs the same suite plus shell and Python syntax checks on every push.

## License

The Vajra glue (routing, state layer, unified MCP server, installer, docs) is
released under the **MIT License** — see [`LICENSE`](LICENSE). Bundled third-party
components remain under their own licenses — see [`NOTICE`](NOTICE).

Use Vajra only against systems you own or are explicitly authorized in writing to test.
