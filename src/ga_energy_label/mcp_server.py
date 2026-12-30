"""Zero-dependency pure-stdlib MCP Server (JSON-RPC 2.0 over stdio) for ga-energy-label."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .badge_svg import render_badge
from .dot_matrix import render_terminal_hud
from .extractor import extract_text
from .scorer import grade_artifact, grade_coauthorship, verify_receipt
from .stamp_block import default_sticker_path, is_stampable, refuse_overwriting_input, remove_blocks
from .stamper import stamp_markdown_file

STYLE_ENUM = ["dot", "micro", "stamp", "card"]
THEME_ENUM = ["dark", "light"]
LANG_ENUM = ["auto", "zh", "en", "bi"]

TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "grade_artifact",
        "description": "Grade a document (.md/.txt/.pptx/.docx/.html) or text into 1-5 Human-AI Energy Tiers with Claude-HUD dot-matrix bar, SVG sticker (`dot`/`micro`/`stamp`/`card`), or `--stamp` Markdown footer.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Optional path to .md/.txt/.pptx/.docx/.html/.pdf file."},
                "text": {"type": "string", "description": "Raw text content (used if file_path is omitted)."},
                "title": {"type": "string", "description": "Display title on the energy label."},
                "style": {"type": "string", "enum": STYLE_ENUM, "default": "dot"},
                "theme": {"type": "string", "enum": THEME_ENUM, "default": "dark"},
                "lang": {"type": "string", "enum": LANG_ENUM, "default": "auto"},
                "svg_out": {"type": "string", "description": "Optional output path to save the SVG sticker."},
                "stamp_markdown": {"type": "boolean", "description": "If true and file_path is .md, auto-stamp sticker at bottom of file."},
            },
        },
    },
    {
        "name": "grade_coauthorship",
        "description": "Grade non-wordcount Human Sovereign % vs AI Amplification % from human prompts/notes + final deliverable into Tier 1-5.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "human_seed": {"type": "string", "description": "Human prompts, rough notes, voice transcript, or review edits."},
                "human_file": {"type": "string", "description": "Optional file path for human notes/prompts."},
                "final_output": {"type": "string", "description": "Final co-authored text."},
                "output_file": {"type": "string", "description": "Optional file path (.md/.pptx/.docx/.txt) for final deliverable."},
                "title": {"type": "string", "description": "Deliverable title."},
                "style": {"type": "string", "enum": STYLE_ENUM, "default": "dot"},
                "theme": {"type": "string", "enum": THEME_ENUM, "default": "dark"},
                "lang": {"type": "string", "enum": LANG_ENUM, "default": "auto"},
                "svg_out": {"type": "string", "description": "Optional output path to save the SVG sticker."},
                "stamp_markdown": {"type": "boolean", "description": "If true and output_file is .md, auto-stamp sticker at bottom."},
            },
        },
    },
    {
        "name": "render_energy_badge",
        "description": "Render an SVG energy label (`dot` HUD strip, `micro` 20px pill, `stamp` PPT corner plate, or `card` 5-bar plate).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "result": {"type": "object", "description": "Result dict returned by grade_artifact or grade_coauthorship."},
                "style": {"type": "string", "enum": STYLE_ENUM, "default": "dot"},
                "theme": {"type": "string", "enum": THEME_ENUM, "default": "dark"},
                "lang": {"type": "string", "enum": LANG_ENUM, "default": "auto"},
                "out_path": {"type": "string", "description": "Optional file path to write the SVG."},
            },
            "required": ["result"],
        },
    },
    {
        "name": "verify_energy_receipt",
        "description": "Verify locally whether a document/text still matches its GA-EL tamper-evident receipt.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "receipt": {"type": "string", "description": "Receipt string starting with GA-EL-..."},
                "file_path": {"type": "string", "description": "Optional file path to verify."},
                "text": {"type": "string", "description": "Raw text to verify if file_path is omitted."},
                "human_seed": {"type": "string", "description": "Human seed text (required when verifying coauth receipts)."},
            },
            "required": ["receipt"],
        },
    },
]


def _resolve_input(text_val: str | None, file_val: str | None) -> str:
    return extract_text(file_val) if file_val else (text_val or "")


def _attach_visuals(res: dict[str, Any], args: dict[str, Any], target_file: str | None) -> dict[str, Any]:
    lang = str(args.get("lang", "auto"))
    style = str(args.get("style", "dot"))
    theme = str(args.get("theme", "dark"))
    res["terminal_hud"] = render_terminal_hud(res, lang=lang)
    svg_out = args.get("svg_out")
    default_svg = default_sticker_path(target_file) if args.get("stamp_markdown") and target_file else None
    refuse_overwriting_input(svg_out or default_svg, target_file, args.get("human_file"))
    if svg_out:
        out = Path(str(svg_out)).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_badge(res, style=style, theme=theme, lang=lang), encoding="utf-8")
        res["svg_path"] = str(out)
    if args.get("stamp_markdown") and target_file and is_stampable(target_file):
        res.update(stamp_markdown_file(target_file, res, style=style, theme=theme, lang=lang, svg_path=svg_out))
    return res


def _tool_grade_artifact(args: dict[str, Any], lang: str) -> dict[str, Any]:
    fpath = args.get("file_path")
    content = _resolve_input(args.get("text"), fpath)
    if args.get("stamp_markdown") and is_stampable(fpath):
        content = remove_blocks(content)
    title = args.get("title") or (Path(fpath).name if fpath else "Artifact")
    return _attach_visuals(grade_artifact(content, title=title, lang=lang), args, fpath)


def _tool_grade_coauth(args: dict[str, Any], lang: str) -> dict[str, Any]:
    opath = args.get("output_file")
    h_txt = _resolve_input(args.get("human_seed"), args.get("human_file"))
    o_txt = _resolve_input(args.get("final_output"), opath)
    if args.get("stamp_markdown") and is_stampable(opath):
        o_txt = remove_blocks(o_txt)
    title = args.get("title") or (Path(opath).name if opath else "Co-Authored Deliverable")
    return _attach_visuals(grade_coauthorship(h_txt, o_txt, title=title, lang=lang), args, opath)


def _tool_render_badge(args: dict[str, Any], lang: str) -> dict[str, Any]:
    style = str(args.get("style", "dot"))
    theme = str(args.get("theme", "dark"))
    svg = render_badge(args["result"], style=style, theme=theme, lang=lang)
    if not args.get("out_path"):
        return {"svg": svg}
    out = Path(str(args["out_path"])).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    return {"saved_to": str(out), "bytes": len(svg.encode("utf-8"))}


def _tool_verify_receipt(args: dict[str, Any], _lang: str) -> dict[str, Any]:
    content = _resolve_input(args.get("text"), args.get("file_path"))
    return verify_receipt(content, str(args["receipt"]), str(args.get("human_seed", "")))


TOOL_HANDLERS = {
    "grade_artifact": _tool_grade_artifact,
    "grade_coauthorship": _tool_grade_coauth,
    "render_energy_badge": _tool_render_badge,
    "verify_energy_receipt": _tool_verify_receipt,
}


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        raise ValueError(f"Unknown tool: {name}")
    return handler(args, str(args.get("lang", "auto")))


def _rpc_tools_call(req_id: Any, params: dict[str, Any]) -> dict[str, Any]:
    try:
        payload = _call_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": text}]}}
    except Exception as exc:  # noqa: BLE001
        return {"jsonrpc": "2.0", "id": req_id, "result": {"isError": True, "content": [{"type": "text", "text": f"Error: {exc}"}]}}


def handle_rpc_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 message and return response dict (or None for notifications)."""
    req_id = msg.get("id")
    if req_id is None:
        return None
    method = msg.get("method", "")
    params = msg.get("params") or {}
    if method == "initialize":
        proto = params.get("protocolVersion") or "2024-11-05"
        info = {"protocolVersion": proto, "capabilities": {"tools": {}}, "serverInfo": {"name": "ga-energy-label", "version": __version__}}
        return {"jsonrpc": "2.0", "id": req_id, "result": info}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SPEC}}
    if method == "tools/call":
        return _rpc_tools_call(req_id, params)
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def _read_message(stream: Any) -> tuple[dict[str, Any] | None, str]:
    line = stream.readline()
    if not line:
        return None, "eof"
    if line.lower().startswith(b"content-length:"):
        length = int(line.split(b":", 1)[1].strip())
        while True:
            hdr = stream.readline()
            if hdr in (b"\r\n", b"\n", b""):
                break
        body = stream.read(length)
        return json.loads(body.decode("utf-8")), "framed"
    stripped = line.strip()
    if not stripped:
        return {}, "skip"
    return json.loads(stripped.decode("utf-8")), "jsonl"


def _write_message(stream: Any, payload: dict[str, Any], mode: str) -> None:
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if mode == "framed":
        stream.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii") + encoded)
    else:
        stream.write(encoded + b"\n")
    stream.flush()


def run_stdio_server() -> int:
    """Run MCP server loop over stdin/stdout supporting both JSONL and Content-Length framing."""
    inp = sys.stdin.buffer
    out = sys.stdout.buffer
    while True:
        msg, mode = _read_message(inp)
        if mode == "eof":
            return 0
        if mode == "skip" or msg is None:
            continue
        resp = handle_rpc_request(msg)
        if resp is not None:
            _write_message(out, resp, mode)


if __name__ == "__main__":
    raise SystemExit(run_stdio_server())
