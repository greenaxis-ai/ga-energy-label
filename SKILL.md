---
name: ga-energy-label
description: 中文名：人机共创五级能效标。用于对方案、报告、PPT（.pptx）、Word（.docx）或代码规格书做1至5级人机含金量能效评定，非字数测算「人类主权权重% vs AI放大权重%」与统帅杠杆比，一键生成Claude点阵条（dot）、20px小胶囊（micro）、PPT右下角精巧铭牌（stamp）或瑞士五阶卡（card）及回执码。用户说「打能效标」「测含金量」「人机权重」「点阵贴纸」或重点定稿收口时使用。
metadata:
  version: "0.2.0"
---

# 人机共创含金量五级能效标（`ga-energy-label` v0.2 · 点阵条 / 小胶囊 / PPT角标）

按 **1～5 级能效刻度**（`L1·统帅领航` → `L5·纯电空转`）零外网离线评定文档纯度与非字数人机主权贡献比，支持 **4 种克制贴纸尺寸**，告别傻大粗整页海报。

## 四种贴纸尺寸怎么选（`--style`）

- **`dot`（默认推荐 · `392×56` Claude HUD 发光点阵条）**：适合贴方案文末、GitHub PR、公众号底部，支持 `--theme dark|light`。
- **`micro`（`212×20` 行内微胶囊）**：适合放 GitHub `README` 顶部徽章栏、Notion 标题旁或表格单元格。
- **`stamp`（`236×108` PPT 右下角精巧工业铭牌）**：专为 PPT 封面右下角、Word/PDF 签字栏旁设计，不抢版面。
- **`card`（`336×198` 瑞士五阶展示卡）**：适合正式立项书封底或单独社交分享。

## 调用方式（MCP 优先，命令行兜底）

1. **MCP（`ga-energy-label`）**：直接调 `grade_artifact` 或 `grade_coauthorship`（支持 `style="dot"|"micro"|"stamp"|"card"`、`theme="dark"|"light"`、`stamp_markdown=True`）。
2. **命令行快捷用法**：
   ```bash
   # 直接给 Markdown 文末自动盖上点阵能效条（免敲 grade 子命令）：
   ga-energy-label <方案.md> --stamp

   # 给 PPT / Word 导出右下角浅色工业铭牌：
   ga-energy-label <汇报.pptx> --style stamp --theme light --svg <角标.svg>

   # 测算人机非字数主权权重比：
   ga-energy-label coauth --human-file <原始批注.md> --output-file <最终成品.md> --style dot --svg <点阵条.svg>
   ```
3. **内网企微沙盒（绿马仕环境）**：若存在 `/opt/team-skills/ga-energy-label/scripts/ga_energy_label_cli.py`，直接运行：
   ```bash
   python3 /opt/team-skills/ga-energy-label/scripts/ga_energy_label_cli.py /opt/data/workspace/待测.pptx --style stamp --theme light --svg /opt/data/workspace/outputs/能效角标.svg
   ```

## 输出回执规矩

直接在对话里贴出 **2 行纯字符点阵状态栏（`[PoHA L1] ████████████░░░░ ...`）**，并附 `.svg` 贴纸路径。
