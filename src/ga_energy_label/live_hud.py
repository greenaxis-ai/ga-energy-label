"""Real-time Claude Code `statusLine` HUD engine (reads live session transcript JSONL)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from .dot_matrix import resolve_render_lang
from .scorer import detect_text_lang, grade_coauthorship

ANSI_RESET = "\x1b[0m"
ANSI_DIM = "\x1b[2m"
TIER_ANSI: dict[int, tuple[str, str]] = {
    1: ("\x1b[38;2;16;185;129m", "本源级"),
    2: ("\x1b[38;2;52;211;153m", "精研级"),
    3: ("\x1b[38;2;245;158;11m", "均衡级"),
    4: ("\x1b[38;2;249;115;22m", "稀释级"),
    5: ("\x1b[38;2;239;68;68m", "无源级"),
}


import re

SYS_TAG_RE = re.compile(r"<(?:system-reminder|local-command|command-name|ide_[^>]*)>.*?</(?:system-reminder|local-command|command-name|ide_[^>]*)>", flags=re.DOTALL)


def _extract_item_text(item: dict[str, Any], role: str) -> str:
    itype = item.get("type")
    if itype == "text":
        return SYS_TAG_RE.sub("", str(item.get("text", ""))).strip()
    if role == "assistant" and itype == "tool_use":
        inp = item.get("input") or {}
        vals = [inp[k].strip() for k in ("content", "new_string", "replacement", "command") if isinstance(inp.get(k), str) and inp[k].strip()]
        return "\n".join(vals)
    return ""


def _extract_msg_text(content: Any, role: str = "") -> str:
    if isinstance(content, str):
        cleaned = SYS_TAG_RE.sub("", content).strip()
        return "" if cleaned.startswith("<") and cleaned.endswith(">") else cleaned
    if isinstance(content, list):
        parts = [_extract_item_text(it, role) for it in content if isinstance(it, dict)]
        return "\n".join(p for p in parts if p)
    return ""


def _parse_transcript_line(ln: str) -> tuple[str, str]:
    if not ln.startswith("{"):
        return "", ""
    try:
        obj = json.loads(ln)
    except ValueError:
        return "", ""
    msg = obj.get("message") or {}
    role = str(msg.get("role") or obj.get("type") or "")
    txt = _extract_msg_text(msg.get("content"), role=role)
    if not txt or txt.startswith(("<local-command", "<command-name>")):
        return "", ""
    return role, txt


def parse_session_transcript(jsonl_path: str | Path, max_bytes: int = 262_144) -> tuple[str, str, int]:
    """Read tail of a Claude Code session .jsonl and return (human_text, ai_text, user_turns)."""
    path = Path(jsonl_path).expanduser()
    if not path.is_file():
        return "", "", 0
    raw_bytes = path.read_bytes()[-max_bytes:]
    human_chunks: list[str] = []
    ai_chunks: list[str] = []
    for ln in raw_bytes.decode("utf-8", errors="ignore").splitlines():
        role, txt = _parse_transcript_line(ln)
        if role == "user":
            human_chunks.append(txt)
        elif role == "assistant":
            ai_chunks.append(txt)
    return "\n".join(human_chunks), "\n".join(ai_chunks), len(human_chunks)


def format_live_ansi_line(human_txt: str, ai_txt: str, turns: int, lang: str = "zh") -> str:
    """Format a 1-line ANSI colored dot-matrix bar for Claude Code real-time statusLine."""
    if not human_txt or not ai_txt:
        msg = "等待首轮对话后实时测算本源能效…" if lang != "en" else "Waiting for first turn…"
        return f"{ANSI_DIM}[PoHA HUD] ░░░░░░░░░░░░ {msg}{ANSI_RESET}"

    eff_lang = detect_text_lang(f"{human_txt}\n{ai_txt}") if lang == "auto" else lang
    res = grade_coauthorship(human_txt, ai_txt, title="Live Session", lang=eff_lang)
    use_lang = resolve_render_lang(res, eff_lang)
    tier = int(res["tier"])
    hp = int(res["human_sovereign_pct"])
    lev = res["sovereign_leverage_ratio"]
    color, cn_tag = TIER_ANSI[tier]
    en_tag = res["label_en"].split("·")[-1].strip()
    filled = max(1, min(12, round(12 * hp / 100.0)))
    bar = f"{color}{'█' * filled}{ANSI_RESET}{ANSI_DIM}{'░' * (12 - filled)}{ANSI_RESET}"
    if use_lang == "en":
        return f"{color}[PoHA L{tier}]{ANSI_RESET} {bar} {color}{hp}% Origin{ANSI_RESET} {ANSI_DIM}│{ANSI_RESET} Amp {lev} {ANSI_DIM}│{ANSI_RESET} {en_tag} {ANSI_DIM}({turns}t){ANSI_RESET}"
    return f"{color}[PoHA L{tier}]{ANSI_RESET} {bar} {color}{hp}% 本源{ANSI_RESET} {ANSI_DIM}│{ANSI_RESET} 倍增 {lev} {ANSI_DIM}│{ANSI_RESET} {tier}级·{cn_tag} {ANSI_DIM}({turns}轮){ANSI_RESET}"


def _run_chained_command(chain_cmd: str, raw_stdin: bytes) -> None:
    if not chain_cmd.strip():
        return
    try:
        proc = subprocess.run(
            chain_cmd,
            input=raw_stdin,
            shell=True,
            capture_output=True,
            timeout=4,
            check=False,
        )
        if proc.stdout:
            sys.stdout.buffer.write(proc.stdout)
            if not proc.stdout.endswith(b"\n"):
                sys.stdout.buffer.write(b"\n")
            sys.stdout.buffer.flush()
    except (OSError, subprocess.SubprocessError):
        pass


def run_statusline(chain_cmd: str = "", lang: str = "zh") -> int:
    """Entry point called by Claude Code after every turn with session JSON on stdin."""
    raw = b"" if sys.stdin.isatty() else sys.stdin.buffer.read(262_144)
    if chain_cmd:
        _run_chained_command(chain_cmd, raw)
    payload: dict[str, Any] = {}
    if raw.strip():
        try:
            payload = json.loads(raw.decode("utf-8", errors="ignore"))
        except ValueError:
            payload = {}
    t_path = payload.get("transcript_path") or ""
    h_txt, a_txt, turns = parse_session_transcript(t_path) if t_path else ("", "", 0)
    print(format_live_ansi_line(h_txt, a_txt, turns, lang=lang))
    return 0
