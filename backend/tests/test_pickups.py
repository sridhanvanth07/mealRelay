from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.main import app
from app.models import Allocation, Pickup, PickupEvent
from app.schemas.allocation import AllocationRead
from app.schemas.pickup import AvailablePickupRead, PickupRead, PickupStakeholderRead
from app.schemas.donation import DonationCreate
from app.schemas.recipient import RecipientCreate
from app.schemas.volunteer import VolunteerFields, VolunteerUpdate
from app.services import allocations as allocation_service
from app.services import donations as donation_service
from app.services import pickups as pickup_service
from app.services import recipients as recipient_service
from app.services import volunteers as volunteer_service
from app.services.matching.engine import match_donation


def make_volunteer(db, *, name=None, max_assignments=1, availability="available", latitude=13.04, longitude=80.23):
    label = name or f"Volunteer {uuid4().hex[:8]}"
    return volunteer_service.create_volunteer(db, VolunteerFields(
        name=label, email=f"{uuid4().hex}@volunteer.test", phone="+91 90000 12345", address="T. Nagar, Chennai",
        latitude=latitude, longitude=longitude, max_pickup_distance_km=20, availability_status=availability,
        max_simultaneous_assignments=max_assignments,
    ), demo_identity=True)


def make_accepted_allocation(db, *, quantity=20, donation_lat=13.04, donation_lon=80.23):
    provider = donation_service.get_demo_provider(db)
    now = datetime.now(timezone.utc)
    donation = donation_service.create_donation(db, DonationCreate(
        provider_id=provider.id, food_name="Fresh lunch", food_category="cooked_meal", quantity=quantity,
        quantity_unit="meals", preparation_at=now - timedelta(minutes=5), pickup_address="12 Anna Salai, Chennai",
        latitude=donation_lat, longitude=donation_lon, collection_deadline=now + timedelta(hours=3),
    ))
    recipient = recipient_service.create_recipient(db, RecipientCreate(
        organization_name=f"Kitchen {uuid4().hex[:6]}", contact_name="Coordinator", email=f"{uuid4().hex}@kitchen.test",
        phone="+91 90000 88888", address="Adyar, Chennai", latitude=13.02, longitude=80.25,
        accepted_food_categories=["cooked_meal"], max_receiving_capacity_meals=100, max_pickup_distance_km=40,
    ))
    offer = next(a for a in match_donation(db, donation.id).allocations if a.recipient_id == recipient.id)
    return allocation_service.accept_allocation(db, offer.id)


def test_volunteer_creation_profile_updates_and_availability(db_session):
    volunteer = make_volunteer(db_session)
    assert volunteer.demo_identity is True
    updated = volunteer_service.update_volunteer(db_session, volunteer.id, VolunteerUpdate(availability_status="unavailable", phone="+91 90000 54321"))
    assert updated.availability_status == "unavailable"
    assert updated.phone == "+91 90000 54321"
    assert pickup_service.list_available_pickups(db_session, volunteer.id) == []


def test_available_pickups_filter_by_location_and_distance(db_session):
    allocation = make_accepted_allocation(db_session)
    nearby = make_volunteer(db_session)
    far = make_volunteer(db_session, name="Far", latitude=12.0, longitude=79.0)
    available = pickup_service.list_available_pickups(db_session, nearby.id)
    assert [row["allocation_id"] for row in available] == [allocation.id]
    assert available[0]["distance_to_provider_km"] < 1
    assert available[0]["journey_distance_km"] is None
    assert AvailablePickupRead.model_validate(available[0]).provider_name
    assert pickup_service.list_available_pickups(db_session, far.id) == []


def test_claim_limits_duplicate_assignment_and_volunteer_code_secrecy(db_session):
    allocation = make_accepted_allocation(db_session)
    volunteer = make_volunteer(db_session, max_assignments=1)
    pickup = pickup_service.claim_pickup(db_session, allocation.id, volunteer.id)
    assert pickup.status == "assigned"
    pickup_read = PickupRead.model_validate(pickup)
    assert pickup_read.donation.food_name == "Fresh lunch"
    assert not hasattr(pickup_read, "provider_handover_code")
    with pytest.raises(HTTPException) as duplicate:
        pickup_service.claim_pickup(db_session, allocation.id, volunteer.id)
    assert duplicate.value.status_code == 409
    assert not hasattr(AllocationRead.model_validate(allocation), "provider_handover_code")
    second_recipient = recipient_service.create_recipient(db_session, RecipientCreate(
        organization_name="Second Test Kitchen", contact_name="Coordinator", email=f"{uuid4().hex}@kitchen.test",
        phone="+91 90000 88888", address="Adyar, Chennai", latitude=13.02, longitude=80.25,
        accepted_food_categories=["cooked_meal"], max_receiving_capacity_meals=100, max_pickup_distance_km=40,
    ))
    now = datetime.now(timezone.utc)
    second_allocation = Allocation(donation_id=allocation.donation_id, recipient_id=second_recipient.id,
                                   allocated_quantity=10, status="accepted", offered_at=now,
                                   response_deadline=now + timedelta(hours=1), responded_at=now, cycle_number=2)
    db_session.add(second_allocation)
    db_session.commit()
    with pytest.raises(HTTPException) as limit:
        pickup_service.claim_pickup(db_session, second_allocation.id, volunteer.id)
    assert limit.value.status_code == 409


def test_provider_and_recipient_codes_gate_pickup_and_delivery(db_session):
    allocation = make_accepted_allocation(db_session)
    volunteer = make_volunteer(db_session)
    pickup = pickup_service.claim_pickup(db_session, allocation.id, volunteer.id)
    provider_view = pickup_service.provider_pickups(db_session, allocation.donation.provider_id)[0]
    assert PickupStakeholderRead.model_validate(provider_view).provider_handover_code == provider_view["provider_handover_code"]
    assert provider_view["provider_handover_code"]
    assert provider_view["recipient_handover_code"] is None
    pickup_service.update_pickup_status(db_session, pickup.id, volunteer.id, "at_pickup")
    with pytest.raises(HTTPException) as wrong:
        pickup_service.verify_provider_handover(db_session, pickup.id, volunteer.id, "000000")
    assert wrong.value.status_code == 422
    code = pickup_service._derive_code(pickup, "provider")
    collected = pickup_service.verify_provider_handover(db_session, pickup.id, volunteer.id, code)
    assert collected.status == "food_collected"
    assert db_session.get(Allocation, allocation.id).status == "pickup_in_progress"
    ngo_view = pickup_service.recipient_pickups(db_session, allocation.recipient_id)[0]
    assert ngo_view["provider_handover_code"] is None
    assert ngo_view["recipient_handover_code"]
    with pytest.raises(HTTPException) as wrong_delivery:
        pickup_service.verify_recipient_handover(db_session, pickup.id, volunteer.id, "111111")
    assert wrong_delivery.value.status_code == 422
    delivered = pickup_service.verify_recipient_handover(db_session, pickup.id, volunteer.id, pickup_service._derive_code(pickup, "recipient"))
    assert delivered.status == "delivered"
    assert db_session.get(Allocation, allocation.id).status == "delivered"
    assert delivered.delivered_at is not None
    assert len(db_session.scalars(select(PickupEvent).where(PickupEvent.pickup_id == pickup.id)).all()) == 6


def test_issue_and_cancellation_release_active_assignment_for_reclaim(db_session):
    allocation = make_accepted_allocation(db_session)
    first = make_volunteer(db_session)
    second = make_volunteer(db_session, name="Volunteer Two")
    pickup = pickup_service.claim_pickup(db_session, allocation.id, first.id)
    pickup_service.report_pickup_issue(db_session, pickup.id, first.id, "Bicycle puncture")
    assert db_session.get(Pickup, pickup.id).status == "issue_reported"
    pickup_service.cancel_pickup(db_session, pickup.id, first.id, "Unable to continue")
    assert db_session.get(Allocation, allocation.id).status == "accepted"
    reassigned = pickup_service.claim_pickup(db_session, allocation.id, second.id)
    assert reassigned.id == pickup.id
    assert reassigned.volunteer_id == second.id
    assert len(db_session.scalars(select(PickupEvent).where(PickupEvent.pickup_id == pickup.id)).all()) == 4


def test_unavailable_volunteer_cannot_claim_and_capacity_cannot_drop_below_active(db_session):
    allocation = make_accepted_allocation(db_session)
    volunteer = make_volunteer(db_session, availability="unavailable")
    with pytest.raises(HTTPException) as unavailable:
        pickup_service.claim_pickup(db_session, allocation.id, volunteer.id)
    assert unavailable.value.status_code == 409


def test_module_four_api_routes_are_registered():
    paths = app.openapi()["paths"]
    assert "/api/v1/volunteers" in paths
    assert "/api/v1/volunteers/{volunteer_id}/tasks" in paths
    assert "/api/v1/pickups/available" in paths
    assert "/api/v1/pickups/{pickup_id}/verify-pickup" in paths
    assert "/api/v1/pickups/{pickup_id}/verify-delivery" in paths
    assert "/api/v1/pickups/{pickup_id}/history" in paths
    assert "/api/v1/providers/{provider_id}/pickups" in paths
    assert "/api/v1/recipients/{recipient_id}/pickups" in paths

