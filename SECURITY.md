# Security Policy

## Local-Only & Zero-Telemetry Guarantee

`ga-energy-label` processes all documents, SVG stickers, MCP requests, and Claude Code `.jsonl` session transcripts **100% locally** with zero outbound network calls (verified by `test_zero_network_no_socket_guarantee` in CI).

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `0.3.x` | ✅ Yes |
| `< 0.3.0` | ❌ No |

## Reporting a Vulnerability

If you discover a security vulnerability (such as workflow script injection, path traversal, or unintended data exposure):

- **Do not** open a public issue with exploit details before a fix is ready.
- Report privately via **GitHub Security Advisories** (`https://github.com/greenaxis-ai/ga-energy-label/security/advisories/new`) or email `opensource@greenaxis.ai`.
- We aim to acknowledge reports within 72 hours and publish a patched release promptly.
