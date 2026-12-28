#!/usr/bin/env python3
"""
Vajra MCP server — one MCP endpoint for the whole Vajra toolkit.

It multiplexes three backends behind a single `vajra` MCP server:

  engine    HexStrike-compatible execution API tools (recon / scan / exploit)
            -> ../hexstrike/hexstrike_mcp.py  (HTTP client to hexstrike_server.py)
  platform  bug-bounty platform APIs (scope / policy / hacktivity / reports)
            -> ../bounty/server.py
  writeup   offline prior-art search (writeups / techniques / payloads)
            -> ../writeup/server.py

Run:  python3 mcp/vajra/server.py
Config env:
  VAJRA_ENV_FILE      optional KEY=VALUE file (default ~/.config/opencode/vajra.env)
  HEXSTRIKE_URL       engine URL (default http://localhost:8888)
  WRITEUP_DB_DIR      writeup corpus dir (default ~/.local/share/vajra/writeups)
  (platform credentials: HACKERONE_*, BUGCROWD_*, INTIGRITI_*, YESWEHACK_*)
"""
from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool

HERE = Path(__file__).resolve().parent
MCP_ROOT = HERE.parent


def _load_env() -> None:
    """Load KEY=VALUE env file (if any) without overriding already-set vars."""
    candidates = []
    if os.environ.get("VAJRA_ENV_FILE"):
        candidates.append(Path(os.environ["VAJRA_ENV_FILE"]).expanduser())
    candidates.append(Path.home() / ".config/opencode/vajra.env")
    for path in candidates:
        if not path.is_file():
            continue
        try:
            for raw in path.read_text().splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                if line.startswith("export "):
                    line = line[len("export "):]
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        except OSError:
            pass
        break
    # sensible defaults for the unified server
    os.environ.setdefault("HEXSTRIKE_URL", "http://localhost:8888")
    os.environ.setdefault("WRITEUP_DB_DIR", str(Path.home() / ".local/share/vajra/writeups"))


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class _Backends:
    """Lazy-initialised multiplexer over the three tool backends."""

    def __init__(self) -> None:
        self.ready = False
        self.tool_kind: dict[str, str] = {}
        self.hex_fm = None
        self.hex_tools: list = []
        self.bounty = None
        self.bounty_tools: list = []
        self.writeup = None
        self.writeup_tools: list = []
        self.warnings: list[str] = []

    async def ensure(self) -> None:
        if self.ready:
            return
        self.ready = True
        _load_env()

        # ---- engine (HexStrike-compatible execution API) ----
        try:
            hs = _load_mod("vajra_hexstrike_mcp", MCP_ROOT / "hexstrike" / "hexstrike_mcp.py")
            client = hs.HexStrikeClient(os.environ.get("HEXSTRIKE_URL", "http://localhost:8888"))
            fm = hs.setup_mcp_server(client)
            tools = await fm.list_tools()
            self.hex_fm = fm
            self.hex_tools = tools
            for t in tools:
                self.tool_kind[t.name] = "hex"
        except Exception as exc:  # engine down -> still serve the other tools
            self.warnings.append(f"engine backend unavailable: {exc}")
            print(f"[vajra-mcp] engine backend unavailable: {exc}", file=sys.stderr)

        # ---- platform + writeup (low-level MCP servers) ----
        for kind, subdir in (("bounty", "bounty"), ("writeup", "writeup")):
            try:
                mod = _load_mod(f"vajra_{kind}_server", MCP_ROOT / subdir / "server.py")
                tools = await mod.list_tools()
                setattr(self, f"{kind}_tools", tools)
                setattr(self, kind, mod)
                for t in tools:
                    if t.name in self.tool_kind:
                        self.warnings.append(f"duplicate tool name {t.name}; keeping {self.tool_kind[t.name]}")
                        continue
                    self.tool_kind[t.name] = kind
            except Exception as exc:
                self.warnings.append(f"{kind} backend unavailable: {exc}")
                print(f"[vajra-mcp] {kind} backend unavailable: {exc}", file=sys.stderr)

        for w in self.warnings:
            print(f"[vajra-mcp] warning: {w}", file=sys.stderr)


server = Server("vajra")
_back = _Backends()


@server.list_tools()
async def list_tools() -> list[Tool]:
    await _back.ensure()
    out: list[Tool] = []
    for t in _back.hex_tools:
        out.append(Tool(
            name=t.name,
            description=t.description or "",
            inputSchema=t.inputSchema or {"type": "object", "properties": {}},
        ))
    for t in list(_back.bounty_tools) + list(_back.writeup_tools):
        if _back.tool_kind.get(t.name) in ("bounty", "writeup"):
            out.append(t)
    return out


@server.call_tool()
async def call_tool(name: str, arguments: dict | None):
    await _back.ensure()
    arguments = arguments or {}
    kind = _back.tool_kind.get(name)
    if kind == "bounty":
        return await _back.bounty.call_tool(name, arguments)
    if kind == "writeup":
        return await _back.writeup.call_tool(name, arguments)
    if kind == "hex" and _back.hex_fm is not None:
        res = await _back.hex_fm.call_tool(name, arguments)
        # FastMCP returns (content_blocks, structured_dict); the low-level
        # server handler expects content blocks.
        if isinstance(res, tuple):
            return res[0]
        return res
    raise ValueError(f"vajra: unknown tool '{name}'")


async def _run() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
