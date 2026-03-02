import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class HealthScore(SQLModel, table=True):
    __tablename__ = "health_scores"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    domain_id: uuid.UUID = Field(foreign_key="domains.id", index=True)
    calculated_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    overall_score: int = Field(default=0)
    spf_score: int = Field(default=0)
    dkim_score: int = Field(default=0)
    dmarc_score: int = Field(default=0)
    blacklist_score: int = Field(default=0)
    inbox_placement_score: int | None = Field(default=None)
    spam_score: float | None = Field(default=None)
    factors: dict[str, Any] = Field(
        default_factory=dict, sa_column=Column(JSON, nullable=False, server_default="{}")
    )
