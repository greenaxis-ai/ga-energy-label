"""Core non-wordcount scoring and tamper-evident receipt engine for ga-energy-label."""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from datetime import datetime, timezone
from typing import Any

from .lexicon import (
    AI_CLICHE_TERMS,
    BOUNDARY_MARKERS,
    COURSE_CORRECTION_MARKERS,
    DECISION_MARKERS,
    STD_OR_CODE_RE,
    STOP_CONCEPTS,
    TIER_META,
    TOKEN_EXTRACT_RE,
    UNIT_ANCHOR_RE,
)
from .stamp_block import body_for_verify

RECEIPT_SALT = "greenaxis-ai:energy-label:v1"
AI_CONTRAST_RE = re.compile(
    r"(?:不是[^，。；\n]{1,20}而是|不仅[^，。；\n]{1,24}而且|not\s+(?:just|only)\b[^.!?\n]{1,40}\bbut\b|it'?s\s+not\s+about\b)",
    re.IGNORECASE,
)
BOLD_COLON_RE = re.compile(r"^\s*[-*•]?\s*\*\*[^*\n]{2,24}\*\*\s*[:：]", re.MULTILINE)
SPECIFIC_CODE_RE = re.compile(r"(?:`[^`\n]{2,40}`|\b[a-zA-Z0-9_]+/[a-zA-Z0-9_./-]+\b|\b\d{2,}\b)")
HTML_BLOCK_RE = re.compile(r"<(?:style|script)[^>]*>.*?</(?:style|script)>|<!--.*?-->|```.*?```", flags=re.DOTALL | re.IGNORECASE)
HTML_TAG_OR_URL_RE = re.compile(r"<[^>]+>|https?://\S+")
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
LATIN_CHAR_RE = re.compile(r"[A-Za-z]")


def detect_text_lang(text: str) -> str:
    """Detect deliverable natural language ('zh' or 'en') after stripping HTML/CSS/code and NFKC normalization."""
    stripped = HTML_BLOCK_RE.sub(" ", text)
    stripped = HTML_TAG_OR_URL_RE.sub(" ", stripped)
    sample = unicodedata.normalize("NFKC", stripped)[:6000]
    cjk_cnt = len(CJK_CHAR_RE.findall(sample))
    latin_cnt = len(LATIN_CHAR_RE.findall(sample))
    if cjk_cnt >= 6 and (cjk_cnt / max(1, cjk_cnt + latin_cnt)) >= 0.12:
        return "zh"
    return "en"


def resolve_lang(lang: str | None, text: str = "", fallback: str = "en") -> str:
    """Resolve explicit language flag ('zh'/'en'/'bi') or auto-detect from text."""
    clean = str(lang or "").strip().lower()
    if clean in ("zh", "en", "bi"):
        return clean
    return detect_text_lang(text) if text.strip() else fallback


def _norm_len(text: str) -> int:
    return max(1, len("".join(text.split())))


def _count_hits(text_lower: str, phrases: tuple[str, ...]) -> int:
    return sum(text_lower.count(p) for p in phrases)


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, val))


def _structural_slop_hits(text: str) -> float:
    contrasts = len(AI_CONTRAST_RE.findall(text))
    bold_walls = max(0, len(BOLD_COLON_RE.findall(text)) - 3)
    em_dashes = max(0, text.count("——") + text.count(" — ") - 2)
    return contrasts * 1.2 + bold_walls * 0.6 + em_dashes * 0.5


def _is_keyword_stuffed(text: str, lower: str, boundary_hits: int, decision_hits: int) -> bool:
    """Detect bare keyword stuffing without real prose/reasoning context."""
    if boundary_hits + decision_hits < 5:
        return False
    non_ws = _norm_len(text)
    marker_chars = sum(len(p) * lower.count(p) for p in BOUNDARY_MARKERS + DECISION_MARKERS)
    anchor_chars = sum(len(m.group(0)) for m in UNIT_ANCHOR_RE.finditer(text)) + sum(
        len(m.group(0)) for m in STD_OR_CODE_RE.finditer(text)
    )
    return (marker_chars / non_ws >= 0.32) or ((marker_chars + anchor_chars) / non_ws >= 0.55)


def scan_slop_lines(text: str, max_items: int = 3) -> list[dict[str, Any]]:
    """Pinpoint exact line numbers containing AI stock clichés or formulaic contrast crutches."""
    findings: list[dict[str, Any]] = []
    for idx, raw_ln in enumerate(text.splitlines(), start=1):
        ln = raw_ln.strip()
        if not ln:
            continue
        low = ln.lower()
        hit_terms = [t for t in AI_CLICHE_TERMS if t in low]
        if hit_terms:
            findings.append({"line": idx, "reason": f"AI cliché ({', '.join(hit_terms[:2])})", "snippet": ln[:68]})
        elif AI_CONTRAST_RE.search(ln):
            findings.append({"line": idx, "reason": "Formulaic not-X-but-Y contrast", "snippet": ln[:68]})
        if len(findings) >= max_items:
            break
    return findings


def _compute_purity_signals(text: str) -> dict[str, float]:
    lower = text.lower()
    non_ws = _norm_len(text)
    scale = max(0.18, non_ws / 500.0)
    cliche_rate = (_count_hits(lower, AI_CLICHE_TERMS) + _structural_slop_hits(text)) / scale
    b_hits = _count_hits(lower, BOUNDARY_MARKERS)
    d_hits = _count_hits(lower, DECISION_MARKERS)
    spec_hits = len(UNIT_ANCHOR_RE.findall(text)) + len(STD_OR_CODE_RE.findall(text)) + 0.5 * len(SPECIFIC_CODE_RE.findall(text))

    purity = _clamp(100.0 - cliche_rate * 15.0)
    boundary = _clamp((b_hits / scale) * 18.0)
    anchoring = _clamp((spec_hits / scale) * 14.0)
    decisiveness = _clamp((d_hits / scale) * 15.0)
    composite = 0.36 * purity + 0.24 * boundary + 0.24 * anchoring + 0.16 * decisiveness
    if non_ws < 16 and b_hits == 0 and spec_hits == 0:
        composite = min(composite, 38.0)
    stuffed = _is_keyword_stuffed(text, lower, b_hits, d_hits)
    if stuffed:
        composite = min(composite, 30.0)
    return {
        "purity": purity,
        "boundary": boundary,
        "anchoring": anchoring,
        "decisiveness": decisiveness,
        "cliche_rate": cliche_rate,
        "stuffed": 1.0 if stuffed else 0.0,
        "composite": _clamp(composite),
    }


def _score_to_tier(composite: float, cliche_rate: float) -> int:
    if cliche_rate >= 4.2 and composite < 48.0:
        return 5
    if composite >= 76.0 and cliche_rate <= 1.2:
        return 1
    if composite >= 58.0:
        return 2
    if composite >= 40.0:
        return 3
    if composite >= 24.0:
        return 4
    return 5


def _build_receipt(tier: int, payload_hash: str, mode: str, human_pct: int | None) -> str:
    h_tag = f"H{human_pct:02d}" if human_pct is not None else "ART"
    raw = f"{RECEIPT_SALT}|{mode}|L{tier}|{h_tag}|{payload_hash}"
    sig = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12].upper()
    return f"GA-EL-L{tier}-{h_tag}-{payload_hash[:8].upper()}-{sig}"


def _match_content(content: str, receipt: str, prefix: str, tier: int, mode: str, human_pct: int | None) -> tuple[str, str]:
    """先按全文核对，不符再按去掉文末标记块后的正文核对。"""
    digest = expected = ""
    for body in (content.strip(), body_for_verify(content, receipt)):
        digest = hashlib.sha256((prefix + body).encode("utf-8")).hexdigest()
        expected = _build_receipt(tier, digest, mode, human_pct)
        if expected == receipt.strip():
            break
    return digest, expected


def verify_receipt(content: str, receipt: str, human_seed: str = "") -> dict[str, Any]:
    """Verify whether content (and optional human_seed) matches a GA-EL tamper-evident receipt."""
    parts = receipt.strip().split("-")
    if len(parts) != 6 or parts[0] != "GA" or parts[1] != "EL" or not parts[2].startswith("L"):
        return {"valid": False, "reason": "malformed_receipt_format"}
    try:
        tier = int(parts[2][1:])
    except ValueError:
        return {"valid": False, "reason": "invalid_tier_token"}
    h_tag = parts[3]
    mode = "coauth" if h_tag.startswith("H") else "artifact"
    human_pct = int(h_tag[1:]) if h_tag.startswith("H") and h_tag[1:].isdigit() else None
    prefix = f"{human_seed.strip()}\n<<<GA_SPLIT>>>\n" if mode == "coauth" else ""
    digest, expected = _match_content(content, receipt, prefix, tier, mode, human_pct)
    return {
        "valid": expected == receipt.strip(),
        "tier": tier,
        "mode": mode,
        "content_sha256_prefix": digest[:8].upper(),
        "expected_receipt_prefix": expected[:22],
    }


def _diagnostic_notes(sig: dict[str, float], lang: str) -> list[str]:
    notes_cn: list[str] = []
    notes_en: list[str] = []
    if sig.get("stuffed", 0.0) >= 1.0:
        notes_cn.append("疑似关键词堆砌：规则词占比过高且缺少正常句法上下文")
        notes_en.append("Keyword-stuffing pattern detected: bare marker tokens without prose context")
    if sig["purity"] >= 82 and sig.get("stuffed", 0.0) < 1.0:
        notes_cn.append("脱水留存高：几乎无大模型套话与排比空话")
        notes_en.append("High dehydration purity: minimal LLM stock clichés")
    elif sig["cliche_rate"] >= 2.5:
        notes_cn.append("套话偏密：检测到较多高频空泛修饰词，建议脱水")
        notes_en.append("Elevated filler density: strip stock AI buzzwords")
    if sig["boundary"] >= 55:
        notes_cn.append("边界清晰：具备明确的『不做清单 / 红线 / 止损条件』")
        notes_en.append("Sharp boundaries: explicit non-goals, redlines, or tripwires")
    else:
        notes_cn.append("边界偏软：建议补充明确的不做边界、反例或失败跳闸条件")
        notes_en.append("Soft boundaries: add explicit exclusions or failure conditions")
    if sig["anchoring"] >= 50:
        notes_cn.append("锚点扎实：含可核验物理/商业量纲、日期窗口或责任归属")
        notes_en.append("Strong reality anchors: concrete units, timelines, or owners")
    else:
        notes_cn.append("锚点待补：建议增加可核对的量纲数字、时限与具体归责人")
        notes_en.append("Sparse anchors: add measurable units, dates, and accountable owners")
    return notes_cn if lang == "zh" else notes_en


def grade_artifact(text: str, title: str = "Untitled Artifact", lang: str = "auto") -> dict[str, Any]:
    """Grade a single document/artifact into Tier 1-5 energy efficiency."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Cannot grade empty content.")
    resolved_lang = resolve_lang(lang, cleaned)
    sig = _compute_purity_signals(cleaned)
    tier = _score_to_tier(sig["composite"], sig["cliche_rate"])
    digest = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
    receipt = _build_receipt(tier, digest, "artifact", None)
    meta = TIER_META[tier]
    return {
        "schema": "greenaxis.energy-label.v1",
        "mode": "artifact",
        "title": title,
        "tier": tier,
        "color": meta["color"],
        "label_cn": meta["cn_name"],
        "label_en": meta["en_name"],
        "summary_cn": meta["cn_tag"],
        "summary_en": meta["en_tag"],
        "highlights_cn": _diagnostic_notes(sig, "zh"),
        "highlights_en": _diagnostic_notes(sig, "en"),
        "slop_lines": scan_slop_lines(cleaned),
        "purity_score": round(sig["composite"]),
        "char_count": _norm_len(cleaned),
        "content_sha256": digest,
        "receipt": receipt,
        "graded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lang": resolved_lang,
    }


def _extract_concepts(text: str) -> set[str]:
    lower = text.lower()
    concepts: set[str] = set()
    for word in TOKEN_EXTRACT_RE.findall(lower):
        if word.isascii():
            if word not in STOP_CONCEPTS and len(word) >= 3:
                concepts.add(word)
        else:
            for n in (2, 3):
                for idx in range(len(word) - n + 1):
                    gram = word[idx : idx + n]
                    if gram not in STOP_CONCEPTS:
                        concepts.add(gram)
    return concepts


def _coauth_human_share(human_seed: str, final_text: str, art_sig: dict[str, float]) -> tuple[int, float]:
    seed_concepts = _extract_concepts(human_seed)
    out_concepts = _extract_concepts(final_text)
    overlap = len(seed_concepts & out_concepts)
    coverage = overlap / max(1.0, min(len(seed_concepts), 80))
    seed_anchor = _clamp(overlap * 2.2 + coverage * 45.0, 8.0, 96.0)
    pivots = _count_hits(human_seed.lower(), COURSE_CORRECTION_MARKERS)
    redlines = _count_hits(human_seed.lower(), BOUNDARY_MARKERS)
    pivot_score = _clamp(pivots * 15.0 + redlines * 9.0 + 18.0 if (pivots + redlines) > 0 else 10.0)
    leverage = round(_norm_len(final_text) / max(1, _norm_len(human_seed)), 1)
    leverage_bonus = _clamp(math.log2(max(1.2, leverage)) * 14.0, 8.0, 48.0)

    raw_human = (
        0.36 * seed_anchor
        + 0.28 * pivot_score
        + 0.20 * art_sig["boundary"]
        + 0.16 * leverage_bonus
    )
    if _norm_len(human_seed) < 18 and pivots == 0:
        raw_human = min(raw_human, 22.0)
    # Quantize to 5% bands (10%..90%) to prevent black-box gradient probing of weights
    quantized = 5 * round(_clamp(raw_human, 10.0, 90.0) / 5.0)
    return int(quantized), leverage


def grade_coauthorship(
    human_seed: str,
    final_output: str,
    title: str = "Human-AI Co-Authored Deliverable",
    lang: str = "auto",
) -> dict[str, Any]:
    """Grade non-wordcount Human Sovereign % vs AI Amplification % into Tier 1-5."""
    h_clean = human_seed.strip()
    o_clean = final_output.strip()
    if not h_clean or not o_clean:
        raise ValueError("Both human_seed and final_output must be non-empty.")
    resolved_lang = resolve_lang(lang, o_clean)
    art_sig = _compute_purity_signals(o_clean)
    human_pct, leverage = _coauth_human_share(h_clean, o_clean, art_sig)
    ai_pct = 100 - human_pct

    blended = 0.55 * art_sig["composite"] + 0.45 * human_pct
    tier = _score_to_tier(blended, art_sig["cliche_rate"])
    if human_pct < 25 and tier < 4:
        tier = 4
    combined = f"{h_clean}\n<<<GA_SPLIT>>>\n{o_clean}"
    digest = hashlib.sha256(combined.encode("utf-8")).hexdigest()
    receipt = _build_receipt(tier, digest, "coauth", human_pct)
    meta = TIER_META[tier]
    return {
        "schema": "greenaxis.energy-label.v1",
        "mode": "coauth",
        "title": title,
        "tier": tier,
        "color": meta["color"],
        "label_cn": meta["cn_name"],
        "label_en": meta["en_name"],
        "summary_cn": meta["cn_tag"],
        "summary_en": meta["en_tag"],
        "human_sovereign_pct": human_pct,
        "ai_amplification_pct": ai_pct,
        "sovereign_leverage_ratio": f"1:{leverage}",
        "scoring_basis_cn": "非字数权重（按原创概念锚、纠偏急刹车、负向边界与放大倍增综合评定）",
        "scoring_basis_en": "Non-wordcount rubric (concept origination, course-corrections, redlines & leverage)",
        "highlights_cn": _diagnostic_notes(art_sig, "zh"),
        "highlights_en": _diagnostic_notes(art_sig, "en"),
        "slop_lines": scan_slop_lines(o_clean),
        "content_sha256": digest,
        "receipt": receipt,
        "graded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lang": resolved_lang,
    }
