"""Multi-size Swiss & Dot-Matrix Energy Label SVG renderers (micro / dot / stamp / card)."""

from __future__ import annotations

import html
from typing import Any

from .dot_matrix import TIER_PALETTE, render_dot_hud_svg, resolve_render_lang

BAR_ROWS: tuple[tuple[int, str, int, str, str], ...] = (
    (1, "#059669", 84, "1 本源级", "1 ORIGIN"),
    (2, "#10B981", 108, "2 精研级", "2 CRAFTED"),
    (3, "#F59E0B", 132, "3 均衡级", "3 BALANCED"),
    (4, "#F97316", 156, "4 稀释级", "4 DILUTED"),
    (5, "#DC2626", 180, "5 无源级", "5 HOLLOW"),
)


def _esc(val: str) -> str:
    return html.escape(str(val), quote=True)


def _trunc(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def render_inline_badge_svg(result: dict[str, Any], lang: str = "auto", theme: str = "dark") -> str:
    """Style `micro`: 20px tall GitHub/Notion inline pill with geometric vector bolt & 5-dot meter."""
    use_lang = resolve_render_lang(result, lang)
    tier = int(result["tier"])
    dark_lit, light_lit, tag_en = TIER_PALETTE[tier]
    accent = dark_lit if theme != "light" else light_lit
    left_bg = "#0F172A" if theme != "light" else "#1E293B"
    if result.get("mode") == "coauth":
        hp = result["human_sovereign_pct"]
        right = f"L{tier} · {hp}% 本源" if use_lang == "zh" else f"L{tier} · {hp}% Origin"
    else:
        right = f"L{tier} · {result['label_cn'].split('·')[-1].strip()}" if use_lang == "zh" else f"L{tier} · {tag_en}"

    dots = "".join(
        f'<circle cx="{68 + i * 6}" cy="10" r="2" fill="{accent if i < (6 - tier) else "#475569"}"/>'
        for i in range(5)
    )
    lw = 102
    vis_px = sum(11 if ord(c) >= 128 else 7 for c in right)
    rw = max(88, vis_px + 20)
    total = lw + rw
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="20" viewBox="0 0 {total} 20" role="img" aria-label="PoHA {right}">
  <rect width="{lw}" height="20" rx="4" fill="{left_bg}"/>
  <rect x="{lw - 4}" width="{rw + 4}" height="20" rx="4" fill="{accent}"/>
  <rect x="{lw - 4}" width="4" height="20" fill="{accent}"/>
  <path d="M11 3.5L6.8 10.5H10.2L9.2 16.5L13.8 9.2H10.3L11 3.5Z" fill="{accent}"/>
  <text x="19" y="13.5" fill="#F8FAFC" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5" font-weight="700">PoHA</text>
  {dots}
  <text x="{lw + rw // 2}" y="13.5" fill="#091E16" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC',sans-serif" font-size="10.5" font-weight="800" text-anchor="middle">{_esc(right)}</text>
</svg>
"""


def _theme_tokens(theme: str) -> tuple[str, str, str, str]:
    if theme == "dark":
        return "#0D1117", "#F8FAFC", "#8B949E", "#30363D"
    return "#FFFFFF", "#0F172A", "#64748B", "#CBD5E1"


def _stamp_metric_text(result: dict[str, Any], use_lang: str, tag_en: str) -> str:
    if result.get("mode") == "coauth":
        hp = result["human_sovereign_pct"]
        lev = result.get("sovereign_leverage_ratio", "1:1")
        return f"本源 {hp}% · 倍增 {lev}" if use_lang == "zh" else f"ORIGIN {hp}% · AMP {lev}"
    tier = int(result["tier"])
    raw_pct = result.get("purity_score")
    pct = int(raw_pct) if raw_pct is not None else max(12, 108 - tier * 18)
    return f"纯度 {pct}% · 脱水自检" if use_lang == "zh" else f"{pct}% PURITY · {tag_en}"


def render_stamp_svg(result: dict[str, Any], lang: str = "auto", theme: str = "light") -> str:
    """Style `stamp`: Compact 236x108 Swiss corner spec plate for PPT slides & PDF colophons."""
    use_lang = resolve_render_lang(result, lang)
    tier = int(result["tier"])
    bg, fg, muted, dark_brd = _theme_tokens(theme)
    border = dark_brd if theme == "dark" else "#0F172A"
    dark_lit, light_lit, tag_en = TIER_PALETTE[tier]
    active_c = dark_lit if theme == "dark" else light_lit

    mini_bars = "".join(
        f'<rect x="14" y="{30 + (lv - 1) * 11}" width="{w // 2 + 16}" height="8" rx="1.5" fill="{color}" opacity="{"1" if lv == tier else "0.28"}"/>'
        for lv, color, w, _, _ in BAR_ROWS
    )
    metric = _stamp_metric_text(result, use_lang, tag_en)
    tag_word = result["label_cn"].split("·")[-1].strip() if use_lang == "zh" else tag_en
    short_sig = str(result.get("receipt", "GA-EL"))[-8:]
    hdr = "绿轴本源能效标" if use_lang == "zh" else "POHA ENERGY STAMP"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="236" height="108" viewBox="0 0 236 108" role="img" aria-label="PoHA Stamp L{tier}">
  <rect x="1" y="1" width="234" height="106" rx="8" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <text x="14" y="20" fill="{fg}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="9.5" font-weight="800" letter-spacing="0.4">{_esc(hdr)}</text>
  <text x="222" y="20" fill="{muted}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="9" text-anchor="end">#{_esc(short_sig)}</text>
  {mini_bars}
  <rect x="136" y="30" width="86" height="52" rx="6" fill="{active_c}"/>
  <text x="179" y="61" fill="#FFFFFF" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="24" font-weight="900" text-anchor="middle">L{tier}</text>
  <text x="179" y="76" fill="#FFFFFF" font-family="-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif" font-size="8.5" font-weight="700" text-anchor="middle">{_esc(tag_word)}</text>
  <text x="14" y="98" fill="{fg}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="9.5" font-weight="700">{_esc(metric)}</text>
</svg>
"""


def _card_bar_label(cn_lbl: str, en_lbl: str, bar_lang: str) -> str:
    if bar_lang == "zh":
        return cn_lbl
    if bar_lang == "en":
        return en_lbl
    return f"{cn_lbl} · {en_lbl.split()[1]}"


def _render_card_bars(tier: int, bar_lang: str, fg: str, bg: str) -> str:
    bars: list[str] = []
    ptr_text = "{lv} 级" if bar_lang == "zh" else "LEVEL {lv}"
    for lv, color, width, cn_lbl, en_lbl in BAR_ROWS:
        y = 44 + (lv - 1) * 22
        txt = _card_bar_label(cn_lbl, en_lbl, bar_lang)
        bars.append(
            f'<rect x="16" y="{y}" width="{width}" height="17" rx="3" fill="{color}" opacity="{"1" if lv == tier else "0.35"}"/>'
            f'<text x="23" y="{y + 12}" fill="#FFFFFF" font-size="9.5" font-weight="700">{_esc(txt)}</text>'
        )
        if lv == tier:
            bars.append(
                f'<polygon points="214,{y + 8.5} 226,{y + 1} 320,{y + 1} 320,{y + 16} 226,{y + 16}" fill="{fg}"/>'
                f'<text x="274" y="{y + 12}" fill="{bg}" font-size="10" font-weight="800" text-anchor="middle">{ptr_text.format(lv=lv)}</text>'
            )
    return "".join(bars)


def _card_footer_text(result: dict[str, Any], use_lang: str) -> str:
    if result.get("mode") == "coauth":
        hp = int(result["human_sovereign_pct"])
        lev = result.get("sovereign_leverage_ratio", "1:1")
        if use_lang == "en":
            return f"Origin {hp}% · AI {100 - hp}% (Amp {lev})"
        return f"本源 {hp}% · AI {100 - hp}% (倍增 {lev})"
    return _trunc(result["summary_cn" if use_lang == "zh" else "summary_en"], 32)


def render_appliance_svg(result: dict[str, Any], lang: str | None = None, theme: str = "light") -> str:
    """Style `card`: Refined 336x198 Swiss grid 5-tier energy plate (half the size of legacy poster)."""
    explicit_bi = str(lang or "").strip().lower() == "bi"
    use_lang = resolve_render_lang(result, lang)
    bar_lang = "bi" if explicit_bi else use_lang
    tier = int(result["tier"])
    bg, fg, muted, border = _theme_tokens(theme)
    hdr_bg = "#161B22" if theme == "dark" else "#0F172A"
    bars_svg = _render_card_bars(tier, bar_lang, fg, bg)
    foot_l = _card_footer_text(result, use_lang)
    title = _trunc(str(result.get("title", "Deliverable")), 24)
    receipt = _esc(str(result.get("receipt", "")))
    hdr_txt = "绿轴 · 人机共创本源能效标" if use_lang == "zh" else "GREENAXIS · HUMAN-AI ENERGY LABEL"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="336" height="198" viewBox="0 0 336 198" role="img" aria-label="GreenAxis Energy Label Tier {tier}">
  <rect x="0.75" y="0.75" width="334.5" height="196.5" rx="10" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <path d="M1.5 10C1.5 5.3 5.3 1.5 10 1.5H326C330.7 1.5 334.5 5.3 334.5 10V32H1.5V10Z" fill="{hdr_bg}"/>
  <text x="16" y="20.5" fill="#F8FAFC" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC',sans-serif" font-size="11" font-weight="800">{_esc(hdr_txt)}</text>
  <text x="320" y="20.5" fill="#94A3B8" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="9.5" text-anchor="end">{_esc(title)}</text>
  <g font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC',sans-serif">
    {bars_svg}
    <line x1="16" y1="160" x2="320" y2="160" stroke="{border}" stroke-width="1"/>
    <text x="16" y="175" fill="{fg}" font-size="10.5" font-weight="700">{_esc(foot_l)}</text>
    <text x="16" y="189" fill="{muted}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="8.5">{receipt}</text>
  </g>
</svg>
"""


def render_badge(
    result: dict[str, Any],
    style: str = "dot",
    theme: str = "dark",
    lang: str = "auto",
) -> str:
    """Unified dispatcher across 4 visual sizes: `dot` (default), `micro`, `stamp`, `card`."""
    if style in ("micro", "inline", "pill"):
        return render_inline_badge_svg(result, lang=lang, theme=theme)
    if style == "stamp":
        return render_stamp_svg(result, lang=lang, theme=theme)
    if style == "card":
        return render_appliance_svg(result, lang=lang, theme=theme)
    return render_dot_hud_svg(result, theme=theme, lang=lang)
