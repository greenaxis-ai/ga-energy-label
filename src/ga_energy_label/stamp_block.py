"""Markdown 能效标标记块的唯一格式定义，盖章和核验共用。"""

from __future__ import annotations

import re
from pathlib import Path

START_TAG = "<!-- ga-energy-label:start -->"
END_TAG = "<!-- ga-energy-label:end -->"
# 只认本工具生成的完整结构，逐行相符且长度有上限：
# 正文提到起止标记不会被误删，也不能借标记块夹带正文。
# 真章前面总有空行；代码框里展示的示例没有，靠这点区分
_BLOCK = (
    rf"(?<=\n\n){re.escape(START_TAG)}\n---\n"
    r"!\[(?:人机共创能效标|Human-AI Energy Label)\]\([^\n]{1,4096}\)\n\n"
    r"```text\n"
    r"\[PoHA L[1-5]\] [█░]{16} [^\n]{1,80}\n"
    r"✓ [^\n]{1,100} │ ✓ (?:本地零外网|Zero-Network) │ ✓ (?:回执|Receipt) #(?P<sig>[0-9A-F]{12})\n"
    r"(?:  ⚠ L\d+: [^\n]{1,200}\n){0,2}"
    rf"```\n{re.escape(END_TAG)}$"
)
_BLOCK_RE = re.compile(_BLOCK, flags=re.MULTILINE)
_TAIL_RE = re.compile(_BLOCK + r"\s*\Z", flags=re.MULTILINE)


def refuse_overwriting_input(out: str | Path | None, *inputs: str | Path | None) -> None:
    """贴纸输出位置若就是输入文件（含快捷方式、硬链接、大小写不同的同一文件），写之前直接报错。"""
    # resolve 先化简「不存在的目录/..」，否则建目录后会指回输入文件
    out_path = Path(str(out)).expanduser().resolve() if out else None
    if out_path is None or not out_path.exists():
        return
    for item in inputs:
        src = Path(str(item)).expanduser() if item else None
        if src and src.exists() and out_path.samefile(src):
            raise ValueError(f"Refusing to overwrite the input file with an SVG sticker: {out_path}")


def is_stampable(path: str | Path | None) -> bool:
    return bool(path) and Path(str(path)).suffix.lower() in {".md", ".markdown"}


def default_sticker_path(path: str | Path) -> Path:
    """盖章时没指定贴纸位置，就放在文档旁边。"""
    return Path(path).expanduser().resolve().with_suffix(".energy-label.svg")


def remove_blocks(text: str) -> str:
    """去掉全部标记块，其余内容原样保留。盖章前的打分和写回都用它，保证两边正文一致。"""
    return _BLOCK_RE.sub("", text)


def body_for_verify(text: str, receipt: str) -> str:
    """只去掉文末那块短回执与 receipt 一致的标记块；否则原样返回。"""
    match = _TAIL_RE.search(text)
    if match and receipt.strip().endswith(match["sig"]):
        return text[: match.start()].strip()
    return text.strip()
