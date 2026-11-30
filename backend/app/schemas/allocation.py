import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.schemas.donation import DonationRead, DonationStatus

AllocationStatus = Literal["offered", "accepted", "rejected", "expired", "pickup_in_progress", "delivered", "cancelled"]


class RecipientSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    organization_name: str
    address: str
    latitude: float | None
    longitude: float | None


class AllocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    donation_id: uuid.UUID
    recipient_id: uuid.UUID
    allocated_quantity: float
    status: AllocationStatus
    offered_at: datetime
    response_deadline: datetime
    responded_at: datetime | None
    accepted_at: datetime | None
    additional_notes: str | None
    cycle_number: int
    donation: DonationRead
    recipient: RecipientSummary | None = None

    @field_serializer("offered_at", "response_deadline", "responded_at", "accepted_at")
    def serialize_dt(self, dt: datetime | None) -> str | None:
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat()


class AllocationRejection(BaseModel):
    reason: str | None = Field(default=None, max_length=500)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class MatchResponse(BaseModel):
    donation_id: uuid.UUID
    donation_status: DonationStatus
    matching_cycle: int
    allocated_quantity: float
    unallocated_quantity: float
    allocations: list[AllocationRead]


class ExpiryProcessResponse(BaseModel):
    expired_offers: int
    replacement_offers: int
