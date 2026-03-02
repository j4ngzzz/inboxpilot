import uuid
from datetime import datetime

from pydantic import BaseModel


class DomainCreate(BaseModel):
    domain: str
    user_id: uuid.UUID
    sending_ips: list[str] = []
    dkim_selectors: list[str] = ["google", "selector1", "selector2"]
    monitoring_enabled: bool = True


class DomainResponse(BaseModel):
    id: uuid.UUID
    domain: str
    user_id: uuid.UUID
    sending_ips: list[str]
    dkim_selectors: list[str]
    monitoring_enabled: bool
    created_at: datetime


class DnsCheckHistoryItem(BaseModel):
    id: uuid.UUID
    domain_id: uuid.UUID
    checked_at: datetime
    spf_valid: bool
    dkim_valid: bool
    dmarc_valid: bool
    dmarc_policy: str | None
    has_starttls: bool
    reverse_dns_valid: bool
    dnssec_enabled: bool
