"""Unit, counterexample, 4-size SVG, Markdown stamper, and MCP tests for ga-energy-label v0.2."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest

from ga_energy_label import (
    extract_text,
    grade_artifact,
    grade_coauthorship,
    render_badge,
    render_terminal_hud,
    stamp_markdown_file,
    verify_receipt,
)
from ga_energy_label.cli import main as cli_main
from ga_energy_label.live_hud import format_live_ansi_line, parse_session_transcript
from ga_energy_label.mcp_server import _read_message, _write_message, handle_rpc_request

SOVEREIGN_DOC = """
# 核心网关限流与降级技术规格 v1.2（2026-11-28）
- 决策结论：推荐网关层令牌桶限流方案，备选连接池硬顶策略；严禁修改核心账务表结构。
- 排除边界（Non-Goals）：不做跨库分布式事务、不做全量历史日志同步迁移、严禁超 15 ms 阻塞主链路。
- 量化指标与归责人：P99 延迟 <= 15 ms，超时上限 200 ms，异常降级切换 <= 10 ms；上线验收责任人：值班架构师签字确认。
- 反例测试：下游断连 30 分钟本地降级返回兜底码不雪崩；配置为空立即拒绝启动而非静默放行（参照 RFC 6585）。
"""

HOLLOW_SLOP_DOC = """
在当今数字化与随着人工智能的飞速发展的日新月异时代背景下，我们需要通过顶层设计与底层逻辑的深度融合，
打造全方位多维度的闭环生态与生态矩阵！不仅能够赋能产业价值跃迁，而且以此为抓手打出组合拳，实现全链路打通与协同共振。
总而言之，综上所述，不难看出这一颠覆性重塑将释放新质动能。Furthermore, in today's fast-paced landscape, we delve into a
game-changer paradigm shift to seamlessly integrate holistic approach and unlock the full potential!
"""


def test_counterexample_empty_input_rejected() -> None:
    with pytest.raises(ValueError, match="empty"):
        grade_artifact("   \n\t  ")
    with pytest.raises(ValueError, match="non-empty"):
        grade_coauthorship("", SOVEREIGN_DOC)


def test_sovereign_vs_slop_tier_and_coauth() -> None:
    human_notes = "不对，别写套话！砍掉重型队列重构，只保留网关限流和降级开关；严禁改账务表结构，不做分布式事务，切换 <= 10 ms，架构师签字。"
    res = grade_coauthorship(human_notes, SOVEREIGN_DOC, title="Gateway Spec")
    bad = grade_artifact(HOLLOW_SLOP_DOC, title="AI Buzzword Deck")
    assert res["tier"] == 1
    assert res["human_sovereign_pct"] >= 65
    assert bad["tier"] == 5
    assert verify_receipt(SOVEREIGN_DOC, res["receipt"], human_notes)["valid"] is True
    assert verify_receipt(SOVEREIGN_DOC.replace("10 ms", "15 ms"), res["receipt"], human_notes)["valid"] is False


def test_four_badge_sizes_and_terminal_hud() -> None:
    res = grade_artifact(SOVEREIGN_DOC, title="Spec")
    for style in ("dot", "micro", "stamp", "card"):
        for theme in ("dark", "light"):
            svg = render_badge(res, style=style, theme=theme, lang="bi")
            assert svg.startswith("<svg") and "</svg>" in svg
    hud = render_terminal_hud(res)
    assert "[PoHA L" in hud and "Zero-Network" in hud


def test_shorthand_cli_and_markdown_stamper(tmp_path: Path) -> None:
    md_file = tmp_path / "proposal.md"
    md_file.write_text(SOVEREIGN_DOC, encoding="utf-8")

    # Shorthand positional CLI (`ga-energy-label proposal.md --stamp`) without `grade` subcommand
    rc = cli_main([str(md_file), "--style", "dot", "--theme", "dark", "--stamp"])
    assert rc == 0
    stamped_txt = md_file.read_text(encoding="utf-8")
    assert "<!-- ga-energy-label:start -->" in stamped_txt
    assert (tmp_path / "proposal.energy-label.svg").is_file()

    # Re-stamping must be idempotent (only 1 start tag)
    stamp_markdown_file(md_file, grade_artifact(SOVEREIGN_DOC), style="stamp", theme="light")
    assert md_file.read_text(encoding="utf-8").count("<!-- ga-energy-label:start -->") == 1


def test_pptx_docx_and_mcp_roundtrip(tmp_path: Path) -> None:
    pptx_file = tmp_path / "deck.pptx"
    with zipfile.ZipFile(pptx_file, "w") as zf:
        zf.writestr(
            "ppt/slides/slide1.xml",
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            "<a:t>严禁改源码 10 ms 跳闸</a:t></p:sld>",
        )
    assert "10 ms" in extract_text(pptx_file)

    call_resp = handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "grade_artifact", "arguments": {"text": SOVEREIGN_DOC, "style": "stamp"}},
        }
    )
    assert call_resp is not None
    parsed = json.loads(call_resp["result"]["content"][0]["text"])
    assert "[PoHA L" in parsed["terminal_hud"]

    buf = io.BytesIO()
    _write_message(buf, {"jsonrpc": "2.0", "id": 9, "method": "ping"}, "framed")
    buf.seek(0)
    msg, mode = _read_message(buf)
    assert mode == "framed" and msg is not None and msg["id"] == 9


def test_live_claude_statusline_parser_and_ansi_bar(tmp_path: Path) -> None:
    sess = tmp_path / "session.jsonl"
    rows = [
        {"type": "user", "message": {"role": "user", "content": "不对，砍掉空话，严禁改源码，上限 10 ms，车间主管签字确认！"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": SOVEREIGN_DOC}]}},
    ]
    sess.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    h_txt, a_txt, turns = parse_session_transcript(sess)
    assert turns == 1 and "10 ms" in h_txt and "RFC 6585" in a_txt
    ansi_bar = format_live_ansi_line(h_txt, a_txt, turns, lang="zh")
    assert "[PoHA L1]" in ansi_bar and "主权" in ansi_bar
