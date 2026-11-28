---
name: ga-energy-label
description: Human-AI 5-Tier Energy Label (`ga-energy-label`). Grade `.md`, `.pptx`, `.docx`, `.txt`, or `.pdf` deliverables on a 1–5 efficiency scale, compute non-wordcount Human Sovereign % vs AI Amplification % (`coauth`), pinpoint AI cliché lines, and generate 4 SVG sticker sizes (`dot`, `micro`, `stamp`, `card`) with a deterministic SHA-256 snapshot receipt.
metadata:
  version: "0.3.2"
---

# Human-AI 5-Tier Energy Label (`ga-energy-label` v0.3.2)

Grade deliverables offline on a **1–5 energy efficiency scale** (`L1 Sovereign` → `L5 Hollow`) with zero external dependencies and zero network calls.

## Sticker Sizes (`--style`)

- **`dot` (default · `392×56` Claude-HUD pixel dot-matrix strip)**: ideal for doc footers, GitHub PR summaries, and specs (`--theme dark|light`).
- **`micro` (`212×20` inline pill)**: ideal for GitHub `README` badge rows and tables.
- **`stamp` (`236×108` slide/PDF corner plate)**: compact Swiss plate for PowerPoint/Keynote corners and colophons.
- **`card` (`336×198` 5-tier Swiss plate)**: full 5-bar scale card for proposals and showcase pages.

## Usage (MCP First, CLI Fallback)

1. **MCP (`ga-energy-label`)**: call `grade_artifact` or `grade_coauthorship` (`style="dot"|"micro"|"stamp"|"card"`, `theme="dark"|"light"`, `stamp_markdown=True`).
2. **CLI**:
   ```bash
   # Auto-stamp a Markdown file footer (no subcommand needed):
   ga-energy-label ./spec.md --stamp

   # Export a light-mode corner plate for slides or Word:
   ga-energy-label ./deck.pptx --style stamp --theme light --svg ./corner-stamp.svg

   # Grade non-wordcount Human Sovereign % vs AI Amplification %:
   ga-energy-label coauth --human-file ./notes.md --output-file ./spec.md --style dot --svg ./hud.svg
   ```
3. **Zero-install run with `uvx`**:
   ```bash
   uvx ga-energy-label ./README.md --style dot
   ```

## Reply Format

Display the 2-line `[PoHA L1] ████████████░░░░` terminal dot-matrix bar in your reply and report the generated `.svg` sticker path.
