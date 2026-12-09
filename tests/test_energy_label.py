"""Unit, counterexample, 4-size SVG, Markdown stamper, MCP, and release-gate tests for ga-energy-label."""

from __future__ import annotations

import io
import json
import re
import socket
import zipfile
from pathlib import Path

import pytest

from ga_energy_label import (
    __version__,
    extract_text,
    grade_artifact,
    grade_coauthorship,
    render_badge,
    render_terminal_hud,
    stamp_markdown_file,
    verify_receipt,
)
from ga_energy_label.cli import main as cli_main
from ga_energy_label.installer import run_all_in_one_setup
from ga_energy_label.live_hud import format_live_ansi_line, parse_session_transcript
from ga_energy_label.mcp_server import _read_message, _write_message, handle_rpc_request

REPO_ROOT = Path(__file__).resolve().parents[1]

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
    assert res["lang"] == "zh"
    for style in ("dot", "micro", "stamp", "card"):
        for theme in ("dark", "light"):
            svg = render_badge(res, style=style, theme=theme, lang="auto")
            assert svg.startswith("<svg") and "</svg>" in svg
    hud_zh = render_terminal_hud(res)
    assert "[PoHA L" in hud_zh and "本地零外网" in hud_zh
    hud_en = render_terminal_hud(res, lang="en")
    assert "[PoHA L" in hud_en and "Zero-Network" in hud_en


def test_shorthand_cli_and_markdown_stamper(tmp_path: Path) -> None:
    md_file = tmp_path / "proposal.md"
    md_file.write_text(SOVEREIGN_DOC, encoding="utf-8")

    rc = cli_main([str(md_file), "--style", "dot", "--theme", "dark", "--stamp"])
    assert rc == 0
    stamped_txt = md_file.read_text(encoding="utf-8")
    assert "<!-- ga-energy-label:start -->" in stamped_txt
    assert (tmp_path / "proposal.energy-label.svg").is_file()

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
    assert "[PoHA L1]" in ansi_bar and "本源" in ansi_bar


def test_english_svgs_and_demo_assets_have_zero_cjk() -> None:
    cjk_re = re.compile(r"[\u4e00-\u9fff]")
    co = grade_coauthorship("Drop queue; fail-closed 10 ms; owner sign-off.", SOVEREIGN_DOC, title="Gateway Spec", lang="en")
    art = grade_artifact(SOVEREIGN_DOC, title="Gateway Spec", lang="en")
    for payload in (co, art):
        for style in ("dot", "micro", "stamp", "card"):
            svg = render_badge(payload, style=style, theme="light", lang="en")
            assert not cjk_re.search(svg), f"Unexpected CJK in en/{style}: {svg}"
    for name in ("demo-card-en.svg", "demo-dot-dark.svg", "demo-dot-light.svg", "demo-micro.svg", "demo-stamp.svg", "demo-slop-dot.svg"):
        txt = (REPO_ROOT / "assets" / name).read_text(encoding="utf-8")
        assert not cjk_re.search(txt), f"Unexpected CJK in assets/{name}"


def test_dot_svg_shows_purity_pct_and_truncates_cjk_title() -> None:
    long_title = "绿轴商业模式、收费骨架与 FDE 四次移交方案完整交付版"
    art_zh = grade_artifact(SOVEREIGN_DOC, title=long_title, lang="zh")
    art_en = grade_artifact(SOVEREIGN_DOC, title="Gateway Rate-Limit Spec Long Name", lang="en")
    svg_zh = render_badge(art_zh, style="dot", theme="light", lang="zh")
    svg_en = render_badge(art_en, style="dot", theme="light", lang="en")
    assert "% 纯度" in svg_zh and "脱水自检" in svg_zh
    assert "…" in svg_zh and "四次移交" not in svg_zh
    assert "% Purity" in svg_en and svg_en.count("ORIGIN") == 1


def test_counterexample_keyword_stuffing_blocked_and_short_specs_preserved(tmp_path: Path) -> None:
    stuffed = "严禁 不做 禁止 红线 反例 熔断 跳闸 止损 推荐 拍板 验收 签字 10 ms 20 ms 30 ms ISO 2026-11-28"
    res_stuffed = grade_artifact(stuffed, title="Stuffed")
    assert res_stuffed["tier"] >= 4

    short_zh = "严禁改源码，采样<=2ms，跳闸<=10ms，架构师签字"
    short_en = "Drop Redis. Use SQLite WAL. Max latency 10 ms. Fail-closed on empty config. Owner: Alice."
    assert grade_artifact(short_zh)["tier"] == 1
    assert grade_artifact(short_en)["tier"] == 1

    bad_file = tmp_path / "stuffed.md"
    bad_file.write_text(stuffed, encoding="utf-8")
    rc = cli_main([str(bad_file), "--fail-on-tier", "4"])
    assert rc == 3


def test_zero_network_no_socket_guarantee(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def _blocked(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("Network access is forbidden in ga-energy-label")

    monkeypatch.setattr(socket, "create_connection", _blocked)
    monkeypatch.setattr(socket.socket, "connect", _blocked)

    md_file = tmp_path / "offline.md"
    md_file.write_text(SOVEREIGN_DOC, encoding="utf-8")
    assert cli_main([str(md_file), "--stamp", "--style", "dot"]) == 0
    res = grade_coauthorship("Drop queue; fail-closed 10 ms; architect sign-off", SOVEREIGN_DOC)
    assert verify_receipt(SOVEREIGN_DOC, res["receipt"], "Drop queue; fail-closed 10 ms; architect sign-off")["valid"]


def test_version_single_source_of_truth() -> None:
    pyproject_txt = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', pyproject_txt, flags=re.MULTILINE)
    assert m is not None
    pyproject_ver = m.group(1)
    server_json = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
    plugin_json = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market_json = json.loads((REPO_ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    root_skill = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
    pkg_skill = (REPO_ROOT / "src" / "ga_energy_label" / "data" / "SKILL.md").read_text(encoding="utf-8")

    assert pyproject_ver == __version__
    assert server_json["version"] == __version__
    assert server_json["packages"][0]["version"] == __version__
    assert plugin_json["version"] == __version__
    assert market_json["metadata"]["version"] == __version__
    assert f'version: "{__version__}"' in root_skill
    assert root_skill == pkg_skill


def test_no_internal_leaks_and_standard_apache_license() -> None:
    license_txt = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "9. Accepting Warranty or Additional Liability." in license_txt
    assert "APPENDIX: How to apply the Apache License to your work." in license_txt
    assert (REPO_ROOT / "NOTICE").is_file()

    forbidden = re.compile(r"绿马仕|一体设计师|/opt/team-skills|paperclip|jinxin|金鑫|罗兰|rolen|元引擎|轴芯|太湖链|spark-a")
    for rel in ("README.md", "README.zh-CN.md", "SKILL.md", "docs/index.html", "action.yml"):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert not forbidden.search(txt), f"Internal leak found in {rel}"


def test_installer_dry_run_and_packaged_skill(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake_home = tmp_path / "home"
    (fake_home / ".claude").mkdir(parents=True)
    (fake_home / ".claude" / "skills").mkdir(parents=True)
    (fake_home / ".claude" / "settings.json").write_text('{"statusLine": {"command": "claude-hud"}}', encoding="utf-8")
    monkeypatch.setenv("HOME", str(fake_home))

    dry_rep = run_all_in_one_setup(lang="en", dry_run=True)
    assert dry_rep["dry_run"] is True
    assert not (fake_home / ".claude.json").exists()
    assert not (fake_home / ".claude" / "skills" / "ga-energy-label" / "SKILL.md").exists()

    real_rep = run_all_in_one_setup(lang="en", dry_run=False)
    assert real_rep["warnings"] == []
    assert str(fake_home / ".claude.json") in real_rep["mcp_wired"]
    assert not (fake_home / ".claude" / ".claude.json").exists()
    assert (fake_home / ".claude" / "skills" / "ga-energy-label" / "SKILL.md").is_file()
    settings = json.loads((fake_home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert "--chain" in settings["statusLine"]["command"]
    assert "--lang en" in settings["statusLine"]["command"]


def _assert_clean_zh_badges(res_zh: dict) -> None:
    for style in ("dot", "micro", "stamp", "card"):
        svg = render_badge(res_zh, style=style, theme="light")
        for tok in ("Origin", "Amp ", "ORIGIN", "CRAFTED", "BALANCED", "POHA ENERGY STAMP", "LEVEL "):
            assert tok not in svg, f"Unexpected English {tok!r} in zh/{style}: {svg}"


def test_auto_lang_zh_separation(tmp_path: Path) -> None:
    res_zh = grade_coauthorship(
        "不要套话，限流 <= 15 ms，严禁改账务表，值班架构师签字。",
        SOVEREIGN_DOC,
        title="网关规格",
    )
    assert res_zh["lang"] == "zh"
    zh_hud = render_terminal_hud(res_zh)
    assert "本地零外网" in zh_hud
    assert "回执 #" in zh_hud
    assert "Zero-Network" not in zh_hud
    assert "Receipt #" not in zh_hud
    _assert_clean_zh_badges(res_zh)

    zh_md = tmp_path / "spec_zh.md"
    zh_md.write_text(SOVEREIGN_DOC, encoding="utf-8")
    assert cli_main([str(zh_md), "--stamp"]) == 0
    assert "本地零外网" in zh_md.read_text(encoding="utf-8")


def _assert_clean_en_badges(res_en: dict) -> None:
    cjk_re = re.compile(r"[\u4e00-\u9fff]")
    for style in ("dot", "micro", "stamp", "card"):
        assert not cjk_re.search(render_badge(res_en, style=style, theme="light"))


def test_auto_lang_en_separation(tmp_path: Path) -> None:
    cjk_re = re.compile(r"[\u4e00-\u9fff]")
    en_seed = "Drop heavy queue; keep token bucket <= 15 ms; fail-closed on empty config; owner sign-off."
    en_doc = (
        "# Gateway Circuit Breaker Specification v1.2 (2026-11-30)\n"
        "- Architecture: Use a lightweight token-bucket rate limiter inside the ingress proxy to protect upstream storage.\n"
        "- Decision: Recommended sliding token bucket limiter; forbidden to alter core accounting ledger schema.\n"
        "- Non-Goals: Do not run cross-database distributed transactions or background log shipping on the hot path.\n"
        "- Acceptance: Outage fallback latency <= 10 ms under 500 concurrent clients; signed off by On-call Architect (RFC 6585).\n"
    )
    res_en = grade_coauthorship(en_seed, en_doc, title="Gateway Spec")
    assert res_en["lang"] == "en"
    en_hud = render_terminal_hud(res_en)
    assert "Zero-Network" in en_hud
    assert "Receipt #" in en_hud
    assert not cjk_re.search(en_hud)
    _assert_clean_en_badges(res_en)

    en_md = tmp_path / "spec_en.md"
    en_md.write_text(en_doc, encoding="utf-8")
    assert cli_main([str(en_md), "--stamp"]) == 0
    en_stamped = en_md.read_text(encoding="utf-8")
    assert "Zero-Network" in en_stamped
    assert "Receipt #" in en_stamped
    assert not cjk_re.search(en_stamped)


def test_auto_lang_html_css_and_kangxi() -> None:
    css_heavy_html = f"<style>{'.card{margin:0;padding:8px;}' * 90}</style><body><h1>每⽇产业与经营观察：严禁虚报，上限 10 ms，负责人签字确认。</h1></body>"
    assert grade_artifact(css_heavy_html)["lang"] == "zh"
    en_doc = "# Circuit Breaker Spec\n- Decision: Fail-closed <= 10 ms; do not alter core ledger schema; Owner sign-off.\n"
    assert grade_artifact("标签：\n" + en_doc)["lang"] == "en"


def test_cursor_plugin_and_skill_mcp_sync() -> None:
    plugin_keys = {
        "name",
        "displayName",
        "description",
        "version",
        "minClientVersions",
        "author",
        "publisher",
        "homepage",
        "repository",
        "license",
        "logo",
        "keywords",
        "category",
        "tags",
        "commands",
        "agents",
        "skills",
        "rules",
        "hooks",
        "variables",
        "mcpServers",
    }
    market_keys = {"name", "owner", "metadata", "plugins"}
    plugin = json.loads((REPO_ROOT / ".cursor-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((REPO_ROOT / ".cursor-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    mcp_cfg = json.loads((REPO_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    assert set(plugin) <= plugin_keys and set(plugin["author"]) <= {"name", "email"}
    assert plugin["name"] == "ga-energy-label" and plugin["version"] == __version__
    assert plugin["skills"] == "./skills/" and plugin["mcpServers"] == "./.mcp.json"
    assert set(market) <= market_keys and set(market["owner"]) <= {"name", "email"}
    assert len(market["plugins"]) == 1
    entry = market["plugins"][0]
    assert set(entry) <= {"name", "source", "description"} and entry["source"] == "."
    assert "ga-energy-label" in mcp_cfg["mcpServers"]
    root_skill = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
    cursor_skill = (REPO_ROOT / "skills" / "ga-energy-label" / "SKILL.md").read_text(encoding="utf-8")
    assert root_skill == cursor_skill
