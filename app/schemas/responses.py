from pydantic import BaseModel


class APIResponse[T](BaseModel):
    data: T | None = None
    error: str | None = None
    meta: dict[str, object] | None = None
