"""監査ログ。業務データとは分け、追記のみ（CLAUDE.md §6）。"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, uuid_pk


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("registration_sessions.id"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_type: Mapped[str] = mapped_column(String(40), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # 年齢確認モードで使う（例: AGE_OVER_20）
    required_condition: Mapped[str | None] = mapped_column(String(64), nullable=True)
    result: Mapped[str | None] = mapped_column(String(40), nullable=True)
    provided_attributes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    # "metadata" は SQLAlchemy の予約名なので、属性名を分けて列名だけ metadata にする
    log_metadata: Mapped[dict | None] = mapped_column(
        "metadata", JSONB, nullable=True
    )

    session: Mapped["RegistrationSession"] = relationship(  # noqa: F821
        back_populates="audit_logs"
    )
