from pydantic import BaseModel


class SeedAccount(BaseModel):
    email: str
    password: str
    provider: str  # gmail | outlook | yahoo | aol
    imap_host: str
    imap_port: int = 993
    inbox_folder: str = "INBOX"
    spam_folder: str


class InboxTestRequest(BaseModel):
    from_address: str
    subject: str
    html_body: str
    text_body: str
    seed_accounts: list[SeedAccount] = []


class SeedResult(BaseModel):
    seed_email: str
    provider: str
    placement: str  # "inbox" | "spam" | "missing"
    folder: str | None = None
    latency_seconds: float | None = None


class InboxTestResponse(BaseModel):
    test_id: str
    status: str
    total_seeds: int
    inbox_count: int
    spam_count: int
    missing_count: int
    inbox_rate: float
    spam_rate: float
    results: list[SeedResult]
