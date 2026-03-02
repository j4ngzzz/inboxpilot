import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel


class InboxPlacementTest(SQLModel, table=True):
    __tablename__ = "inbox_placement_tests"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    domain_id: uuid.UUID = Field(foreign_key="domains.id", index=True)
    test_id: str = Field(index=True, unique=True)
    subject: str
    from_address: str
    status: str = Field(default="pending")
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = Field(default=None)
    total_seeds: int = Field(default=0)
    inbox_count: int = Field(default=0)
    spam_count: int = Field(default=0)
    missing_count: int = Field(default=0)
    inbox_rate: float = Field(default=0.0)
    spam_rate: float = Field(default=0.0)


class InboxPlacementResult(SQLModel, table=True):
    __tablename__ = "inbox_placement_results"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    test_id: uuid.UUID = Field(foreign_key="inbox_placement_tests.id", index=True)
    seed_email: str
    provider: str
    placement: str
    folder: str | None = Field(default=None)
    latency_seconds: float | None = Field(default=None)
    checked_at: datetime = Field(default_factory=datetime.utcnow)
