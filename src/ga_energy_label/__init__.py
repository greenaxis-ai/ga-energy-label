"""GreenAxis Human-AI Co-Authorship & Content Purity 5-Tier Energy Label.

Copyright (c) 2026 Green Axis (Wuxi) Technology Co., Ltd.
Licensed under the Apache License, Version 2.0.
"""

from __future__ import annotations

__version__ = "0.3.3"
__all__ = [
    "__version__",
    "detect_text_lang",
    "extract_text",
    "grade_artifact",
    "grade_coauthorship",
    "render_appliance_svg",
    "render_badge",
    "render_dot_hud_svg",
    "render_inline_badge_svg",
    "render_stamp_svg",
    "render_terminal_hud",
    "stamp_markdown_file",
    "verify_receipt",
]

from .badge_svg import render_appliance_svg, render_badge, render_inline_badge_svg, render_stamp_svg
from .dot_matrix import render_dot_hud_svg, render_terminal_hud
from .extractor import extract_text
from .scorer import detect_text_lang, grade_artifact, grade_coauthorship, verify_receipt
from .stamper import stamp_markdown_file
