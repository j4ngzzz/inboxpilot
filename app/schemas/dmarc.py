import uuid

from pydantic import BaseModel


class DmarcUploadResponse(BaseModel):
    report_id: str
    org_name: str
    domain: str
    total_messages: int
    pass_count: int
    fail_count: int
    record_count: int


class DmarcSummaryResponse(BaseModel):
    domain_id: uuid.UUID
    days: int
    total_reports: int
    total_messages: int
    pass_count: int
    fail_count: int
    pass_rate: float
