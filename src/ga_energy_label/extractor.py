"""Zero-dependency text extraction for .md, .txt, .json, .html, .docx, and .pptx."""

from __future__ import annotations

import html
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt", ".rst", ".csv", ".tsv", ".json", ".yaml", ".yml", ".py", ".ts", ".js"}


def _strip_xml_text(xml_bytes: bytes) -> str:
    root = ET.fromstring(xml_bytes)
    chunks = [elem.text.strip() for elem in root.iter() if elem.text and elem.text.strip()]
    return "\n".join(chunks)


def _extract_docx(path: Path) -> str:
    parts: list[str] = []
    with zipfile.ZipFile(path, "r") as zf:
        for name in sorted(zf.namelist()):
            if name.startswith("word/") and name.endswith(".xml") and ("document" in name or "header" in name):
                parts.append(_strip_xml_text(zf.read(name)))
    return "\n\n".join(p for p in parts if p)


def _slide_sort_key(name: str) -> int:
    match = re.search(r"slide(\d+)\.xml$", name)
    return int(match.group(1)) if match else 9999


def _extract_pptx(path: Path) -> str:
    slides: list[str] = []
    with zipfile.ZipFile(path, "r") as zf:
        slide_names = [n for n in zf.namelist() if re.match(r"^ppt/slides/slide\d+\.xml$", n)]
        for name in sorted(slide_names, key=_slide_sort_key):
            slides.append(_strip_xml_text(zf.read(name)))
    return "\n\n".join(s for s in slides if s)


def _extract_html(raw: str) -> str:
    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return html.unescape(re.sub(r"\s+", " ", cleaned)).strip()


def _extract_pdf_fallback(path: Path) -> str:
    try:
        proc = subprocess.run(
            ["pdftotext", "-q", str(path), "-"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except OSError:
        pass
    raise ValueError("PDF extraction requires `pdftotext` on PATH or pre-extracted .md/.txt input.")


def extract_text(source: str | Path) -> str:
    """Extract UTF-8 plain text from a file path (supports .md/.txt/.docx/.pptx/.html/.pdf)."""
    path = Path(source).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return _extract_docx(path)
    if suffix == ".pptx":
        return _extract_pptx(path)
    if suffix in {".html", ".htm"}:
        return _extract_html(path.read_text(encoding="utf-8", errors="replace"))
    if suffix == ".pdf":
        return _extract_pdf_fallback(path)
    return path.read_text(encoding="utf-8", errors="replace")
