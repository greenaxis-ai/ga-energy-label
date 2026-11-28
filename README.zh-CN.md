# `ga-energy-label` — 绿轴·人机共创五级能效标（实时状态栏 HUD + 四尺寸贴纸 + MCP）

**[简体中文](./README.zh-CN.md) | [English](./README.md)**

![PoHA L1 Micro Pill](./assets/demo-micro-zh.svg) ![零第三方依赖](https://img.shields.io/badge/依赖-0%20(Python标准库)-brightgreen) ![开源协议](https://img.shields.io/badge/协议-Apache--2.0-blue) ![实时HUD+MCP](https://img.shields.io/badge/Claude%20Code-实时状态栏%20%2B%20MCP-10b981)

> **大模型时代，按字数算工作量早就失效了。** 决策者 300 字语音里定下的 4 条死红线、3 次方向急刹车与明确签字归责，主权含金量远胜 AI 扩写的 2 万字排比空话。
>
> `ga-energy-label` **零第三方依赖、100% 零外网纯本地运行**，同时提供**「实时仪表盘」+「完稿盖章器」**双形态：
> 1. **实时跳动状态栏（Claude Code 原生 `statusLine` 插件）**：每聊完一轮，输入框正下方自动实时刷新当前会话的 `[PoHA L1] ██████████░░ 84% 主权 │ 杠杆 1:9.2 │ 1级·统帅领航`（若你原本装了 `claude-hud`，自动无损接在它下一行并排显示！）。
> 2. **完稿盖章与多尺寸贴纸（MCP + Skill + CLI + 网页工作台）**：直读 `.md / .pptx / .docx`，一键生成 **Claude 点阵条、20px 行内微胶囊、PPT 右下角精巧铭牌、瑞士五阶卡** 及 `GA-EL-...` 篡改可检测回执码。

![Tier 1 Dot-Matrix HUD](./assets/demo-dot-dark-zh.svg)

---

## 两行命令「一体全自动安装」（Mac / Windows / Linux 团队与外部通用）

无论是一体设计师团队新电脑，还是 GitHub 外部开发者，打开终端只敲这两行：

```bash
pip install git+https://github.com/greenaxis-ai/ga-energy-label.git
ga-energy-label setup
```

`ga-energy-label setup` 会自动扫描电脑上已装的工具（**Claude Code、Cursor、Codex、Gemini CLI、Kimi Code**），先自动备份原配置（`.bak`），然后**一次性全自动配好 MCP 服务 + Skill 技能 + Claude Code 输入框底下的实时跳动状态栏**！（想关掉实时栏只需敲 `ga-energy-label setup --remove-hud` 一秒恢复原状。）

如果只用 **Claude Code 插件市场**，也可以在对话框里敲两行直装：
```text
/plugin marketplace add greenaxis-ai/ga-energy-label
/plugin install ga-energy-label
```

---

## 装完之后怎么用出来？（3 个真实日常场景）

### 场景 1：在 Claude Code 里 —— 不用管它，输入框底下每轮自动实时跳动！
装好后打开 Claude Code 正常干活，每发一句话，输入框正下方都会实时读取本场对话并跳动刷新：
```text
[Opus] │ my-project git:(main)                                      ← 原有 claude-hud 完整保留
[PoHA L1] ██████████░░ 84% 主权 │ 杠杆 1:8.6 │ 1级·统帅领航 (6轮)   ← 实时人机主权能效条
```

### 场景 2：在聊天/编程软件里（Antigravity / Cursor / Codex / Kimi / 企微绿马仕）—— 说一句话就盖章
软件不支持输入框底栏的地方，直接通过已自动挂好的 **MCP + Skill** 用出来。写完方案、汇报或代码后，随口跟 AI 说一句：
> **「给这份方案打个能效标」** 或 **「把点阵能效贴纸盖在文档末尾」**

AI 就会在本地秒调 `ga-energy-label`，在回复里打出两行点阵条，并把对应尺寸的 `.svg` 贴纸存盘或直接嵌进 Markdown 末尾！

### 场景 3：做 PPT / 发微信汇报 —— 打开网页拖进去点一下拿高清 PNG
双击打开仓库里的纯前端单页 [`docs/index.html`](./docs/index.html)（或开启 GitHub Pages 后的网址 `https://greenaxis-ai.github.io/ga-energy-label/`）：
- 0 字节上传服务器，粘贴文字即出结果；
- 点选 **「PPT 精巧角标 (`stamp`)」** 或 **「点阵横条 (`dot`)」** → 点 **「下载 2x 高清 PNG」**，直接拖进 PPT 右下角！

---

## 四种克制贴纸尺寸速查表

| 适用位置 | 参数 | 1:1 真实渲染效果 |
| :--- | :--- | :--- |
| **1. 方案文末 / PR 评论 / 公众号落款（`392×56` 默认）** | `--style dot` | ![Dot Dark](./assets/demo-dot-dark-zh.svg)<br/>![Dot Light](./assets/demo-dot-light-zh.svg) |
| **2. GitHub 顶部 / Notion 标题旁微胶囊（`20px` 高）** | `--style micro` | ![Micro Pill](./assets/demo-micro-zh.svg) |
| **3. PPT 封面右下角 / PDF 签字栏旁铭牌（`236×108`）** | `--style stamp` | ![PPT Stamp](./assets/demo-stamp-zh.svg) |
| **4. 正式立项书封底 / 朋友圈分享卡（`336×198`）** | `--style card` | ![Swiss Card](./assets/demo-card.svg) |

---

## 命令行与 GitHub Action 速查

```bash
# 一键给 Markdown 文末自动盖上点阵能效章（免敲子命令）：
ga-energy-label ./技术方案.md --stamp

# 给 PPT 或 Word 生成右下角浅色工业铭牌：
ga-energy-label ./汇报演示.pptx --style stamp --theme light --svg ./ppt角标.svg

# 测算「人 vs AI」非字数主权权重比：
ga-energy-label coauth --human-file ./原始批注.md --output-file ./终稿.md --svg ./hud.svg

# 本地核验文档自打标后是否被改动过一个字：
ga-energy-label verify --file ./终稿.md --human-file ./原始批注.md --receipt GA-EL-L1-...
```

在 `.github/workflows/energy.yml` 中配置自动审计每次提交：
```yaml
- uses: greenaxis-ai/ga-energy-label@v0.3.0
  with:
    file: docs/spec.md
    style: dot
```

---

## 开源许可与出品主体

本项目由 **绿轴（无锡）科技有限公司**（`Green Axis (Wuxi) Technology Co., Ltd.`）基于 **PoHA（Proof of Human-Accountable Action，可归责行为证明）** 方法学开源发布，遵循 [`Apache-2.0`](./LICENSE) 协议及轻量级 [`CLA.md`](./CLA.md)。
