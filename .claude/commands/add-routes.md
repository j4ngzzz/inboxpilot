Add API routes for the $ARGUMENTS resource to InboxPilot.

Before writing any code:
1. Read `docs/schemas.md` for the database models and response envelope pattern
2. Read the existing routes in `app/api/routes/` for patterns to follow
3. Read `docs/architecture.md` for the data flow

Then implement:
1. Create `app/api/routes/$ARGUMENTS.py` with FastAPI router
2. Follow the response envelope: {"data": ..., "error": null}
3. Use dependency injection for DB sessions
4. Create corresponding test file
5. Register the router in `app/main.py`
6. Run `pytest -q`, `ruff check . --fix`, `mypy app/ --strict`
