"""登録セッション。QR 1 回分の入口。状態機械は CLAUDE.md §5。"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_col, updated_at_col, uuid_pk
from app.models.enums import SessionStatus


class RegistrationSession(Base):
    __tablename__ = "registration_sessions"

    id: Mapped[uuid.UUID] = uuid_pk()
    public_token: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    store_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stores.id"), nullable=False, index=True
    )
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    # 企業が要求する属性コードの配列（例: ["name", "birth_date", "address"]）
    required_attributes: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default=SessionStatus.CREATED, index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    opened_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at = created_at_col()
    updated_at = updated_at_col()

    store: Mapped["Store"] = relationship(back_populates="sessions")  # noqa: F821
    consent: Mapped["Consent | None"] = relationship(  # noqa: F821
        back_populates="session", uselist=False
    )
    verification: Mapped["IdentityVerification | None"] = relationship(  # noqa: F821
        back_populates="session", uselist=False
    )
    member: Mapped["Member | None"] = relationship(  # noqa: F821
        back_populates="source_session", uselist=False
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(  # noqa: F821
        back_populates="session"
    )
