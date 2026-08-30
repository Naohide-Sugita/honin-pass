"""連携先企業（merchant）と、その店舗（store）。"""

import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_col, uuid_pk
from app.models.enums import MerchantStatus


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default=MerchantStatus.ACTIVE
    )
    created_at = created_at_col()

    stores: Mapped[list["Store"]] = relationship(
        back_populates="merchant", cascade="all, delete-orphan"
    )


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[uuid.UUID] = uuid_pk()
    merchant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("merchants.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    store_code: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at = created_at_col()

    merchant: Mapped["Merchant"] = relationship(back_populates="stores")
    sessions: Mapped[list["RegistrationSession"]] = relationship(  # noqa: F821
        back_populates="store"
    )
