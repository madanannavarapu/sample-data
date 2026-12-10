from datetime import datetime

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    db_ok: bool
    checked_at: datetime | None = None
