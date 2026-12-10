from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class StatusCheck(Base):
    __tablename__ = "status_check"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_ok: Mapped[bool] = mapped_column(Boolean, nullable=False)
