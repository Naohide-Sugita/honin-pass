"""連携先企業の会員データ。MVP では同一 PostgreSQL 内の 1 テーブルで表現する。

将来は MemberRepository を外部 CRM Adapter へ差し替える（CLAUDE.md §6）。
"""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_col, uuid_pk


class Member(Base):
    __tablename__ = "members"

    id: Mapped[uuid.UUID] = uuid_pk()
    merchant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("merchants.id"), nullable=False, index=True
    )
    # 同一セッションからの二重登録を防ぐ
    source_session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("registration_sessions.id"), nullable=False, unique=True
    )
    # 同意された属性だけが入る。未同意の属性は NULL のまま
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    identity_verified: Mapped[bool] = mapped_column(nullable=False, default=False)
    identity_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at = created_at_col()

    source_session: Mapped["RegistrationSession"] = relationship(  # noqa: F821
        back_populates="member"
    )
