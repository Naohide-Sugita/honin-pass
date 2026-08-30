"""同意。同意時点の目的・提供先は snapshot として保存する（CLAUDE.md §6）。"""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, uuid_pk


class Consent(Base):
    __tablename__ = "consents"

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("registration_sessions.id"), nullable=False, unique=True
    )
    accepted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    consented_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # 後からマスタが変わっても「何に同意したか」を保持するための控え
    purpose_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    recipient_snapshot: Mapped[str] = mapped_column(String(255), nullable=False)

    session: Mapped["RegistrationSession"] = relationship(  # noqa: F821
        back_populates="consent"
    )
    attributes: Mapped[list["ConsentAttribute"]] = relationship(
        back_populates="consent", cascade="all, delete-orphan"
    )


class ConsentAttribute(Base):
    __tablename__ = "consent_attributes"

    id: Mapped[uuid.UUID] = uuid_pk()
    consent_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("consents.id"), nullable=False, index=True
    )
    # name / birth_date / address / age_over_20
    attribute_code: Mapped[str] = mapped_column(String(40), nullable=False)

    consent: Mapped["Consent"] = relationship(back_populates="attributes")
