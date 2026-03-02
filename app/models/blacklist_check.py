import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class BlacklistCheck(SQLModel, table=True):
    __tablename__ = "blacklist_checks"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    domain_id: uuid.UUID = Field(foreign_key="domains.id", index=True)
    ip_address: str = Field(index=True)
    checked_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    total_lists_checked: int = Field(default=0)
    listed_count: int = Field(default=0)
    listings: list[dict[str, Any]] = Field(
        default_factory=list, sa_column=Column(JSON, nullable=False, server_default="[]")
    )
    clean: bool = Field(default=True)
