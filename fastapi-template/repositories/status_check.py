from datetime import datetime

from sqlalchemy import desc

from models.status_check import StatusCheck
from repositories.base import BaseRepository


class StatusCheckRepository(BaseRepository[StatusCheck]):
    def __init__(self, db) -> None:
        super().__init__(StatusCheck, db)

    def create_check(self, is_ok: bool) -> StatusCheck:
        return self.create(checked_at=datetime.utcnow(), is_ok=is_ok)

    def latest(self) -> StatusCheck | None:
        return self.db.query(StatusCheck).order_by(desc(StatusCheck.checked_at)).first()
