# Changelog

All notable changes to `ga-energy-label` will be documented in this file.

## [0.3.3] - 2026-11-29

### Added
- Official MCP Registry ownership verification marker (`<!-- mcp-name: io.github.greenaxis-ai/ga-energy-label -->`) in `README.md` for PyPI package validation.
- Automated `.github/workflows/mcp-registry.yml` workflow using GitHub Actions OIDC (`mcp-publisher login github-oidc`) to publish under the `io.github.greenaxis-ai` organization namespace.

### Changed
- Updated Action usage snippets and package manifests to `v0.3.3` / `0.3.3`.

## [0.3.2] - 2026-11-28

### Fixed
- **License & Notice**: Replaced truncated `LICENSE` with verbatim official Apache License 2.0 (including Section 9 & Appendix) so GitHub detects `Apache-2.0` cleanly; added `NOTICE` for Section 6 trademark boundaries.
- **Installer & Wheel Packaging**: Bundled `SKILL.md` into `ga_energy_label/data/SKILL.md` via `importlib.resources` so `pip install` / `uvx` runs `setup` reliably; corrected Claude Code MCP path to `~/.claude.json`; switched default `--lang` to `en` and added `--dry-run` plus atomic config writes.
- **GitHub Action Security**: Moved all `${{ inputs.* }}` references into `env:` in `action.yml` to prevent script injection; added `theme`, `lang`, `fail_on_tier`, and structured `outputs` (`tier`, `label`, `receipt`, `slop_count`).
- **Browser Studio Parity**: Upgraded `docs/index.html` with EN/ZH toggle and 100% isomorphic scoring + SHA-256 `GA-EL-...` receipts matching the Python CLI.
- **Anti-Stuffing Guard**: Penalized bare keyword-stuffing strings lacking prose context in `scorer.py` and added `--fail-on-tier` CI exit code `3`.
- **Sanitization & Alignment**: Removed internal references from `SKILL.md` / `README.zh-CN.md`, added English `demo-card-en.svg`, aligned all 7 version manifests to `0.3.2`, tightened `requires-python = ">=3.10"`, and added `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and CI/Pages/PyPI OIDC workflows.

## [0.3.1] - 2026-11-28

### Fixed
- Updated CI Python matrix to `3.10–3.12`.
- Fixed short-spec scoring accuracy, added `scan_slop_lines` AI cliché locator, and cleaned HUD transcript tag filtering.

## [0.3.0] - 2026-11-28

### Added
- Real-time Claude Code `statusLine` HUD, 4 SVG badge sizes (`dot`, `micro`, `stamp`, `card`), one-command `setup`, Markdown `--stamp`, and zero-dependency stdio MCP server.
