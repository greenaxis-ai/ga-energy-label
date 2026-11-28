# `ga-energy-label` — Human-AI Co-Authorship 5-Tier Energy Label & Live HUD

**[English](./README.md) | [简体中文](./README.zh-CN.md)**

![PoHA L1 Micro Pill](./assets/demo-micro.svg) ![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20(Python%20stdlib)-brightgreen) ![License](https://img.shields.io/badge/license-Apache--2.0-blue) ![Live HUD + MCP](https://img.shields.io/badge/Claude%20Code-Live%20HUD%20%2B%20MCP-10b981)

> **Word count is dead in the LLM era.** A 250-word founder memo defining 4 hard non-goals, 3 course-corrections, and explicit human sign-off carries 100× more sovereignty than 15,000 words of AI expansion.
>
> `ga-energy-label` works in **two ways out of the box** — with **zero external dependencies and zero network calls**:
> 1. **Real-Time Live Status Bar (`Claude Code statusLine`)**: Updates live underneath your input box after every turn (`[PoHA L1] ██████████░░ 84% Human │ Lev 1:9.2 │ SOVEREIGN`), and chains cleanly below `claude-hud` if you already use it!
> 2. **On-Demand Deliverable Stamper (`MCP + Skill + CLI + Browser Studio`)**: Grades `.md`, `.pptx`, `.docx`, or `.txt` files into **4 sleek sticker sizes** (`dot` HUD strip, `20px` README pill, `stamp` PPT corner plate, `card` Swiss plate) with a tamper-evident SHA-256 receipt.

![Tier 1 Dot-Matrix HUD](./assets/demo-dot-dark.svg)

---

## 2-Line All-in-One Install (Mac / Linux / Windows)

```bash
pip install git+https://github.com/greenaxis-ai/ga-energy-label.git
ga-energy-label setup
```

`ga-energy-label setup` automatically detects your installed tools (**Claude Code, Cursor, Codex, Gemini CLI, Kimi Code**), backs up existing configs (`.bak`), registers the **MCP Server + Agent Skill**, and activates the **real-time Claude Code `statusLine` HUD** (preserving `claude-hud` if present! Run `ga-energy-label setup --remove-hud` anytime to undo).

Prefer installing directly inside **Claude Code Marketplace**?
```text
/plugin marketplace add greenaxis-ai/ga-energy-label
/plugin install ga-energy-label
```

---

## What You See Live & On Deliverables

### A. Real-Time Status Bar Inside Claude Code (Updates Every Message)
Right underneath your Claude Code input box, live session telemetry updates automatically:
```text
[Opus] │ my-project git:(main)                                      ← existing claude-hud (preserved!)
[PoHA L1] ██████████░░ 84% Human │ Lev 1:8.6 │ SOVEREIGN (6t)       ← live Human-AI Energy HUD
```

### B. 4 Built-In Sticker Sizes for Docs, Slides & Repos

| Scene | Flag | 1:1 Live Rendered Sticker |
| :--- | :--- | :--- |
| **1. Doc Footer / PR Comment (`392×56`)** *(Default)* | `--style dot` | ![Dot Dark](./assets/demo-dot-dark.svg)<br/>![Dot Light](./assets/demo-dot-light.svg) |
| **2. GitHub README / Notion Inline (`20px`)** | `--style micro` | ![Micro Pill](./assets/demo-micro.svg) |
| **3. Slide Deck / PDF Corner Plate (`236×108`)** | `--style stamp` | ![PPT Stamp](./assets/demo-stamp.svg) |
| **4. Proposal Colophon / Social Card (`336×198`)** | `--style card` | ![Swiss Card](./assets/demo-card.svg) |

---

## Everyday Usage Cheat Sheet

### 1. Inside Any AI Chat / IDE (Cursor, Claude, Codex, Gemini, Kimi)
Once `ga-energy-label setup` is run, just tell your agent in plain language:
> *"Stamp an energy label on this proposal"* or *"Grade our co-authorship split on `spec.md`"*

The agent calls the local `ga-energy-label` MCP tool, prints the 2-line `[PoHA L1]` dot-matrix bar in chat, and stamps the `.svg` badge onto your file.

### 2. Zero-Install Browser Sticker Studio (For PMs, Founders & PPT Makers)
Open [`docs/index.html`](./docs/index.html) (or via GitHub Pages at `https://greenaxis-ai.github.io/ga-energy-label/`) to paste text, switch between **Dot-Matrix / Pill / PPT Stamp / Card**, and **1-click download 2× Retina PNG** straight into PowerPoint, Keynote, or WeChat — **100% browser-local, zero upload**.

### 3. CLI One-Liners & GitHub Action
```bash
# Auto-stamp a dot-matrix badge at the bottom of any Markdown file:
ga-energy-label ./README.md --stamp

# Export a clean light-mode corner stamp for PowerPoint / Word:
ga-energy-label ./pitch-deck.pptx --style stamp --theme light --svg ./corner-stamp.svg

# Non-wordcount Human Sovereign % vs. AI Amplification % split:
ga-energy-label coauth --human-file ./notes.md --output-file ./spec.md --svg ./hud.svg

# Verify tamper-evident receipt offline:
ga-energy-label verify --file ./spec.md --human-file ./notes.md --receipt GA-EL-L1-...
```

In `.github/workflows/energy.yml`:
```yaml
- uses: greenaxis-ai/ga-energy-label@v0.3.0
  with:
    file: docs/architecture.md
    style: dot
```

---

## The 1–5 Energy Efficiency Scale (Non-Wordcount)

| Tier | Badge | Verdict |
| :--- | :--- | :--- |
| **L1** | `SOVEREIGN` (`统帅领航`) | Crisp human thesis, explicit non-goals/redlines, measurable units & owners, near-zero AI filler. |
| **L2** | `CRAFTED` (`精炼共创`) | Clear human framing & domain constraints; disciplined AI structural amplification. |
| **L3** | `BALANCED` (`人机均衡`) | Standard co-drafting; functional structure, needs tighter redlines or concrete anchors. |
| **L4** | `DILUTED` (`算力注水`) | Elevated LLM buzzwords, vague ownership, weak negative boundaries. |
| **L5** | `HOLLOW` (`纯电空转`) | ![Slop Demo](./assets/demo-slop-dot.svg) |

---

## License & Attribution

Open-sourced under [**Apache-2.0**](./LICENSE) (with lightweight [**CLA**](./CLA.md)) by **Green Axis (Wuxi) Technology Co., Ltd.** (`绿轴（无锡）科技有限公司`) as part of the **PoHA (`Proof of Human-Accountable Action`)** open developer ecosystem.
