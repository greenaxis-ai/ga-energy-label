"""盖章后的 Markdown 必须能用自己的回执核验，同时标记块不能用来藏内容。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ga_energy_label import grade_artifact, verify_receipt
from ga_energy_label.cli import main as cli_main
from ga_energy_label.mcp_server import TOOL_HANDLERS

DOC_ZH = "# 限流规格\n- 决策：令牌桶限流，上限 10 ms。\n- 不做：严禁改账务表。\n- 验收：值班架构师签字确认。\n"
DOC_EN = "# Spec\n- Decision: Fail-closed <= 10 ms; do not alter ledger schema; Owner sign-off.\n"
# 套话多的文档会在标记块里多出 ⚠ 提示行
DOC_SLOP = "# 方案\n赋能全链路生态闭环，打造一站式抓手。\n不是工具而是生态，不仅提效而且赋能。\n"
END = "<!-- ga-energy-label:end -->"
# 正文自己提到起止标记：不能被误删，也不能打乱标记块边界
DOC_TAGS = "# 使用说明\n`<!-- ga-energy-label:start -->` 是起始标签。\n赋能示例：`<!-- ga-energy-label:end -->`\n下一节是配置说明。\n"


def test_long_svg_path_still_verifies(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "spec.md"
    path.write_text(DOC_ZH, encoding="utf-8")
    svg = tmp_path / ("a" * 150) / ("b" * 150) / "x.svg"
    receipt = _stamp(path, capsys, "--svg", str(svg))
    assert verify_receipt(path.read_text(encoding="utf-8"), receipt)["valid"] is True


def _stamp(path: Path, capsys: pytest.CaptureFixture[str], *extra: str) -> str:
    assert cli_main([*extra, str(path), "--stamp", "--json"]) == 0
    return json.loads(capsys.readouterr().out)["receipt"]


@pytest.mark.parametrize("doc", [DOC_ZH, DOC_EN, DOC_SLOP, DOC_TAGS], ids=["中文", "英文", "套话", "正文含标记"])
def test_stamped_file_verifies_and_restamp_keeps_receipt(doc: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "规格 (终稿).md"
    path.write_text(doc, encoding="utf-8")
    first = _stamp(path, capsys)
    assert first == grade_artifact(doc)["receipt"]
    assert verify_receipt(path.read_text(encoding="utf-8"), first)["valid"] is True
    once = path.read_text(encoding="utf-8")
    assert once.startswith(doc.rstrip())
    assert _stamp(path, capsys) == first
    assert path.read_text(encoding="utf-8") == once


def test_coauth_stamp_verifies(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "spec.md"
    path.write_text(DOC_ZH, encoding="utf-8")
    seed = "不要套话，上限 10 ms，严禁改账务表。"
    assert cli_main(["coauth", "--human-text", seed, "--output-file", str(path), "--stamp", "--json"]) == 0
    receipt = json.loads(capsys.readouterr().out)["receipt"]
    assert verify_receipt(path.read_text(encoding="utf-8"), receipt, seed)["valid"] is True


def test_tampering_around_or_inside_stamp_is_rejected(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "spec.md"
    path.write_text(DOC_ZH, encoding="utf-8")
    receipt = _stamp(path, capsys)
    good = path.read_text(encoding="utf-8")
    block = good[good.index("<!-- ga-energy-label:start -->") :]
    tampered = {
        "改正文": good.replace("10 ms", "99 ms"),
        "块后加字": good + "\n补充条款：以上作废。\n",
        "块内加行": good.replace(END, "补充条款：以上作废。\n" + END),
        "代码框内加行": good.replace("\n```\n" + END, "\n补充条款：以上作废。\n```\n" + END),
        "再塞一个块": good + "\n\n" + block,
        "换成别的回执": good.replace(receipt[-12:], "0" * 12),
    }
    for name, text in tampered.items():
        assert text != good, name
        assert verify_receipt(text, receipt)["valid"] is False, name


def test_text_added_after_stamp(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """盖章后又在文末补了内容：只打分时回执认全文；重新盖章时旧章移走、新内容保留。"""
    path = tmp_path / "spec.md"
    path.write_text(DOC_ZH, encoding="utf-8")
    old = _stamp(path, capsys)
    text = path.read_text(encoding="utf-8") + "\n- 补充：值班电话另发。\n"
    path.write_text(text, encoding="utf-8")
    assert verify_receipt(text, grade_artifact(text)["receipt"])["valid"] is True

    new = _stamp(path, capsys)
    final = path.read_text(encoding="utf-8")
    assert new != old and "值班电话另发" in final
    assert final.count("ga-energy-label:start") == 1
    assert verify_receipt(final, new)["valid"] is True


def test_full_stamp_shown_as_example_is_kept(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "spec.md"
    path.write_text(DOC_ZH, encoding="utf-8")
    _stamp(path, capsys)
    text = path.read_text(encoding="utf-8")
    example = "````markdown\n" + text[text.index("<!-- ga-energy-label:start -->") :] + "````"
    path.write_text(f"# 用法\n\n{example}\n\n- 上限 10 ms\n", encoding="utf-8")
    first = _stamp(path, capsys)
    assert _stamp(path, capsys) == first
    final = path.read_text(encoding="utf-8")
    assert example in final
    assert verify_receipt(final, first)["valid"] is True


def test_user_content_between_markers_is_never_deleted(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    mine = f"<!-- ga-energy-label:start -->\n---\n![架构图](a.svg)\n\n```text\n生产环境必须保留以下配置。\n```\n{END}\n"
    path = tmp_path / "spec.md"
    path.write_text(DOC_ZH + mine, encoding="utf-8")
    _stamp(path, capsys)
    receipt = _stamp(path, capsys)
    final = path.read_text(encoding="utf-8")
    assert mine.rstrip() in final
    assert verify_receipt(final, receipt)["valid"] is True


@pytest.mark.parametrize("seed", ["", "不要套话，上限 10 ms，严禁改账务表。"])
def test_mcp_stamp_verifies_and_is_stable(seed: str, tmp_path: Path) -> None:
    path = tmp_path / "spec.md"
    path.write_text(DOC_ZH, encoding="utf-8")
    tool, where = ("grade_coauthorship", "output_file") if seed else ("grade_artifact", "file_path")
    args = {"human_seed": seed, where: str(path), "stamp_markdown": True}
    first = TOOL_HANDLERS[tool](args, "auto")["receipt"]
    assert TOOL_HANDLERS[tool](args, "auto")["receipt"] == first
    assert verify_receipt(path.read_text(encoding="utf-8"), first, seed)["valid"] is True
