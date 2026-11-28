"""One-command cross-platform installer (`ga-energy-label setup`) for teams & GitHub users."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def _backup_file(path: Path) -> Path | None:
    if not path.is_file():
        return None
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = path.with_name(f"{path.name}.bak-{stamp}")
    shutil.copy2(path, bak)
    return bak


def _resolve_cli_commands() -> tuple[str, str]:
    cli_bin = shutil.which("ga-energy-label")
    mcp_bin = shutil.which("ga-energy-label-mcp")
    if cli_bin and mcp_bin:
        return cli_bin, mcp_bin
    py = sys.executable
    return f'"{py}" -m ga_energy_label.cli', f'"{py}" -m ga_energy_label.mcp_server'


def _install_skill_copy(skills_dir: Path) -> bool:
    repo_skill = Path(__file__).resolve().parents[2] / "SKILL.md"
    if not skills_dir.parent.exists() or not repo_skill.is_file():
        return False
    dst = skills_dir / "ga-energy-label"
    if dst.is_symlink() or dst.is_dir():
        return True
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo_skill, dst / "SKILL.md")
    return True


def _register_json_mcp(cfg_path: Path, mcp_bin: str) -> bool:
    if not cfg_path.parent.exists():
        return False
    data: dict[str, Any] = {}
    if cfg_path.is_file():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
        except ValueError:
            return False
        _backup_file(cfg_path)
    mcp_path = shutil.which("ga-energy-label-mcp")
    entry = (
        {"command": mcp_path, "args": []}
        if mcp_path
        else {"command": sys.executable, "args": ["-m", "ga_energy_label.mcp_server"]}
    )
    data.setdefault("mcpServers", {})["ga-energy-label"] = entry
    cfg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def _remove_statusline(data: dict[str, Any], prev_cmd: str, settings_path: Path) -> str:
    saved = data.pop("_gaEnergyLabelPrevStatusLine", "")
    if saved:
        data["statusLine"] = {"type": "command", "command": saved}
    elif "ga-energy-label" in prev_cmd or "ga_energy_label" in prev_cmd:
        data.pop("statusLine", None)
    settings_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return "removed live HUD & restored previous statusLine"


def _compose_statusline_cmd(data: dict[str, Any], prev_cmd: str, cli_cmd: str, lang: str) -> tuple[str, str]:
    already = "ga-energy-label" in prev_cmd or "ga_energy_label" in prev_cmd
    if already:
        return prev_cmd, "already active in Claude Code statusLine"
    if prev_cmd:
        data["_gaEnergyLabelPrevStatusLine"] = prev_cmd
        escaped = prev_cmd.replace('"', '\\"')
        return f'{cli_cmd} statusline --lang {lang} --chain "{escaped}"', "chained below existing statusLine (e.g. claude-hud preserved)"
    return f"{cli_cmd} statusline --lang {lang}", "activated as Claude Code real-time statusLine"


def _wire_claude_statusline(settings_path: Path, cli_cmd: str, lang: str, remove: bool = False) -> str:
    if not settings_path.parent.exists():
        return "skipped (Claude Code not detected)"
    data: dict[str, Any] = {}
    if settings_path.is_file():
        data = json.loads(settings_path.read_text(encoding="utf-8"))
        _backup_file(settings_path)

    prev_cmd = ((data.get("statusLine") or {}).get("command") or "").strip()
    if remove:
        return _remove_statusline(data, prev_cmd, settings_path)

    allow = data.setdefault("permissions", {}).setdefault("allow", [])
    if isinstance(allow, list) and "mcp__ga-energy-label" not in allow:
        allow.append("mcp__ga-energy-label")

    new_cmd, mode_note = _compose_statusline_cmd(data, prev_cmd, cli_cmd, lang)
    data["statusLine"] = {"type": "command", "command": new_cmd}
    settings_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return mode_note


def run_all_in_one_setup(lang: str = "zh", enable_hud: bool = True, remove_hud: bool = False) -> dict[str, Any]:
    """Auto-detect installed AI tools and wire MCP + Skill + Claude real-time statusLine."""
    home = Path.home()
    cli_cmd, mcp_bin = _resolve_cli_commands()
    report: dict[str, Any] = {"mcp_wired": [], "skills_wired": [], "claude_hud": "unchanged"}

    if remove_hud:
        report["claude_hud"] = _wire_claude_statusline(home / ".claude" / "settings.json", cli_cmd, lang, remove=True)
        return report

    for mcp_cfg in (
        home / ".claude" / ".claude.json",
        home / ".cursor" / "mcp.json",
        home / ".gemini" / "settings.json",
        home / ".gemini" / "config" / "mcp_config.json",
        home / ".kimi-code" / "mcp.json",
    ):
        if _register_json_mcp(mcp_cfg, mcp_bin):
            report["mcp_wired"].append(str(mcp_cfg))

    for sk_dir in (
        home / ".claude" / "skills",
        home / ".codex" / "skills",
        home / ".gemini" / "skills",
        home / ".agents" / "skills",
        home / ".kimi-code" / "skills",
    ):
        if _install_skill_copy(sk_dir):
            report["skills_wired"].append(str(sk_dir))

    if enable_hud:
        report["claude_hud"] = _wire_claude_statusline(home / ".claude" / "settings.json", cli_cmd, lang, remove=False)
    return report
