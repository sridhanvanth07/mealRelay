import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.provider import Provider


class Donation(Base):
    __tablename__ = "donations"
    __table_args__ = (
        Index("ix_donations_provider_created", "provider_id", "created_at"),
        CheckConstraint("status IN ('available', 'matched', 'partially_allocated', 'accepted', 'pickup_in_progress', 'delivered', 'cancelled')", name="ck_donations_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("providers.id", ondelete="CASCADE"), nullable=False)
    food_name: Mapped[str] = mapped_column(String(160), nullable=False)
    food_category: Mapped[str] = mapped_column(String(40), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    quantity_unit: Mapped[str] = mapped_column(String(32), nullable=False)
    preparation_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_address: Mapped[str] = mapped_column(String(500), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    collection_deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    additional_notes: Mapped[str | None] = mapped_column(Text)
    input_method: Mapped[str] = mapped_column(String(12), nullable=False)
    language_code: Mapped[str | None] = mapped_column(String(8))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="available", server_default="available")
    allocation_cycle: Mapped[int] = mapped_column(default=0, nullable=False, server_default="0")
    last_match_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    provider: Mapped["Provider"] = relationship(back_populates="donations")
    allocations: Mapped[list["Allocation"]] = relationship(back_populates="donation", cascade="all, delete-orphan")
