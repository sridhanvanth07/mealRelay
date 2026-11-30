import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Pickup(Base):
    __tablename__ = "pickups"
    __table_args__ = (
        CheckConstraint("status IN ('assigned', 'at_pickup', 'food_collected', 'delivered', 'cancelled', 'issue_reported')", name="ck_pickups_status"),
        Index("ix_pickups_volunteer_status", "volunteer_id", "status"),
        Index("ix_pickups_status_assigned", "status", "assigned_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    allocation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("allocations.id", ondelete="CASCADE"), nullable=False, unique=True)
    donation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("donations.id", ondelete="CASCADE"), nullable=False)
    volunteer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("volunteers.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="assigned", server_default="assigned")
    code_nonce: Mapped[str] = mapped_column(String(36), nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    provider_code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    recipient_code_hash: Mapped[str | None] = mapped_column(String(64))
    pickup_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivery_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    additional_notes: Mapped[str | None] = mapped_column(Text)

    allocation: Mapped["Allocation"] = relationship()
    donation: Mapped["Donation"] = relationship()
    volunteer: Mapped["Volunteer"] = relationship(back_populates="pickups")
    events: Mapped[list["PickupEvent"]] = relationship(back_populates="pickup", cascade="all, delete-orphan", order_by="PickupEvent.created_at")


class PickupEvent(Base):
    __tablename__ = "pickup_events"
    __table_args__ = (Index("ix_pickup_events_pickup_created", "pickup_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pickup_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pickups.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    pickup: Mapped[Pickup] = relationship(back_populates="events")
