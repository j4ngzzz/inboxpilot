from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from app.db.session import get_session
from app.main import app


@pytest.fixture
async def async_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        echo=False,
    )
    # Exclude tables that use PostgreSQL-specific ARRAY columns (not supported by SQLite).
    # Domain.sending_ips / Domain.dkim_selectors use ARRAY(String()) which SQLite can't DDL.
    # SQLite doesn't enforce FK constraints by default, so dependent tables still work fine.
    sqlite_tables = [
        t
        for t in SQLModel.metadata.sorted_tables
        if not any(type(c.type).__name__ == "ARRAY" for c in t.columns)
    ]

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all, tables=sqlite_tables)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all, tables=sqlite_tables)
    await engine.dispose()


@pytest.fixture
async def client(async_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_session() -> AsyncGenerator[AsyncSession, None]:
        yield async_session

    app.dependency_overrides[get_session] = _override_get_session
    transport = ASGITransport(app=app)  # type: ignore[arg-type]
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
