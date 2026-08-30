"""本人確認（PF 経由）と、その結果として返った検証済み属性。"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_col, updated_at_col, uuid_pk
from app.models.enums import VerificationStatus


class IdentityVerification(Base):
    __tablename__ = "identity_verifications"

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("registration_sessions.id"), nullable=False, unique=True
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    # PF 側の検証 ID。callback の冪等性ガードに使う
    external_verification_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default=VerificationStatus.PENDING
    )
    subject_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    failure_reason_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at = created_at_col()
    updated_at = updated_at_col()

    session: Mapped["RegistrationSession"] = relationship(  # noqa: F821
        back_populates="verification"
    )
    attributes: Mapped[list["VerifiedAttribute"]] = relationship(
        back_populates="verification", cascade="all, delete-orphan"
    )


class VerifiedAttribute(Base):
    __tablename__ = "verified_attributes"

    id: Mapped[uuid.UUID] = uuid_pk()
    verification_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("identity_verifications.id"), nullable=False, index=True
    )
    attribute_code: Mapped[str] = mapped_column(String(40), nullable=False)
    # MVP では値を保持する。本番は保持期間・暗号化・必要性を再検討（CLAUDE.md §6）
    attribute_value: Mapped[str] = mapped_column(Text, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    verification: Mapped["IdentityVerification"] = relationship(
        back_populates="attributes"
    )
