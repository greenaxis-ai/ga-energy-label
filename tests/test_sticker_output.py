"""贴纸输出：0 分要如实显示；输出位置误填成输入文件时不能覆盖原文。"""

from __future__ import annotations

from pathlib import Path

import pytest

from ga_energy_label import grade_artifact, render_badge, stamp_markdown_file
from ga_energy_label.cli import main as cli_main
from ga_energy_label.mcp_server import TOOL_HANDLERS

DOC = "# Spec\n- Decision: Fail-closed <= 10 ms; do not alter ledger schema; Owner sign-off.\n"


@pytest.mark.parametrize("lang", ["zh", "en"])
def test_zero_purity_is_shown_as_zero_in_both_stickers(lang: str) -> None:
    res = {**grade_artifact(DOC, lang=lang), "tier": 5, "purity_score": 0}
    stamp, dot = (render_badge(res, style=style, lang=lang) for style in ("stamp", "dot"))
    assert ("纯度 0% ·" if lang == "zh" else ">0% PURITY") in stamp
    assert (">0% 纯度" if lang == "zh" else ">0% Purity") in dot


@pytest.mark.parametrize("flag", ["--svg", "--inline-svg"])
@pytest.mark.parametrize("extra", [[], ["--stamp"]])
@pytest.mark.parametrize("via_link", [False, True])
def test_cli_refuses_to_overwrite_input(flag: str, extra: list[str], via_link: bool, tmp_path: Path) -> None:
    src = tmp_path / "spec.md"
    src.write_text(DOC, encoding="utf-8")
    out = src
    if via_link:
        out = tmp_path / "link.svg"
        out.symlink_to(src)
    assert cli_main([str(src), flag, str(out), *extra]) == 1
    assert src.read_text(encoding="utf-8") == DOC


def test_coauth_refuses_to_overwrite_human_notes(tmp_path: Path) -> None:
    notes, final = tmp_path / "notes.md", tmp_path / "final.md"
    notes.write_text("Drop queue; 10 ms; owner sign-off.", encoding="utf-8")
    final.write_text(DOC, encoding="utf-8")
    assert cli_main(["coauth", "--human-file", str(notes), "--output-file", str(final), "--svg", str(notes)]) == 1
    assert notes.read_text(encoding="utf-8").startswith("Drop queue")


@pytest.mark.parametrize("hard", [False, True])
def test_default_sticker_path_linked_to_notes_is_refused(hard: bool, tmp_path: Path) -> None:
    notes, final = tmp_path / "notes.md", tmp_path / "final.md"
    notes.write_text("Drop queue; 10 ms; owner sign-off.", encoding="utf-8")
    final.write_text(DOC, encoding="utf-8")
    sticker = tmp_path / "final.energy-label.svg"
    if hard:
        sticker.hardlink_to(notes)
    else:
        sticker.symlink_to(notes)
    assert cli_main(["coauth", "--human-file", str(notes), "--output-file", str(final), "--stamp"]) == 1
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        TOOL_HANDLERS["grade_coauthorship"]({"human_file": str(notes), "output_file": str(final), "stamp_markdown": True}, "auto")
    assert notes.read_text(encoding="utf-8").startswith("Drop queue")
    assert final.read_text(encoding="utf-8") == DOC


def test_missing_dir_then_parent_is_refused(tmp_path: Path) -> None:
    src = tmp_path / "spec.md"
    src.write_text(DOC, encoding="utf-8")
    assert cli_main([str(src), "--svg", str(tmp_path / "nodir" / ".." / "spec.md")]) == 1
    assert src.read_text(encoding="utf-8") == DOC


def test_mcp_and_library_refuse_to_overwrite_input(tmp_path: Path) -> None:
    src = tmp_path / "spec.md"
    src.write_text(DOC, encoding="utf-8")
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        TOOL_HANDLERS["grade_artifact"]({"file_path": str(src), "svg_out": str(src)}, "auto")
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        stamp_markdown_file(src, grade_artifact(DOC), svg_path=src)
    assert src.read_text(encoding="utf-8") == DOC


def test_existing_sticker_can_still_be_updated(tmp_path: Path) -> None:
    src, svg = tmp_path / "spec.md", tmp_path / "s.svg"
    src.write_text(DOC, encoding="utf-8")
    assert cli_main([str(src), "--svg", str(svg)]) == 0
    assert cli_main([str(src), "--svg", str(svg), "--stamp"]) == 0
    assert svg.read_text(encoding="utf-8").startswith("<svg")
