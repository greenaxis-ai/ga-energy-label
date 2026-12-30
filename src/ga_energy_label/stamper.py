"""Idempotent Markdown footer stamper (`--stamp`) for zero-friction document badging."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .badge_svg import render_badge
from .dot_matrix import render_terminal_hud, resolve_render_lang
from .stamp_block import END_TAG, START_TAG, default_sticker_path, refuse_overwriting_input, remove_blocks


def stamp_markdown_file(
    md_path: str | Path,
    result: dict[str, Any],
    style: str = "dot",
    theme: str = "dark",
    lang: str = "auto",
    svg_path: str | Path | None = None,
) -> dict[str, str]:
    """Save SVG sticker alongside Markdown file and inject/update an inline footer block."""
    use_lang = resolve_render_lang(result, lang)
    target = Path(md_path).expanduser().resolve()
    badge_file = Path(svg_path).expanduser().resolve() if svg_path else default_sticker_path(target)
    refuse_overwriting_input(badge_file, target)
    badge_file.parent.mkdir(parents=True, exist_ok=True)
    badge_file.write_text(render_badge(result, style=style, theme=theme, lang=use_lang), encoding="utf-8")

    rel_svg = os.path.relpath(badge_file, start=target.parent).replace("\\", "/")
    hud_txt = render_terminal_hud(result, lang=use_lang)
    alt = "人机共创能效标" if use_lang == "zh" else "Human-AI Energy Label"
    block = (
        f"\n\n{START_TAG}\n"
        f"---\n"
        f"![{alt}]({rel_svg})\n\n"
        f"```text\n{hud_txt}\n```\n"
        f"{END_TAG}\n"
    )
    raw = target.read_text(encoding="utf-8")
    updated = remove_blocks(raw).rstrip() + block
    target.write_text(updated, encoding="utf-8")
    return {"stamped_file": str(target), "svg_path": str(badge_file), "relative_svg": rel_svg}
