import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel


class DmarcReport(SQLModel, table=True):
    __tablename__ = "dmarc_reports"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    domain_id: uuid.UUID = Field(foreign_key="domains.id", index=True)
    report_id: str = Field(index=True)
    org_name: str
    begin_date: datetime
    end_date: datetime
    policy_domain: str
    policy_published: str
    total_messages: int = Field(default=0)
    pass_count: int = Field(default=0)
    fail_count: int = Field(default=0)
    ingested_at: datetime = Field(default_factory=datetime.utcnow)


class DmarcReportRecord(SQLModel, table=True):
    __tablename__ = "dmarc_report_records"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    report_id: uuid.UUID = Field(foreign_key="dmarc_reports.id", index=True)
    source_ip: str = Field(index=True)
    count: int
    disposition: str
    dkim_aligned: bool
    spf_aligned: bool
    dkim_result: str
    spf_result: str
    header_from: str
    envelope_from: str | None = Field(default=None)
    reverse_dns: str | None = Field(default=None)
    country: str | None = Field(default=None)
