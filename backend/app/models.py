from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Sequence, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.database import Base

JsonType = JSON().with_variant(JSONB, "postgresql")


class Customer(Base):
    __tablename__ = "customer"

    customer_id: Mapped[int] = mapped_column(
        Integer,
        Sequence("customer_id_seq", start=10000, minvalue=10000, maxvalue=99999),
        primary_key=True,
    )
    customer_name: Mapped[str] = mapped_column(Text, nullable=False)
    customer_details: Mapped[dict] = mapped_column(JsonType, nullable=False)
    requests: Mapped[list["ServiceRequest"]] = relationship(back_populates="customer")


class ServiceRequest(Base):
    __tablename__ = "request"
    __table_args__ = (Index("ix_request_customer_id", "customer_id"),)

    request_id: Mapped[int] = mapped_column(
        Integer,
        Sequence("request_id_seq", start=10000, minvalue=10000, maxvalue=99999),
        primary_key=True,
    )
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customer.customer_id"), nullable=False
    )
    request_details: Mapped[dict] = mapped_column(JsonType, nullable=False)
    customer: Mapped[Customer] = relationship(back_populates="requests")


class AdminUser(Base):
    __tablename__ = "admin_user"

    email: Mapped[str] = mapped_column(Text, primary_key=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
