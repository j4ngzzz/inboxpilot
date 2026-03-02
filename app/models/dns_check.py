import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class DnsCheck(SQLModel, table=True):
    __tablename__ = "dns_checks"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    domain_id: uuid.UUID = Field(foreign_key="domains.id", index=True)
    checked_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    # SPF
    spf_record: str | None = Field(default=None)
    spf_valid: bool = Field(default=False)
    spf_dns_lookups: int = Field(default=0)
    spf_warnings: list[str] = Field(
        default_factory=list, sa_column=Column(JSON, nullable=False, server_default="[]")
    )

    # DKIM
    dkim_records: dict[str, Any] = Field(
        default_factory=dict, sa_column=Column(JSON, nullable=False, server_default="{}")
    )
    dkim_valid: bool = Field(default=False)

    # DMARC
    dmarc_record: str | None = Field(default=None)
    dmarc_valid: bool = Field(default=False)
    dmarc_policy: str | None = Field(default=None)
    dmarc_subdomain_policy: str | None = Field(default=None)
    dmarc_pct: int = Field(default=100)
    dmarc_rua: str | None = Field(default=None)

    # MX / Infrastructure
    mx_hosts: list[dict[str, Any]] = Field(
        default_factory=list, sa_column=Column(JSON, nullable=False, server_default="[]")
    )
    has_starttls: bool = Field(default=False)
    reverse_dns_valid: bool = Field(default=False)
    dnssec_enabled: bool = Field(default=False)
