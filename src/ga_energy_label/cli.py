"""Command-line interface for GreenAxis Human-AI 5-Tier Energy Label (`ga-energy-label`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .badge_svg import render_badge, render_inline_badge_svg
from .dot_matrix import render_terminal_hud
from .extractor import extract_text
from .installer import run_all_in_one_setup
from .live_hud import run_statusline
from .mcp_server import run_stdio_server
from .scorer import grade_artifact, grade_coauthorship, verify_receipt
from .stamp_block import default_sticker_path, is_stampable, refuse_overwriting_input, remove_blocks
from .stamper import stamp_markdown_file

SUBCOMMANDS = {"grade", "coauth", "verify", "mcp", "statusline", "setup"}


def _read_arg_or_file(text_val: str | None, file_val: str | None) -> str:
    if file_val:
        return extract_text(file_val)
    if text_val:
        return text_val
    if not sys.stdin.isatty():
        return sys.stdin.read()
    raise ValueError("Provide a file path, --file <path>, or --text <content>.")


def _write_outputs(result: dict[str, Any], args: argparse.Namespace, src_file: str | None) -> None:
    default_svg = default_sticker_path(src_file) if args.stamp and src_file else None
    for sticker in (args.svg or default_svg, args.inline_svg):
        refuse_overwriting_input(sticker, src_file, getattr(args, "human_file", None))
    if args.svg:
        out = Path(args.svg).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_badge(result, style=args.style, theme=args.theme, lang=args.lang), encoding="utf-8")
        result["svg_path"] = str(out)
    if args.inline_svg:
        iout = Path(args.inline_svg).expanduser()
        iout.parent.mkdir(parents=True, exist_ok=True)
        iout.write_text(render_inline_badge_svg(result, lang=args.lang, theme=args.theme), encoding="utf-8")
        result["inline_badge_path"] = str(iout)
    if args.stamp and src_file and is_stampable(src_file):
        stamped = stamp_markdown_file(src_file, result, style=args.style, theme=args.theme, lang=args.lang, svg_path=args.svg)
        result.update(stamped)


def _format_human_output(res: dict[str, Any], lang: str) -> str:
    lines = [render_terminal_hud(res, lang=lang)]
    if res.get("svg_path"):
        lines.append(f"↳ Sticker : {res['svg_path']}")
    if res.get("stamped_file"):
        lines.append(f"↳ Stamped : {res['stamped_file']}")
    return "\n".join(lines)


def _emit_and_exit_code(res: dict[str, Any], args: argparse.Namespace, src_file: str | None) -> int:
    _write_outputs(res, args, src_file)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else _format_human_output(res, args.lang))
    if args.fail_on_tier is not None and int(res["tier"]) >= args.fail_on_tier:
        return 3
    return 0


def _cmd_grade(args: argparse.Namespace) -> int:
    src = args.target_file or args.file
    text = _read_arg_or_file(args.text, src)
    if args.stamp and is_stampable(src):
        text = remove_blocks(text)
    title = args.title or (Path(src).name if src else "Artifact")
    res = grade_artifact(text, title=title, lang=args.lang)
    return _emit_and_exit_code(res, args, src)


def _cmd_coauth(args: argparse.Namespace) -> int:
    h_txt = _read_arg_or_file(args.human_text, args.human_file)
    o_txt = _read_arg_or_file(args.output_text, args.output_file)
    if args.stamp and is_stampable(args.output_file):
        o_txt = remove_blocks(o_txt)
    title = args.title or (Path(args.output_file).name if args.output_file else "Co-Authored Work")
    res = grade_coauthorship(h_txt, o_txt, title=title, lang=args.lang)
    return _emit_and_exit_code(res, args, args.output_file)


def _cmd_verify(args: argparse.Namespace) -> int:
    content = _read_arg_or_file(args.text, args.file)
    h_seed = extract_text(args.human_file) if args.human_file else (args.human_text or "")
    verdict = verify_receipt(content, args.receipt, h_seed)
    print(json.dumps(verdict, ensure_ascii=False, indent=2))
    return 0 if verdict.get("valid") else 2


def _add_common_output_args(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument("--title", help="Display title on the energy sticker")
    subparser.add_argument("--style", choices=["dot", "micro", "stamp", "card"], default="dot", help="Sticker size/style (default: dot)")
    subparser.add_argument("--theme", choices=["dark", "light"], default="dark", help="Color theme (default: dark)")
    subparser.add_argument("--lang", choices=["auto", "zh", "en", "bi"], default="auto")
    subparser.add_argument("--svg", help="Output path for SVG energy sticker")
    subparser.add_argument("--inline-svg", help="Output path for 20px micro pill SVG")
    subparser.add_argument("--stamp", action="store_true", help="Auto-inject sticker block at the bottom of Markdown file")
    subparser.add_argument("--fail-on-tier", type=int, choices=[1, 2, 3, 4, 5], default=None, help="Exit with code 3 if tier >= N")
    subparser.add_argument("--json", action="store_true", help="Output machine-readable JSON")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ga-energy-label",
        description="GreenAxis Human-AI 5-Tier Energy Label (Claude-HUD Dot-Matrix, Micro Pill, PPT Stamp & MCP)",
    )
    parser.add_argument("--version", action="version", version=f"ga-energy-label {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_grade = sub.add_parser("grade", help="Grade an artifact (.md/.txt/.pptx/.docx/.html/.pdf)")
    p_grade.add_argument("target_file", nargs="?", help="Optional positional path to input file")
    p_grade.add_argument("--file", "-f", help="Path to input file")
    p_grade.add_argument("--text", "-t", help="Raw text input")
    _add_common_output_args(p_grade)

    p_co = sub.add_parser("coauth", help="Grade non-wordcount Human Sovereign %% vs AI Amplification %%")
    p_co.add_argument("--human-file", help="Path to human prompts / rough notes")
    p_co.add_argument("--human-text", help="Raw human prompts / rough notes")
    p_co.add_argument("--output-file", help="Path to final deliverable (.md/.pptx/.docx/.txt)")
    p_co.add_argument("--output-text", help="Raw final deliverable text")
    _add_common_output_args(p_co)

    p_ver = sub.add_parser("verify", help="Verify tamper-evident GA-EL receipt locally")
    p_ver.add_argument("--receipt", "-r", required=True, help="Receipt string (GA-EL-...)")
    p_ver.add_argument("--file", "-f", help="Path to deliverable file")
    p_ver.add_argument("--text", "-t", help="Raw deliverable text")
    p_ver.add_argument("--human-file", help="Optional human notes file (for coauth receipts)")
    p_ver.add_argument("--human-text", help="Optional human notes text (for coauth receipts)")

    sub.add_parser("mcp", help="Start zero-dependency MCP Server over stdio")

    p_sl = sub.add_parser("statusline", help="Real-time Claude Code statusLine HUD hook")
    p_sl.add_argument("--chain", default="", help="Optional existing statusLine command to run first (e.g. claude-hud)")
    p_sl.add_argument("--lang", choices=["auto", "zh", "en"], default="en")

    p_set = sub.add_parser("setup", help="One-command all-in-one installer (MCP + Skill + Claude real-time HUD)")
    p_set.add_argument("--lang", choices=["zh", "en"], default="en")
    p_set.add_argument("--no-hud", action="store_true", help="Skip wiring Claude Code real-time statusLine")
    p_set.add_argument("--remove-hud", action="store_true", help="Remove live HUD and restore previous statusLine")
    p_set.add_argument("--dry-run", action="store_true", help="Preview changes without modifying config files")
    return parser


def _normalize_argv(argv: list[str]) -> list[str]:
    """Allow shorthand `ga-energy-label proposal.pptx --stamp` without typing `grade`."""
    if not argv or argv[0] in SUBCOMMANDS or argv[0] in ("-h", "--help", "--version"):
        return argv
    return ["grade", *argv]


def _cmd_setup(args: argparse.Namespace) -> int:
    rep = run_all_in_one_setup(
        lang=args.lang,
        enable_hud=not args.no_hud,
        remove_hud=args.remove_hud,
        dry_run=args.dry_run,
    )
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


def _dispatch_subcommand(args: argparse.Namespace) -> int:
    handlers = {
        "grade": _cmd_grade,
        "coauth": _cmd_coauth,
        "verify": _cmd_verify,
        "mcp": lambda _a: run_stdio_server(),
        "statusline": lambda a: run_statusline(chain_cmd=a.chain, lang=a.lang),
        "setup": _cmd_setup,
    }
    fn = handlers.get(args.command)
    return fn(args) if fn else 0


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(_normalize_argv(raw))
    try:
        return _dispatch_subcommand(args)
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
