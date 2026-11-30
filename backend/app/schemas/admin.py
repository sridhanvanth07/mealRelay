import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.schemas.allocation import AllocationRead
from app.schemas.donation import DonationRead
from app.schemas.pickup import PickupEventRead, PickupRead
from app.schemas.provider import ProviderRead
from app.schemas.recipient import RecipientRead
from app.schemas.volunteer import VolunteerRead


class AdminDashboardSummary(BaseModel):
    total_donations: int
    delivered_meals: float
    active_donations: int
    pending_allocations: int
    pickups_in_progress: int
    completed_pickups: int
    expired_donations: int
    cancelled_donations: int
    registered_providers: int
    active_recipients: int
    available_volunteers: int


class DatePoint(BaseModel):
    date: date
    value: float


class CountPoint(BaseModel):
    date: date
    value: int


class NamedCount(BaseModel):
    status: str
    count: int


class ImpactAnalytics(BaseModel):
    start_date: date | None
    end_date: date | None
    delivered_meals: float
    completed_donations: int
    participating_providers: int
    recipient_organisations_served: int
    completed_volunteer_pickups: int
    donation_completion_rate: float
    allocation_acceptance_rate: float
    average_registration_to_acceptance_hours: float | None
    average_assignment_to_delivery_hours: float | None
    donations_over_time: list[CountPoint]
    delivered_meals_over_time: list[DatePoint]
    donation_status_distribution: list[NamedCount]
    allocation_outcomes: list[NamedCount]
    pickup_status_distribution: list[NamedCount]


class AnalyticsPage(BaseModel):
    items: list[dict[str, Any]]
    total: int
    limit: int
    offset: int


class AdminDonationRow(BaseModel):
    id: uuid.UUID
    provider_id: uuid.UUID
    provider_name: str
    food_name: str
    food_category: str
    quantity: float
    quantity_unit: str
    allocated_quantity: float
    delivered_quantity: float
    remaining_quantity: float
    created_at: datetime
    collection_deadline: datetime
    status: str


class AdminDonationDetail(BaseModel):
    donation: DonationRead
    provider: ProviderRead
    allocated_quantity: float
    delivered_quantity: float
    remaining_quantity: float
    allocations: list[AllocationRead]
    pickups: list[PickupRead]
    pickup_events: list[PickupEventRead]


class ProviderNetworkRow(BaseModel):
    provider: ProviderRead
    donation_count: int
    meals_listed: float
    meals_delivered: float


class RecipientNetworkRow(BaseModel):
    recipient: RecipientRead
    reserved_capacity: float
    allocations_received: int
    meals_delivered: float


class VolunteerNetworkRow(BaseModel):
    volunteer: VolunteerRead
    active_assignments: int
    completed_pickups: int
    reported_issues: int


class OperationalIssue(BaseModel):
    issue_type: str
    reference_id: uuid.UUID
    title: str
    detail: str
    occurred_at: datetime | None
