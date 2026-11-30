import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

VolunteerAvailability = Literal["available", "unavailable"]


class VolunteerFields(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    phone: str = Field(min_length=7, max_length=32)
    address: str = Field(min_length=4, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    max_pickup_distance_km: float = Field(gt=0, le=1000, allow_inf_nan=False)
    availability_status: VolunteerAvailability = "available"
    max_simultaneous_assignments: int = Field(default=1, ge=1, le=20)
    is_active: bool = True

    @field_validator("name", "email", "phone", "address")
    @classmethod
    def strip_fields(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

    @model_validator(mode="after")
    def coordinate_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together")
        return self


class VolunteerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, min_length=5, max_length=254)
    phone: str | None = Field(default=None, min_length=7, max_length=32)
    address: str | None = Field(default=None, min_length=4, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    max_pickup_distance_km: float | None = Field(default=None, gt=0, le=1000, allow_inf_nan=False)
    availability_status: VolunteerAvailability | None = None
    max_simultaneous_assignments: int | None = Field(default=None, ge=1, le=20)
    is_active: bool | None = None

    @field_validator("name", "email", "phone", "address")
    @classmethod
    def clean_fields(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if any(getattr(self, name) is None for name in self.model_fields_set if name not in {"latitude", "longitude"}):
            raise ValueError("Volunteer fields cannot be cleared")
        if ("latitude" in self.model_fields_set) != ("longitude" in self.model_fields_set):
            raise ValueError("Latitude and longitude must be updated together")
        return self


class VolunteerRead(VolunteerFields):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    demo_identity: bool
    created_at: datetime
    updated_at: datetime


class PickupClaim(BaseModel):
    allocation_id: uuid.UUID
    volunteer_id: uuid.UUID


class PickupStatusUpdate(BaseModel):
    status: Literal["at_pickup", "issue_reported", "assigned"]
    notes: str | None = Field(default=None, max_length=1000)


class VerificationCode(BaseModel):
    code: str = Field(min_length=4, max_length=32)
