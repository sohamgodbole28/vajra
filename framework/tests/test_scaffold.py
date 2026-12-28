from __future__ import annotations

from pathlib import Path

from tools.scaffold import scaffold


def test_scaffold_installs_project_provider_assets(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    workspace = tmp_path / "hackerone-demo"

    scaffold("hackerone", "demo", str(workspace))

    claude = (workspace / "CLAUDE.md").read_text(encoding="utf-8")
    assert "Authorized Security Testing — Hackerone / demo" in claude
    assert "vajra Repository Maintenance" not in claude

    assert (workspace / "tools" / "graph.py").exists()
    assert (workspace / "tools" / "plan.py").exists()
    assert (workspace / "rules" / "hunting.md").exists()
    assert (workspace / "wordlists" / "common.txt").exists()
    assert (workspace / "mcp-bounty-server" / "server.py").exists()
    assert not (workspace / "tools" / "installer").exists()
    assert not list(workspace.rglob("*.pa-backup"))


def test_scaffold_update_preserves_custom_claude_notes(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    workspace = tmp_path / "bugcrowd-demo"

    scaffold("bugcrowd", "demo", str(workspace))
    claude_path = workspace / "CLAUDE.md"
    claude_path.write_text(
        claude_path.read_text(encoding="utf-8") + "\ncustom workspace note\n",
        encoding="utf-8",
    )

    scaffold("bugcrowd", "demo", str(workspace))

    claude = claude_path.read_text(encoding="utf-8")

    assert "custom workspace note" in claude
    assert (workspace / "tools" / "graph.py").exists()
    assert not list(workspace.rglob("*.pa-backup"))
