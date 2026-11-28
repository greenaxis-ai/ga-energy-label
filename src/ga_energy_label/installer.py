"""One-command cross-platform installer (`ga-energy-label setup`) for teams & GitHub users."""

from __future__ import annotations

import importlib.resources
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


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


def _load_bundled_skill_text() -> str:
    try:
        res = importlib.resources.files("ga_energy_label").joinpath("data/SKILL.md")
        if res.is_file():
            return res.read_text(encoding="utf-8")
    except (OSError, ModuleNotFoundError, AttributeError):
        pass
    repo_skill = Path(__file__).resolve().parents[2] / "SKILL.md"
    if repo_skill.is_file():
        return repo_skill.read_text(encoding="utf-8")
    raise FileNotFoundError("Bundled data/SKILL.md not found in ga_energy_label package.")


def _install_skill_copy(skills_dir: Path, skill_text: str, dry_run: bool = False) -> str:
    if not skills_dir.parent.exists():
        return ""
    dst = skills_dir / "ga-energy-label"
    if dst.is_symlink():
        return "preserved_symlink"
    if dry_run:
        return "would_update" if dst.exists() else "would_install"
    dst.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(dst / "SKILL.md", skill_text)
    return "installed"


def _register_json_mcp(cfg_path: Path, mcp_bin: str, require_exists: bool = False, dry_run: bool = False) -> bool:
    if require_exists and not cfg_path.is_file():
        return False
    if not cfg_path.parent.exists():
        return False
    data: dict[str, Any] = {}
    if cfg_path.is_file():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
        except ValueError:
            return False
    if dry_run:
        return True
    if cfg_path.is_file():
        _backup_file(cfg_path)
    mcp_path = shutil.which("ga-energy-label-mcp")
    entry = (
        {"command": mcp_path, "args": []}
        if mcp_path
        else {"command": sys.executable, "args": ["-m", "ga_energy_label.mcp_server"]}
    )
    data.setdefault("mcpServers", {})["ga-energy-label"] = entry
    _atomic_write_text(cfg_path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return True


def _remove_statusline(data: dict[str, Any], prev_cmd: str, settings_path: Path, dry_run: bool) -> str:
    if dry_run:
        return "would remove live HUD & restore previous statusLine"
    saved = data.pop("_gaEnergyLabelPrevStatusLine", "")
    if saved:
        data["statusLine"] = {"type": "command", "command": saved}
    elif "ga-energy-label" in prev_cmd or "ga_energy_label" in prev_cmd:
        data.pop("statusLine", None)
    _atomic_write_text(settings_path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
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


def _ensure_mcp_permission(data: dict[str, Any]) -> None:
    allow = data.setdefault("permissions", {}).setdefault("allow", [])
    if isinstance(allow, list) and "mcp__ga-energy-label" not in allow:
        allow.append("mcp__ga-energy-label")


def _wire_claude_statusline(
    settings_path: Path,
    cli_cmd: str,
    lang: str,
    remove: bool = False,
    dry_run: bool = False,
) -> str:
    if not settings_path.parent.exists():
        return "skipped (Claude Code not detected)"
    data = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.is_file() else {}
    prev_cmd = ((data.get("statusLine") or {}).get("command") or "").strip()
    if remove:
        if not dry_run and settings_path.is_file():
            _backup_file(settings_path)
        return _remove_statusline(data, prev_cmd, settings_path, dry_run)

    _ensure_mcp_permission(data)
    new_cmd, mode_note = _compose_statusline_cmd(data, prev_cmd, cli_cmd, lang)
    if dry_run:
        return f"would apply: {mode_note}"
    if settings_path.is_file():
        _backup_file(settings_path)
    data["statusLine"] = {"type": "command", "command": new_cmd}
    _atomic_write_text(settings_path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return mode_note


def run_all_in_one_setup(
    lang: str = "en",
    enable_hud: bool = True,
    remove_hud: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Auto-detect installed AI tools and wire MCP + Skill + Claude real-time statusLine."""
    home = Path.home()
    cli_cmd, mcp_bin = _resolve_cli_commands()
    report: dict[str, Any] = {
        "dry_run": dry_run,
        "mcp_wired": [],
        "skills_wired": [],
        "claude_hud": "unchanged",
        "warnings": [],
    }

    if remove_hud:
        report["claude_hud"] = _wire_claude_statusline(
            home / ".claude" / "settings.json", cli_cmd, lang, remove=True, dry_run=dry_run
        )
        return report

    claude_user_mcp = home / ".claude.json"
    if _register_json_mcp(claude_user_mcp, mcp_bin, require_exists=not (home / ".claude").exists(), dry_run=dry_run):
        report["mcp_wired"].append(str(claude_user_mcp))

    for mcp_cfg in (
        home / ".cursor" / "mcp.json",
        home / ".gemini" / "settings.json",
        home / ".gemini" / "config" / "mcp_config.json",
        home / ".kimi-code" / "mcp.json",
    ):
        if _register_json_mcp(mcp_cfg, mcp_bin, dry_run=dry_run):
            report["mcp_wired"].append(str(mcp_cfg))

    try:
        skill_text = _load_bundled_skill_text()
        for sk_dir in (
            home / ".claude" / "skills",
            home / ".codex" / "skills",
            home / ".gemini" / "skills",
            home / ".agents" / "skills",
            home / ".kimi-code" / "skills",
        ):
            status = _install_skill_copy(sk_dir, skill_text, dry_run=dry_run)
            if status:
                report["skills_wired"].append(f"{sk_dir} ({status})")
    except FileNotFoundError as exc:
        report["warnings"].append(str(exc))

    if enable_hud:
        report["claude_hud"] = _wire_claude_statusline(
            home / ".claude" / "settings.json", cli_cmd, lang, remove=False, dry_run=dry_run
        )
    return report
