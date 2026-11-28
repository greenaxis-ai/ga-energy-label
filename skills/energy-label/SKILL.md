---
name: energy-label
description: Stamp a Claude-HUD dot-matrix energy label (`dot` / `micro` / `stamp` / `card`) and non-wordcount Human % vs AI % split onto any Markdown, PPTX, or DOCX deliverable.
---

# `/energy-label` — Stamp Human-AI 5-Tier Energy Label

When invoked on a file or conversation deliverable:

1. Run `ga-energy-label` (or `python3 -m ga_energy_label.cli` from this plugin's `src/` directory):
   ```bash
   # Stamp dot-matrix SVG + terminal HUD block directly at bottom of a Markdown doc:
   ga-energy-label <target.md> --style dot --theme dark --stamp

   # Or grade Human prompts/notes + Final Deliverable (.md/.pptx/.docx):
   ga-energy-label coauth --human-file <notes.md> --output-file <final.md> --style dot --svg ./energy-label.svg
   ```
2. Display the 2-line `[PoHA L1] ████████████░░░░` terminal dot-matrix bar directly in your reply and report the `.svg` sticker path (`micro` for README top line, `dot` for doc footers, `stamp` for PPT slide corners, `card` for standalone showcase).
