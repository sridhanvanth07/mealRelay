import uuid
from datetime import datetime, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

InputMethod = Literal["voice", "manual"]
LanguageCode = Literal["ta-IN", "en-IN", "hi-IN"]
DonationStatus = Literal["available", "matched", "partially_allocated", "accepted", "pickup_in_progress", "delivered", "cancelled"]
_IST = ZoneInfo("Asia/Kolkata")


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=_IST)
    return value.astimezone(timezone.utc)


class DonationFields(BaseModel):
    food_name: str = Field(min_length=2, max_length=160)
    food_category: Literal["cooked_meal", "rice_grains", "curry", "bakery", "produce", "other"]
    quantity: float = Field(gt=0, le=100000, allow_inf_nan=False)
    quantity_unit: Literal["meals", "kg", "litres", "packs", "boxes", "items"]
    preparation_at: datetime
    pickup_address: str = Field(min_length=5, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    collection_deadline: datetime
    additional_notes: str | None = Field(default=None, max_length=2000)

    @field_validator("food_name", "pickup_address")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be blank")
        return cleaned

    @field_validator("preparation_at", "collection_deadline")
    @classmethod
    def normalize_datetime(cls, value: datetime) -> datetime:
        return as_utc(value)

    @model_validator(mode="after")
    def validate_coordinates(self) -> "DonationFields":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together")
        return self


class DonationCreate(DonationFields):
    provider_id: uuid.UUID
    input_method: InputMethod = "manual"
    language_code: LanguageCode | None = None

    @model_validator(mode="after")
    def validate_collection_window(self) -> "DonationCreate":
        if self.collection_deadline <= self.preparation_at:
            raise ValueError("Collection deadline must be after preparation time")
        if self.input_method == "voice" and self.language_code is None:
            raise ValueError("Language code is required for voice donations")
        if self.input_method == "manual" and self.language_code is not None:
            raise ValueError("Language code is only used for voice donations")
        return self


class DonationUpdate(BaseModel):
    food_name: str | None = Field(default=None, min_length=2, max_length=160)
    food_category: Literal["cooked_meal", "rice_grains", "curry", "bakery", "produce", "other"] | None = None
    quantity: float | None = Field(default=None, gt=0, le=100000, allow_inf_nan=False)
    quantity_unit: Literal["meals", "kg", "litres", "packs", "boxes", "items"] | None = None
    preparation_at: datetime | None = None
    pickup_address: str | None = Field(default=None, min_length=5, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    collection_deadline: datetime | None = None
    additional_notes: str | None = Field(default=None, max_length=2000)

    @field_validator("preparation_at", "collection_deadline")
    @classmethod
    def normalize_datetime(cls, value: datetime | None) -> datetime | None:
        return as_utc(value) if value is not None else None

    @field_validator("food_name", "pickup_address")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be blank")
        return cleaned

    @model_validator(mode="after")
    def has_fields(self) -> "DonationUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        nullable = {"latitude", "longitude", "additional_notes"}
        if any(getattr(self, field) is None for field in self.model_fields_set - nullable):
            raise ValueError("Required donation fields cannot be cleared")
        if ("latitude" in self.model_fields_set) != ("longitude" in self.model_fields_set):
            raise ValueError("Latitude and longitude must be updated together")
        return self


class DonationRead(DonationFields):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider_id: uuid.UUID
    input_method: InputMethod
    language_code: LanguageCode | None
    status: DonationStatus
    allocation_cycle: int
    last_match_attempt_at: datetime | None
    created_at: datetime
    updated_at: datetime
