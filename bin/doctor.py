#!/usr/bin/env python3
"""vajra doctor — verify the Vajra installation end-to-end."""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

VAJRA_HOME = Path(os.environ.get("VAJRA_HOME", Path.home() / ".vajra"))
OPENCODE_DIR = Path(os.environ.get("OPENCODE_DIR", Path.home() / ".config/opencode"))
VENV_PY = VAJRA_HOME / "venv" / "bin" / "python"

ok = True


def chk(label: str, cond: bool, detail: str = "") -> None:
    global ok
    print(f"  {'✓' if cond else '✗'} {label}" + (f"  — {detail}" if detail else ""))
    if not cond:
        ok = False


def warn(label: str, detail: str = "") -> None:
    print(f"  ! {label}" + (f"  — {detail}" if detail else ""))


def http_health(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=4) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


async def check_mcp() -> None:
    """Launch the unified vajra MCP server over stdio and list its tools."""
    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
    except Exception as exc:
        chk("mcp client library importable", False, str(exc))
        return

    py = str(VENV_PY) if VENV_PY.exists() else sys.executable
    params = StdioServerParameters(command=py, args=[str(VAJRA_HOME / "mcp" / "vajra" / "server.py")])

    async def run() -> None:
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                t = await s.list_tools()
                names = [x.name for x in t.tools]
                chk("unified MCP server lists tools", len(names) >= 100, f"{len(names)} tools")
                for expect in ("nmap_scan", "list_platforms", "search_payloads"):
                    chk(f"  tool '{expect}' exposed", expect in names)
                chk("  cross-server collision-free", len(names) == len(set(names)))

    try:
        await run()
    except Exception as exc:
        chk("unified MCP server starts", False, str(exc))


def main() -> int:
    print("Vajra doctor")
    print("=" * 50)

    # install tree
    chk("VAJRA_HOME exists", VAJRA_HOME.is_dir(), str(VAJRA_HOME))
    chk("framework tools present", (VAJRA_HOME / "framework" / "tools" / "graph.py").exists())
    chk("framework rules present", (VAJRA_HOME / "framework" / "rules" / "hunting.md").exists())
    chk("framework wordlists present", (VAJRA_HOME / "framework" / "wordlists" / "common.txt").exists())
    chk("unified MCP server present", (VAJRA_HOME / "mcp" / "vajra" / "server.py").exists())
    chk("engine source present", (VAJRA_HOME / "mcp" / "hexstrike" / "hexstrike_server.py").exists())

    # opencode config
    cfg_path = OPENCODE_DIR / "opencode.json"
    cfg = {}
    try:
        cfg = json.loads(cfg_path.read_text())
    except Exception:
        pass
    servers = list((cfg.get("mcp", {}) or {}).get("servers", {}).keys())
    chk("opencode.json present", cfg_path.exists())
    chk("single 'vajra' MCP server configured", servers == ["vajra"], f"servers={servers}")
    chk("agents installed", (OPENCODE_DIR / "agents" / "vajra.md").exists(),
        f"{len(list((OPENCODE_DIR / 'agents').glob('*.md')))} agents")
    chk("commands installed", (OPENCODE_DIR / "commands" / "hunt.md").exists(),
        f"{len(list((OPENCODE_DIR / 'commands').glob('*.md')))} commands")
    chk("skills installed", (OPENCODE_DIR / "skills" / "hunt-xss" / "SKILL.md").exists(),
        f"{len(list((OPENCODE_DIR / 'skills').glob('*/SKILL.md')))} top-level skills")
    chk("env file present", (OPENCODE_DIR / "vajra.env").exists())

    # venv + deps
    chk("venv python present", VENV_PY.exists(), str(VENV_PY))
    if VENV_PY.exists():
        r = subprocess.run([str(VENV_PY), "-c", "import mcp, flask, requests; print('ok')"],
                           capture_output=True, text=True)
        chk("venv deps (mcp, flask, requests)", r.returncode == 0, r.stderr.strip()[:80])

    # engine
    h = http_health("http://127.0.0.1:8888/health")
    if h:
        chk("engine API healthy", bool(h.get("all_essential_tools_available")),
            f"{h.get('total_tools_available')}/{h.get('total_tools_count')} binaries available")
    else:
        warn("engine API not reachable on :8888 (start: systemctl --user start vajra-engine, or run install.sh)")

    # unified MCP
    if VENV_PY.exists():
        try:
            asyncio.run(check_mcp())
        except Exception as exc:
            chk("unified MCP server starts", False, str(exc))

    # tool suite tests
    tests = VAJRA_HOME / "framework" / "tests"
    if tests.is_dir():
        r = subprocess.run(["/usr/bin/python3", "-m", "pytest", "tests", "-q", "--no-header"],
                           cwd=str(VAJRA_HOME / "framework"), capture_output=True, text=True)
        line = (r.stdout.strip().splitlines() or [""])[-1]
        chk("framework test suite", r.returncode == 0, line)

    print("=" * 50)
    print("RESULT:", "OK" if ok else "FAILURES (see above)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
