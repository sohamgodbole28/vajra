# Claude-BugHunter on OpenCode

Installed: 2026-11-21

## Layout

- Upstream clone: `__HOME__/Claude-BugHunter`
- Skills source: `/root/.config/opencode/claude-bughunter/skills` (83 skills)
- Agent/mode: `/root/.config/opencode/agents/bughunter.md`
- Registered in: `/root/.config/opencode/opencode.json` → `skills[]`

## Collision handling

Eight IDs already existed in the global skill pack (`hunt-idor`, `hunt-xss`, `hunt-oauth`,
`hunt-rce`, `hunt-business-logic`, `hunt-llm-ai`, `report-writing`, `triage-validation`).
Those are installed with a `cbh-` prefix so the existing global versions are not overwritten.

## Usage

TUI: select the **bughunter** agent from the agent switcher.

CLI:

```sh
opencode run --agent bughunter "scope and recon example.com (authorized)"
```

## Update

```sh
cd __HOME__/Claude-BugHunter && git pull
rsync -a --delete __HOME__/Claude-BugHunter/skills/ \
  /root/.config/opencode/claude-bughunter/skills/
# re-apply the cbh- prefix to the 8 collision IDs listed above, then:
opencode reload
```
