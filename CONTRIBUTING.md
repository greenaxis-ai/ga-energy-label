# Contributing to `ga-energy-label`

Thank you for your interest in contributing! All contributions are governed by our [`Apache-2.0`](./LICENSE) license and lightweight [`CLA.md`](./CLA.md).

## Development Setup

```bash
git clone https://github.com/greenaxis-ai/ga-energy-label.git
cd ga-energy-label
python3 -m pip install -e . pytest ruff
pytest -q
ruff check src tests
```

## Engineering Guidelines

1. **Zero external runtime dependencies**: `pyproject.toml` `dependencies = []` must remain empty—use Python 3.10+ stdlib only.
2. **Zero outbound network calls**: never introduce telemetry, remote font/CDN links in `docs/index.html`, or outbound HTTP clients.
3. **Version alignment**: keep `pyproject.toml`, `src/ga_energy_label/__init__.py`, `server.json`, `.claude-plugin/*.json`, and `SKILL.md` on the same version (verified automatically in `tests/test_energy_label.py`).
4. **Tests**: add unit & counterexample tests for any scoring, extraction, or installer change before opening a Pull Request.
