import uuid
from datetime import datetime

from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlmodel import Field, SQLModel


class Domain(SQLModel, table=True):
    __tablename__ = "domains"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    domain: str = Field(index=True, unique=True)
    user_id: uuid.UUID = Field(index=True)
    sending_ips: list[str] = Field(
        default_factory=list, sa_column=Column(ARRAY(String), nullable=False, server_default="{}")
    )
    dkim_selectors: list[str] = Field(
        default_factory=lambda: ["google", "selector1", "selector2"],
        sa_column=Column(ARRAY(String), nullable=False),
    )
    monitoring_enabled: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
