# `ga-energy-label` — 绿轴·人机共创五级能效标（实时状态栏 HUD + 四尺寸贴纸 + MCP）

**[简体中文](./README.zh-CN.md) | [English](./README.md)**

[![CI](https://github.com/greenaxis-ai/ga-energy-label/actions/workflows/ci.yml/badge.svg)](https://github.com/greenaxis-ai/ga-energy-label/actions/workflows/ci.yml) ![PoHA L1 Micro Pill](./assets/demo-micro-zh.svg) ![零第三方依赖](https://img.shields.io/badge/依赖-0%20(Python标准库)-brightgreen) ![开源协议](https://img.shields.io/badge/协议-Apache--2.0-blue) ![实时HUD+MCP](https://img.shields.io/badge/Claude%20Code-实时状态栏%20%2B%20MCP-10b981)

> **大模型时代，按字数算工作量早就失效了。** 决策者 300 字语音里定下的 4 条死红线、3 次方向急刹车与明确签字归责，本源含金量远胜 AI 扩写的 2 万字排比空话。
>
> `ga-energy-label` **零第三方依赖、100% 零外网纯本地运行**（CI 内置禁网 `no-socket` 单测自证），严格区分两条工作流：
> 1. **实时过程遥测（Claude Code `statusLine` 插件）**：每聊完一轮直接读取本机 `.jsonl` 真实交互日志，在输入框下方刷新 `[PoHA L1] ██████████░░ 85% 本源 │ 倍增 1:9.2 │ 1级·本源级`（保留原有 `claude-hud` 并排显示）。
> 2. **完稿去水自检与快照贴纸（MCP + Skill + CLI + Action + 网页工作台）**：直读 `.md / .pptx / .docx / .txt`，精准标出 AI 套话所在行号，输出 **4 种克制尺寸 SVG 贴纸** 及 `GA-EL-...` 本地 SHA-256 快照回执码。

![Tier 1 Dot-Matrix HUD](./assets/demo-dot-dark-zh.svg)

---

## 一键安装（Mac / Windows / Linux 通用）

```bash
# 免污染全局环境直接运行（PyPI 发包后可用）：
uvx ga-energy-label ./README.zh-CN.md

# 或从 GitHub 直接安装：
pip install git+https://github.com/greenaxis-ai/ga-energy-label.git

# 先预览将修改的配置路径，确认后再一键写入：
ga-energy-label setup --dry-run
ga-energy-label setup --lang zh
```

`ga-energy-label setup` 会自动扫描本机已装工具（**Claude Code `~/.claude.json`、Cursor、Codex、Gemini CLI、Kimi Code**），先备份原配置（`.bak-*`），然后自动释放内置 `SKILL.md`、注册 **MCP 服务** 并启用 **Claude Code 实时状态栏**（默认英文 `--lang en`，国内用户可加 `--lang zh`；敲 `ga-energy-label setup --remove-hud` 可随时恢复原状）。

**Claude Code / Cursor 插件发现安装**：
```text
/plugin marketplace add greenaxis-ai/ga-energy-label
/plugin install ga-energy-label
```
*（仓库自带 `.cursor-plugin/`、`.claude-plugin/`、`.mcp.json` 与 `skills/ga-energy-label/SKILL.md`，支持 Cursor 与 Claude Code 一键识别挂载。）*

---

## 装完之后怎么用出来？（3 个真实日常场景）

### 场景 1：在 Claude Code 里 —— 输入框底下每轮自动实时跳动
```text
[Opus] │ my-project git:(main)                                      ← 原有 claude-hud 完整保留
[PoHA L1] ██████████░░ 85% 本源 │ 倍增 1:8.6 │ 1级·本源级 (6轮)      ← 实时人机本源能效条
```

### 场景 2：在 AI 编程与对话工具里（Antigravity / Cursor / Codex / Kimi）—— 说一句话就盖章
通过自动挂载好的 **MCP + Skill**，写完方案或规格书后直接说一句 **「给这份方案打个能效标」**，本地秒出两行点阵条与 `.svg` 贴纸。

### 场景 3：做 PPT / 发微信汇报 —— 打开网页本地秒出高清 PNG
直接打开仓库中的离线单页 [`docs/index.html`](./docs/index.html)（或 GitHub Pages：`https://greenaxis-ai.github.io/ga-energy-label/`）：
- 0 字节上传服务器，支持中英双语切换；
- 纯文本/Markdown 打分规则与 SHA-256 `GA-EL-...` 回执码**与 Python CLI 100% 同构一致**，一键导出 2× 高清 PNG 拖进 PPT 右下角。

---

## 四种克制贴纸尺寸速查表

| 适用位置 | 参数 | 1:1 真实渲染效果 |
| :--- | :--- | :--- |
| **1. 方案文末 / PR 评论 / 公众号落款（`392×56` 默认）** | `--style dot` | ![Dot Dark](./assets/demo-dot-dark-zh.svg)<br/>![Dot Light](./assets/demo-dot-light-zh.svg) |
| **2. GitHub 顶部 / Notion 标题旁微胶囊（`20px` 高）** | `--style micro` | ![Micro Pill](./assets/demo-micro-zh.svg) |
| **3. PPT 封面右下角 / PDF 签字栏旁铭牌（`236×108`）** | `--style stamp` | ![PPT Stamp](./assets/demo-stamp-zh.svg) |
| **4. 正式立项书封底 / 分享卡（`336×198`）** | `--style card` | ![Swiss Card](./assets/demo-card.svg) |

---

## 命令行与 GitHub Action 速查

```bash
# 一键给 Markdown 文末自动盖上点阵能效章（免敲子命令）：
ga-energy-label ./技术方案.md --stamp

# 给 PPT 或 Word 生成右下角浅色工业铭牌：
ga-energy-label ./汇报演示.pptx --style stamp --theme light --svg ./ppt角标.svg

# 测算「人 vs AI」非字数本源权重比：
ga-energy-label coauth --human-file ./原始批注.md --output-file ./终稿.md --svg ./hud.svg

# CI 门禁：若出现 4 级稀释或 5 级无源空话直接返回退出码 3 拦截：
ga-energy-label ./终稿.md --fail-on-tier 4

# 本地核验文档自打标后是否被改动过一个字：
ga-energy-label verify --file ./终稿.md --human-file ./原始批注.md --receipt GA-EL-L1-...
```

在 `.github/workflows/energy.yml` 中配置自动审计每次提交：
```yaml
- uses: greenaxis-ai/ga-energy-label@v0.3.3
  with:
    file: docs/spec.md
    style: dot
    fail_on_tier: "5"
```

---

## 能力边界与非目标（Limitations & Threat Model）

- **定位是“文档脱水自检器（AI-Slop Linter）”，而非防作弊测谎仪**：静态文件打分帮作者和团队抓出空话、补齐边界；刻意绕过词表的对抗改写可以躲过静态扫描，但纯粹堆砌无上下文关键词会被显式拦截降级。
- **过程遥测与静态扫描分离**：Claude Code `statusLine` 基于真实 `.jsonl` 对话轨迹遥测；静态文件打分仅基于文本自身结构。
- **本地快照摘要，非第三方司法鉴证**：`GA-EL-...` 为本地无私钥 SHA-256 摘要，仅用于校验**出评之后内容未被篡改**（有限保证），不替代商业第三方存证或 C2PA/X.509 签名认证。
- **纯本地零联网承诺**：已内置 CI 禁网（`socket` 阻断）单测，绝不上传任何对话日志或客户文档。

---

## 开源许可、商标说明与出品主体

本项目由 **绿轴（无锡）科技有限公司**（`Green Axis (Wuxi) Technology Co., Ltd.`）基于 **PoHA（Proof of Human-Accountable Action，可归责行为证明）** 开源生态发布，代码遵循 [`Apache-2.0`](./LICENSE) 协议，商标与认证边界见 [`NOTICE`](./NOTICE)（依据 Apache-2.0 第 6 条），贡献协议见 [`CLA.md`](./CLA.md)。
