import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Finding(BaseModel):
    area: Literal["SPF", "DKIM", "DMARC", "Blacklist", "Content", "Infrastructure"]
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    finding: str
    impact: str
    recommendation: str
    technical_details: str


class DiagnosticReport(BaseModel):
    overall_health_score: int = Field(ge=0, le=100)
    summary: str
    findings: list[Finding]
    priority_actions: list[str]  # Top 3 actions ordered by impact


class DiagnosticRequest(BaseModel):
    include_inbox_test: bool = False
    include_spam_check: bool = False
    from_address: str | None = None
    subject: str | None = None
    html_body: str | None = None
    text_body: str | None = None
    email_content_base64: str | None = None


class DiagnosticProgress(BaseModel):
    task_id: str
    step: Literal[
        "started",
        "dns_check",
        "blacklist_check",
        "inbox_placement",
        "spam_scoring",
        "llm_analysis",
        "health_score",
        "completed",
        "failed",
    ]
    status: Literal["started", "in_progress", "completed", "failed"]
    progress: int = Field(ge=0, le=100)
    detail: str | None = None
    error: str | None = None


class DiagnosticSummaryResponse(BaseModel):
    domain: str
    domain_id: uuid.UUID
    task_id: str | None = None
    health_score: dict[str, object] | None = None
    completed_at: datetime | None = None
