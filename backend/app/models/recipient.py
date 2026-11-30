import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, JSON, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.allocation import Allocation


class Recipient(Base):
    __tablename__ = "recipients"
    __table_args__ = (
        CheckConstraint("max_receiving_capacity_meals > 0", name="ck_recipients_capacity_positive"),
        CheckConstraint("max_pickup_distance_km > 0", name="ck_recipients_distance_positive"),
        CheckConstraint("availability_status IN ('accepting', 'unavailable')", name="ck_recipients_availability"),
        CheckConstraint("(latitude IS NULL AND longitude IS NULL) OR (latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)", name="ck_recipients_coordinates"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_name: Mapped[str] = mapped_column(String(160), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    accepted_food_categories: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    max_receiving_capacity_meals: Mapped[float] = mapped_column(Float, nullable=False)
    max_pickup_distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    availability_status: Mapped[str] = mapped_column(String(20), nullable=False, default="accepting", server_default="accepting")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    demo_identity: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    allocations: Mapped[list["Allocation"]] = relationship(back_populates="recipient")
