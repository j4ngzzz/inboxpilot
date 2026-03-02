# InboxPilot Project Memory

## Key Patterns
- Run tests: `python -m pytest -q` (ruff/mypy not on PATH; use `python -m ruff`)
- ruff auto-fixes imports and formatting: `python -m ruff check . --fix && python -m ruff format .`
- asyncio_mode = "auto" in pyproject.toml — no @pytest.mark.asyncio needed
- Python 3.14 on Windows; pydnsbl sets WindowsSelectorEventLoopPolicy at import (deprecated warning, harmless)

## Services Built
- `app/services/blacklist_checker.py` — blacklist monitoring (branch: feat/blacklist-monitor)
  - Custom `_SpamhausIpProvider` + `_SpamhausDomainProvider` filter 127.255.255.x error codes
  - `check_ip_blacklists(ip, timeout=5)` → `IpBlacklistResult` (async, uses pydnsbl)
  - `check_domain_blacklists(domain, timeout=5)` → `DomainBlacklistResult` (async, pydnsbl)
  - `check_single_dnsbl(ip, dnsbl, timeout=5)` → `dict | None` (sync, dns.resolver fallback)
  - Passes `loop=asyncio.get_running_loop()` to avoid pydnsbl constructor issues

## Testing Patterns
- Mock pydnsbl checkers: `patch("pydnsbl.DNSBLIpChecker")` + `AsyncMock` for `check_async`
- Mock dns.resolver: `patch("dns.resolver.Resolver")` — return list of plain strings for A records
  (str("127.0.0.2") == "127.0.0.2" so plain strings work as mock answers)
- `MagicMock(host="foo")` correctly sets `.host` attribute

## Architecture Notes
- See docs/architecture.md and docs/schemas.md for full specs
- Pydantic output schemas (not raw strings) required for all service functions
- UUID PKs on all DB models; standard envelope `{"data": ..., "error": null}`
