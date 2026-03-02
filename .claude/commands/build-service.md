Build the $ARGUMENTS service module for InboxPilot.

Before writing any code:
1. Read `docs/architecture.md` for system context
2. Read `docs/schemas.md` for database models and data contracts
3. Read the matching `skills/$ARGUMENTS/SKILL.md` for implementation details

Then implement:
1. Create `app/services/$ARGUMENTS.py` following the SKILL.md instructions exactly
2. Create `app/schemas/` Pydantic models if needed
3. Create `tests/test_$ARGUMENTS.py` with comprehensive tests
4. Run `pytest -q` and fix any failures
5. Run `ruff check . --fix && ruff format .`
6. Run `mypy app/ --strict` and fix type errors
