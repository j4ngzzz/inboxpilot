from datetime import datetime

from pydantic import BaseModel


class DnsCheckRequest(BaseModel):
    domain: str
    dkim_selectors: list[str] = [
        "google",
        "selector1",
        "selector2",
        "default",
        "s1",
        "s2",
        "k1",
        "dkim",
    ]
    timeout: float = 5.0
    skip_tls: bool = False


class SpfResult(BaseModel):
    record: str | None = None
    valid: bool = False
    dns_lookups: int = 0
    warnings: list[str] = []
    score: int = 0


class DkimResult(BaseModel):
    records: dict[str, str] = {}
    valid: bool = False
    selectors_found: list[str] = []
    score: int = 0


class DmarcResult(BaseModel):
    record: str | None = None
    valid: bool = False
    policy: str | None = None
    subdomain_policy: str | None = None
    pct: int = 100
    rua: str | None = None
    score: int = 0


class MxHost(BaseModel):
    preference: int
    hostname: str
    tls: bool = False


class DnsCheckResponse(BaseModel):
    domain: str
    checked_at: datetime
    spf: SpfResult
    dkim: DkimResult
    dmarc: DmarcResult
    mx_hosts: list[MxHost]
    has_starttls: bool
    reverse_dns_valid: bool
    dnssec_enabled: bool
    overall_score: int
