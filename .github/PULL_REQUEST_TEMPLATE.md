## Summary

- What changed and why?

## Checklist

- [ ] Zero external runtime dependencies (`pyproject.toml` `dependencies = []`)
- [ ] Zero outbound network calls (verified by `test_zero_network_no_socket_guarantee`)
- [ ] Added/updated tests and verified `pytest -q` & `ruff check src tests` pass
