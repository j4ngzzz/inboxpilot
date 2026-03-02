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
