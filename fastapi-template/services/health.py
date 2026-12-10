from sqlalchemy import text
from sqlalchemy.orm import Session

from repositories.status_check import StatusCheckRepository
from schemas.health import HealthResponse


class HealthService:
    def __init__(self, db: Session) -> None:
        self.repo = StatusCheckRepository(db)

    def check(self) -> HealthResponse:
        try:
            self.repo.db.execute(text("SELECT 1"))
            is_ok = True
        except Exception:
            is_ok = False

        check = self.repo.create_check(is_ok)
        return HealthResponse(status="ok" if is_ok else "degraded", db_ok=is_ok, checked_at=check.checked_at)
