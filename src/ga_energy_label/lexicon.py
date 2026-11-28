"""Bilingual lexical & structural signal dictionaries for Human-AI Energy Grading."""

from __future__ import annotations

import re

AI_CLICHE_TERMS: tuple[str, ...] = (
    # Chinese stock filler & inflated buzzwords
    "赋能", "抓手", "闭环生态", "底层逻辑", "顶层设计", "组合拳", "护城河构建",
    "总而言之", "综上所述", "不难看出", "显而易见", "值得注意的是", "需要指出的是",
    "在当今数字化", "随着人工智能的飞速发展", "日新月异", "全方位多维度", "深度融合",
    "协同共振", "生态矩阵", "价值跃迁", "新质动能", "颠覆性重塑", "全链路打通",
    # English AI tells
    "delve into", "delves into", "it is important to note", "it's worth noting",
    "in today's fast-paced", "in the ever-evolving", "testament to", "rich tapestry",
    "game-changer", "paradigm shift", "seamlessly integrate", "unlock the full potential",
    "holistic approach", "synergistic", "cutting-edge", "foster innovation",
    "in conclusion", "moreover,", "furthermore,", "leveraging the power of",
)

BOUNDARY_MARKERS: tuple[str, ...] = (
    "不做", "严禁", "禁止", "不得", "不适用", "边界", "红线", "反例", "否决", "熔断",
    "跳闸", "止损", "上限", "下限", "超限", "拦截", "排除", "豁免", "代价", "风险",
    "must not", "do not", "non-goal", "out of scope", "redline", "counterexample",
    "veto", "tripwire", "circuit breaker", "hard limit", "fallback", "trade-off",
    "tradeoff", "constraint", "forbidden", "fail-closed", "reject if",
)

DECISION_MARKERS: tuple[str, ...] = (
    "推荐", "备选", "拍板", "定稿", "结论", "验收", "责任人", "归责", "签字", "确认",
    "切入", "取舍", "砍掉", "优先", "第1步", "第一步", "核验", "实测",
    "recommended", "alternative", "decision", "owner", "accountable", "acceptance",
    "sign-off", "verified", "priority", "prune", "drop", "milestone",
)

COURSE_CORRECTION_MARKERS: tuple[str, ...] = (
    "不对", "不是", "别顺着", "不要", "重来", "改一下", "砍掉", "算了", "停", "只要",
    "先放一放", "胡扯", "太虚", "说白话", "往前半步", "反过来", "漏了",
    "no,", "not that", "instead", "don't", "stop", "drop", "skip", "wrong",
    "push back", "too vague", "simplify", "wait", "actually",
)

UNIT_ANCHOR_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:%|ms|s|秒|分钟|小时|天|周|月|年|元|万元|亿|USD|EUR|RMB|"
    r"mm|cm|m|km|kg|t|Bar|kW|MW|GB|MB|KB|fps|Hz|条|台|件|席|档|级|行)\b",
    re.IGNORECASE,
)

STD_OR_CODE_RE = re.compile(
    r"(?:ISO|IEC|IEEE|GB/T|EN|ASTM|Regulation|SHA-256|Apache-2\.0|v\d+\.\d+|"
    r"\b202\d-\d{2}(?:-\d{2})?\b)",
    re.IGNORECASE,
)

TOKEN_EXTRACT_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]{2,}|[\u4e00-\u9fff]{2,}")

STOP_CONCEPTS = {
    "我们", "你们", "他们", "这个", "那个", "一个", "可以", "需要", "进行", "通过",
    "以及", "或者", "因为", "所以", "如果", "但是", "已经", "就是", "没有", "什么",
    "怎么", "这样", "那样", "觉得", "可能", "应该", "还是", "时候", "问题", "方面",
    "the", "and", "for", "that", "this", "with", "from", "have", "will", "your",
    "what", "when", "where", "which", "into", "about", "there", "their", "would",
}

TIER_META: dict[int, dict[str, str]] = {
    1: {
        "color": "#00875A",
        "cn_name": "一级能效 · 统帅领航级",
        "en_name": "Tier 1 · Sovereign Lead",
        "cn_tag": "高纯度人类主权决断 · 负向边界锋利 · 零注水",
        "en_tag": "High human decision sovereignty, sharp boundaries, minimal AI filler",
    },
    2: {
        "color": "#36B37E",
        "cn_name": "二级能效 · 精炼共创级",
        "en_name": "Tier 2 · Co-Pilot Crafted",
        "cn_tag": "人类定锚清晰 · AI 结构化放大得当",
        "en_tag": "Clear human framing with disciplined AI structural amplification",
    },
    3: {
        "color": "#FFAB00",
        "cn_name": "三级能效 · 人机均衡级",
        "en_name": "Tier 3 · Balanced Assist",
        "cn_tag": "常规人机协作产出 · 建议补强负向红线与实证锚点",
        "en_tag": "Standard human-AI output; add sharper redlines and concrete anchors",
    },
    4: {
        "color": "#FF7452",
        "cn_name": "四级能效 · 算力注水级",
        "en_name": "Tier 4 · Diluted Boilerplate",
        "cn_tag": "模板套话偏多 · 缺少取舍边界与可核验指标",
        "en_tag": "Heavy AI boilerplate; weak boundaries and few verifiable metrics",
    },
    5: {
        "color": "#DE350B",
        "cn_name": "五级能效 · 纯电空转级",
        "en_name": "Tier 5 · Hollow AI Slop",
        "cn_tag": "高密度空话套话堆砌 · 未见人类真实决断与约束",
        "en_tag": "Unfiltered AI filler with negligible human constraints or grounding",
    },
}
