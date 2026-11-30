import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text, Uuid, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.donation import Donation
    from app.models.recipient import Recipient


class Allocation(Base):
    __tablename__ = "allocations"
    __table_args__ = (
        UniqueConstraint("donation_id", "recipient_id", "cycle_number", name="uq_allocation_recipient_cycle"),
        CheckConstraint("allocated_quantity > 0", name="ck_allocation_quantity_positive"),
        CheckConstraint("cycle_number > 0", name="ck_allocation_cycle_positive"),
        CheckConstraint("status IN ('offered', 'accepted', 'rejected', 'expired', 'pickup_in_progress', 'delivered', 'cancelled')", name="ck_allocation_status"),
        Index("ix_allocations_donation_status", "donation_id", "status"),
        Index("ix_allocations_recipient_status", "recipient_id", "status"),
        Index("ix_allocations_expiry", "status", "response_deadline"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    donation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("donations.id", ondelete="CASCADE"), nullable=False)
    recipient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("recipients.id", ondelete="RESTRICT"), nullable=False)
    allocated_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="offered", server_default="offered")
    offered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    response_deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    additional_notes: Mapped[str | None] = mapped_column(Text)
    cycle_number: Mapped[int] = mapped_column(nullable=False)

    donation: Mapped["Donation"] = relationship(back_populates="allocations")
    recipient: Mapped["Recipient"] = relationship(back_populates="allocations")
