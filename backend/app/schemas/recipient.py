import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

FoodCategory = Literal["cooked_meal", "rice_grains", "curry", "bakery", "produce", "other"]
AvailabilityStatus = Literal["accepting", "unavailable"]


class RecipientFields(BaseModel):
    organization_name: str = Field(min_length=2, max_length=160)
    contact_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    phone: str = Field(min_length=7, max_length=32)
    address: str = Field(min_length=5, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    accepted_food_categories: list[FoodCategory] = Field(min_length=1, max_length=6)
    max_receiving_capacity_meals: float = Field(gt=0, le=1000000, allow_inf_nan=False)
    max_pickup_distance_km: float = Field(gt=0, le=1000, allow_inf_nan=False)
    availability_status: AvailabilityStatus = "accepting"
    is_active: bool = True

    @field_validator("organization_name", "contact_name", "email", "phone", "address")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be blank")
        return cleaned

    @model_validator(mode="after")
    def validate_coordinates(self) -> "RecipientFields":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together")
        if len(set(self.accepted_food_categories)) != len(self.accepted_food_categories):
            raise ValueError("Accepted food categories must not contain duplicates")
        return self


class RecipientCreate(RecipientFields):
    pass


class RecipientUpdate(BaseModel):
    organization_name: str | None = Field(default=None, min_length=2, max_length=160)
    contact_name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, min_length=5, max_length=254)
    phone: str | None = Field(default=None, min_length=7, max_length=32)
    address: str | None = Field(default=None, min_length=5, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    accepted_food_categories: list[FoodCategory] | None = Field(default=None, min_length=1, max_length=6)
    max_receiving_capacity_meals: float | None = Field(default=None, gt=0, le=1000000, allow_inf_nan=False)
    max_pickup_distance_km: float | None = Field(default=None, gt=0, le=1000, allow_inf_nan=False)
    availability_status: AvailabilityStatus | None = None
    is_active: bool | None = None

    @field_validator("organization_name", "contact_name", "email", "phone", "address")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be blank")
        return cleaned

    @model_validator(mode="after")
    def validate_patch(self) -> "RecipientUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if any(getattr(self, field) is None for field in self.model_fields_set if field not in {"latitude", "longitude"}):
            raise ValueError("Recipient fields cannot be cleared")
        if ("latitude" in self.model_fields_set) != ("longitude" in self.model_fields_set):
            raise ValueError("Latitude and longitude must be updated together")
        if self.accepted_food_categories is not None and len(set(self.accepted_food_categories)) != len(self.accepted_food_categories):
            raise ValueError("Accepted food categories must not contain duplicates")
        return self


class RecipientRead(RecipientFields):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    demo_identity: bool
    created_at: datetime
    updated_at: datetime
