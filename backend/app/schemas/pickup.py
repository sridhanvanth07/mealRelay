import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.donation import DonationRead
from app.schemas.volunteer import VolunteerRead

PickupStatus = Literal["assigned", "at_pickup", "food_collected", "delivered", "cancelled", "issue_reported"]


class RecipientSummary(BaseModel):
    id: uuid.UUID
    organization_name: str
    address: str
    latitude: float | None
    longitude: float | None


class PickupRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    allocation_id: uuid.UUID
    donation_id: uuid.UUID
    volunteer_id: uuid.UUID
    status: PickupStatus
    assigned_at: datetime
    collected_at: datetime | None
    delivered_at: datetime | None
    additional_notes: str | None
    donation: DonationRead
    volunteer: VolunteerRead
    recipient: RecipientSummary
    provider_name: str
    allocated_quantity: float
    journey_distance_km: float | None = None

    @model_validator(mode="before")
    @classmethod
    def build_related_fields(cls, value):
        if isinstance(value, dict):
            return value
        donation = value.donation
        recipient = value.allocation.recipient
        return {
            "id": value.id, "allocation_id": value.allocation_id, "donation_id": value.donation_id,
            "volunteer_id": value.volunteer_id, "status": value.status, "assigned_at": value.assigned_at,
            "collected_at": value.collected_at, "delivered_at": value.delivered_at,
            "additional_notes": value.additional_notes, "donation": donation, "volunteer": value.volunteer,
            "recipient": {"id": recipient.id, "organization_name": recipient.organization_name, "address": recipient.address,
                          "latitude": recipient.latitude, "longitude": recipient.longitude},
            "provider_name": donation.provider.organization_name,
            "allocated_quantity": value.allocation.allocated_quantity,
        }


class PickupEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    pickup_id: uuid.UUID
    event_type: str
    description: str
    created_at: datetime


class AvailablePickupRead(BaseModel):
    allocation_id: uuid.UUID
    donation_id: uuid.UUID
    allocated_quantity: float
    donation: DonationRead
    recipient: RecipientSummary
    provider_name: str
    distance_to_provider_km: float | None
    journey_distance_km: float | None = None


class PickupStakeholderRead(PickupRead):
    provider_handover_code: str | None = None
    recipient_handover_code: str | None = None
    provider_code_verified: bool = False
    recipient_code_verified: bool = False


class AvailablePickup(PickupRead):
    distance_to_provider_km: float | None = None


class PickupIssue(BaseModel):
    notes: str = Field(min_length=3, max_length=1000)
