"""Claude-HUD inspired LED pixel dot-matrix SVG & terminal HUD renderer."""

from __future__ import annotations

import html
from typing import Any

# 5x7 bitmap glyphs for 'L' and digits '1'..'5'
GLYPHS_5X7: dict[str, tuple[str, ...]] = {
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
}

TIER_PALETTE: dict[int, tuple[str, str, str]] = {
    1: ("#10B981", "#059669", "ORIGIN"),
    2: ("#34D399", "#059669", "CRAFTED"),
    3: ("#F59E0B", "#D97706", "BALANCED"),
    4: ("#F97316", "#EA580C", "DILUTED"),
    5: ("#EF4444", "#DC2626", "HOLLOW"),
}


def _esc(val: str) -> str:
    return html.escape(str(val), quote=True)


def _render_led_glyph(ch: str, x0: int, y0: int, lit_color: str, dim_color: str) -> str:
    rows = GLYPHS_5X7.get(ch, GLYPHS_5X7["1"])
    rects: list[str] = []
    for r_idx, row in enumerate(rows):
        for c_idx, bit in enumerate(row):
            fill = lit_color if bit == "1" else dim_color
            rects.append(
                f'<rect x="{x0 + c_idx * 4}" y="{y0 + r_idx * 4}" width="3" height="3" rx="0.6" fill="{fill}"/>'
            )
    return "".join(rects)


def _render_stipple_bar(x0: int, y0: int, pct: int, lit_color: str, dim_color: str) -> str:
    cols = 24
    lit_cols = max(1, min(cols, round(cols * pct / 100.0)))
    cells: list[str] = []
    for col in range(cols):
        fill = lit_color if col < lit_cols else dim_color
        for row in range(4):
            cells.append(
                f'<rect x="{x0 + col * 5}" y="{y0 + row * 4}" width="3.4" height="2.8" rx="0.5" fill="{fill}"/>'
            )
    return "".join(cells)


def _trunc_visual(text: str, max_cols: int = 18) -> str:
    cols = 0
    out: list[str] = []
    for ch in text:
        w = 1 if ord(ch) < 128 else 2
        if cols + w > max_cols:
            return "".join(out).rstrip() + "…"
        out.append(ch)
        cols += w
    return "".join(out)


def resolve_render_lang(result: dict[str, Any], lang: str | None) -> str:
    """Choose concrete badge render language ('zh' or 'en') from explicit arg or graded result."""
    clean = str(lang or "").strip().lower()
    if clean in ("zh", "en"):
        return clean
    res_lang = str(result.get("lang") or "").strip().lower()
    if res_lang in ("zh", "en"):
        return res_lang
    return "en"


def _resolve_pct_and_meta(result: dict[str, Any], lang: str) -> tuple[int, str, str]:
    use_lang = resolve_render_lang(result, lang)
    tier = int(result["tier"])
    if result.get("mode") == "coauth":
        pct = int(result["human_sovereign_pct"])
        lev = str(result.get("sovereign_leverage_ratio", "1:1"))
        label = f"{pct}% 本源" if use_lang == "zh" else f"{pct}% Origin"
        sub = f"倍增 {lev}" if use_lang == "zh" else f"Amp {lev}"
        return pct, label, sub
    raw_pct = result.get("purity_score")
    pct = int(raw_pct) if raw_pct is not None else max(12, 108 - tier * 18)
    label = f"{pct}% 纯度" if use_lang == "zh" else f"{pct}% Purity"
    sub = "脱水自检" if use_lang == "zh" else "Self-Audit"
    return pct, label, sub


def render_dot_hud_svg(result: dict[str, Any], theme: str = "dark", lang: str = "auto") -> str:
    """Render a compact 392x56 Claude-HUD style pixel dot-matrix strip SVG."""
    use_lang = resolve_render_lang(result, lang)
    tier = int(result["tier"])
    dark_lit, light_lit, tag_en = TIER_PALETTE[tier]
    is_dark = theme != "light"
    bg = "#0D1117" if is_dark else "#F8FAFC"
    border = "#262C36" if is_dark else "#CBD5E1"
    fg = "#E6EDF3" if is_dark else "#0F172A"
    muted = "#7D8590" if is_dark else "#64748B"
    dim_dot = "#1F2630" if is_dark else "#E2E8F0"
    lit = dark_lit if is_dark else light_lit

    pct, primary_metric, sec_metric = _resolve_pct_and_meta(result, use_lang)
    short_sig = str(result.get("receipt", "GA-EL-L1"))[-6:]
    title_str = _trunc_visual(str(result.get("title", "Artifact")), max_cols=18)
    tier_word = result["label_cn"].split("·")[-1].strip() if use_lang == "zh" else tag_en

    led_l = _render_led_glyph("L", 14, 14, lit, dim_dot)
    led_n = _render_led_glyph(str(tier), 38, 14, lit, dim_dot)
    bar = _render_stipple_bar(74, 13, pct, lit, dim_dot)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="392" height="56" viewBox="0 0 392 56" role="img" aria-label="PoHA Energy L{tier} {primary_metric}">
  <rect x="0.5" y="0.5" width="391" height="55" rx="8" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <rect x="64" y="10" width="1" height="36" fill="{border}"/>
  {led_l}{led_n}
  {bar}
  <g font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="11">
    <text x="200" y="24" fill="{lit}" font-weight="700">{_esc(primary_metric)}</text>
    <text x="284" y="24" fill="{muted}">│</text>
    <text x="296" y="24" fill="{fg}" font-weight="600">{_esc(tier_word)}</text>
    <text x="74" y="43" fill="{muted}" font-size="10">PoHA · {_esc(sec_metric)} │ {_esc(title_str)}</text>
    <text x="378" y="43" fill="{muted}" font-size="10" text-anchor="end">#{_esc(short_sig)}</text>
  </g>
</svg>
"""


def render_terminal_hud(result: dict[str, Any], lang: str = "auto") -> str:
    """Render a 2-line Claude-HUD style Unicode dot-matrix status bar for terminals & plain text."""
    use_lang = resolve_render_lang(result, lang)
    tier = int(result["tier"])
    pct, primary_metric, sec_metric = _resolve_pct_and_meta(result, use_lang)
    filled = max(1, min(16, round(16 * pct / 100.0)))
    bar = "█" * filled + "░" * (16 - filled)
    _, _, tag_en = TIER_PALETTE[tier]
    short_sig = str(result.get("receipt", ""))[-12:]
    if use_lang == "zh":
        verdict = result["label_cn"]
        notes = result.get("highlights_cn") or []
        first_note = notes[0].split("：")[0] if notes else "本地已核验"
        line2 = f"✓ {first_note} │ ✓ 本地零外网 │ ✓ 回执 #{short_sig}"
    else:
        verdict = f"Tier {tier} · {tag_en}"
        notes = result.get("highlights_en") or []
        first_note = notes[0].split(":")[0] if notes else "Local Verified"
        line2 = f"✓ {first_note} │ ✓ Zero-Network │ ✓ Receipt #{short_sig}"
    line1 = f"[PoHA L{tier}] {bar} {primary_metric} │ {sec_metric} │ {verdict}"
    slops = result.get("slop_lines") or []
    if not slops:
        return f"{line1}\n{line2}"
    hints = [f"  ⚠ L{item['line']}: {item['reason']} -> {item['snippet']}" for item in slops[:2]]
    return "\n".join([line1, line2, *hints])
