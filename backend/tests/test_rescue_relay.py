from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError

from app.models import Allocation, Donation, Recipient
from app.schemas.donation import DonationCreate
from app.schemas.allocation import AllocationRead
from app.schemas.recipient import RecipientCreate, RecipientUpdate
from app.services import allocations as allocation_service
from app.services import donations as donation_service
from app.services import recipients as recipient_service
from app.services.matching.engine import CAPACITY_RESERVED_STATUSES, _sync_donation_status, haversine_km, match_donation


def make_donation(db, quantity=100, *, category="cooked_meal", unit="meals", latitude=13.0418, longitude=80.2341):
    provider = donation_service.get_demo_provider(db)
    now = datetime.now(timezone.utc)
    return donation_service.create_donation(db, DonationCreate(
        provider_id=provider.id,
        food_name="Rice and sambar",
        food_category=category,
        quantity=quantity,
        quantity_unit=unit,
        preparation_at=now - timedelta(hours=1),
        pickup_address="12 Anna Salai, Chennai",
        latitude=latitude,
        longitude=longitude,
        collection_deadline=now + timedelta(hours=4),
    ))


def make_recipient(db, *, name=None, capacity=100, categories=None, latitude=13.0418, longitude=80.2341,
                   max_distance=25, availability="accepting", active=True):
    label = name or f"Kitchen {uuid4().hex[:8]}"
    return recipient_service.create_recipient(db, RecipientCreate(
        organization_name=label,
        contact_name="Demo Coordinator",
        email=f"{uuid4().hex}@mealrelay.local",
        phone="+91 90000 55555",
        address="Chennai, Tamil Nadu",
        latitude=latitude,
        longitude=longitude,
        accepted_food_categories=categories or ["cooked_meal"],
        max_receiving_capacity_meals=capacity,
        max_pickup_distance_km=max_distance,
        availability_status=availability,
        is_active=active,
    ))


def reserved_for(db, recipient_id):
    return float(db.scalar(select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).where(
        Allocation.recipient_id == recipient_id,
        Allocation.status.in_(CAPACITY_RESERVED_STATUSES),
    )) or 0)


def test_haversine_distance_is_symmetric_and_zero_at_same_point():
    assert haversine_km(13.0418, 80.2341, 13.0418, 80.2341) == 0
    forward = haversine_km(13.0418, 80.2341, 13.0588, 80.2750)
    reverse = haversine_km(13.0588, 80.2750, 13.0418, 80.2341)
    assert 0 < forward < 10
    assert forward == pytest.approx(reverse)


def test_matching_filters_category_availability_activity_distance_and_missing_location(db_session):
    donation = make_donation(db_session, quantity=20)
    make_recipient(db_session, categories=["bakery"])
    make_recipient(db_session, name="Unavailable", availability="unavailable")
    make_recipient(db_session, name="Inactive", active=False)
    make_recipient(db_session, name="Too far", latitude=13.5, longitude=80.8, max_distance=1)
    make_recipient(db_session, name="No location", latitude=None, longitude=None)

    result = match_donation(db_session, donation.id)
    assert result.allocations == []
    assert result.allocated_quantity == 0
    assert result.unallocated_quantity == 20
    assert result.donation_status == "available"


def test_batch_splitting_capacity_and_deterministic_nearest_ranking(db_session):
    donation = make_donation(db_session, quantity=100)
    nearest = make_recipient(db_session, name="Near 40", capacity=40, latitude=13.045)
    second = make_recipient(db_session, name="Next 60", capacity=60, latitude=13.06)
    make_recipient(db_session, name="Unused", capacity=50, latitude=13.07)

    result = match_donation(db_session, donation.id)
    assert result.donation_status == "matched"
    assert result.allocated_quantity == pytest.approx(100)
    assert result.unallocated_quantity == pytest.approx(0)
    assert sum(a.allocated_quantity for a in result.allocations) == pytest.approx(100)
    assert result.allocations[0].recipient_id == nearest.id
    assert {a.recipient_id for a in result.allocations} == {nearest.id, second.id}
    assert reserved_for(db_session, nearest.id) == pytest.approx(40)
    assert reserved_for(db_session, second.id) == pytest.approx(60)


def test_insufficient_capacity_leaves_donation_remainder_available(db_session):
    donation = make_donation(db_session, quantity=100)
    recipient = make_recipient(db_session, capacity=35)
    result = match_donation(db_session, donation.id)
    assert result.allocated_quantity == pytest.approx(35)
    assert result.unallocated_quantity == pytest.approx(65)
    assert result.donation_status == "partially_allocated"
    assert reserved_for(db_session, recipient.id) == pytest.approx(35)
    assert all(a.allocated_quantity > 0 for a in result.allocations)


def test_capacity_is_shared_across_donations_and_matching_is_idempotent(db_session):
    recipient = make_recipient(db_session, capacity=50)
    first = make_donation(db_session, quantity=40)
    second = make_donation(db_session, quantity=40)
    first_match = match_donation(db_session, first.id)
    repeated = match_donation(db_session, first.id)
    second_match = match_donation(db_session, second.id)
    assert len(first_match.allocations) == len(repeated.allocations) == 1
    assert db_session.query(Allocation).filter(Allocation.donation_id == first.id).count() == 1
    assert second_match.allocated_quantity == pytest.approx(10)
    assert second_match.unallocated_quantity == pytest.approx(30)
    assert reserved_for(db_session, recipient.id) <= 50


def test_acceptance_reserves_capacity_and_does_not_mark_donation_delivered(db_session):
    donation = make_donation(db_session, quantity=40)
    recipient = make_recipient(db_session, capacity=40)
    offer = match_donation(db_session, donation.id).allocations[0]
    accepted = allocation_service.accept_allocation(db_session, offer.id)
    db_session.refresh(donation)
    assert accepted.status == "accepted"
    assert reserved_for(db_session, recipient.id) == pytest.approx(40)
    assert donation.status == "accepted"
    with pytest.raises(HTTPException) as capacity_error:
        recipient_service.update_recipient(db_session, recipient.id, RecipientUpdate(max_receiving_capacity_meals=39))
    assert capacity_error.value.status_code == 409


def test_rejection_releases_capacity_and_offers_remainder_to_another_recipient(db_session):
    donation = make_donation(db_session, quantity=50)
    first = make_recipient(db_session, capacity=50)
    second = make_recipient(db_session, capacity=50)
    result = match_donation(db_session, donation.id)
    rejected_offer = result.allocations[0]
    other = second if rejected_offer.recipient_id == first.id else first

    rejected = allocation_service.reject_allocation(db_session, rejected_offer.id, reason="Kitchen is at capacity today")
    assert rejected.status == "rejected"
    assert rejected.additional_notes == "Rejection reason: Kitchen is at capacity today"
    assert AllocationRead.model_validate(rejected).donation.id == donation.id
    assert reserved_for(db_session, rejected_offer.recipient_id) == 0
    assert reserved_for(db_session, other.id) == pytest.approx(50)
    assert db_session.query(Allocation).filter(Allocation.donation_id == donation.id).count() == 2


def test_expiry_fallback_preserves_accepted_allocations_and_never_reoffers_in_cycle(db_session):
    donation = make_donation(db_session, quantity=100)
    a = make_recipient(db_session, name="Kitchen A", capacity=40, latitude=13.045)
    b = make_recipient(db_session, name="Kitchen B", capacity=60, latitude=13.06)
    c = make_recipient(db_session, name="Kitchen C", capacity=25, latitude=13.07)
    d = make_recipient(db_session, name="Kitchen D", capacity=50, latitude=13.08)
    result = match_donation(db_session, donation.id)
    by_recipient = {allocation.recipient_id: allocation for allocation in result.allocations}
    accepted = allocation_service.accept_allocation(db_session, by_recipient[b.id].id)
    expiring = db_session.get(Allocation, by_recipient[a.id].id)
    expiring.response_deadline = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.commit()

    processed = allocation_service.process_expired_offers(db_session)
    assert processed == {"expired_offers": 1, "replacement_offers": 2}
    db_session.refresh(donation)
    assert db_session.get(Allocation, accepted.id).status == "accepted"
    assert reserved_for(db_session, b.id) == pytest.approx(60)
    all_allocations = db_session.scalars(select(Allocation).where(Allocation.donation_id == donation.id)).all()
    assert len({a.recipient_id for a in all_allocations if a.cycle_number == result.matching_cycle}) == len(all_allocations)
    active_quantity = sum(a.allocated_quantity for a in all_allocations if a.status in {"offered", "accepted", "pickup_in_progress", "delivered"})
    assert active_quantity <= donation.quantity
    assert reserved_for(db_session, c.id) + reserved_for(db_session, d.id) == pytest.approx(40)
    assert donation.status == "matched"


def test_expired_offer_rejects_late_accept_and_runs_fallback(db_session):
    donation = make_donation(db_session, quantity=10)
    first = make_recipient(db_session, capacity=10)
    second = make_recipient(db_session, capacity=10)
    offer = match_donation(db_session, donation.id).allocations[0]
    now = datetime.now(timezone.utc) + timedelta(hours=1)
    with pytest.raises(HTTPException) as expired_error:
        allocation_service.accept_allocation(db_session, offer.id, now=now)
    assert expired_error.value.status_code == 409
    assert db_session.get(Allocation, offer.id).status == "expired"
    assert reserved_for(db_session, offer.recipient_id) == 0
    other_id = second.id if offer.recipient_id == first.id else first.id
    assert reserved_for(db_session, other_id) == pytest.approx(10)


def test_non_meal_donations_and_missing_coordinates_are_not_matched(db_session):
    make_recipient(db_session, capacity=100)
    by_weight = make_donation(db_session, quantity=10, unit="kg")
    with pytest.raises(HTTPException) as unit_error:
        match_donation(db_session, by_weight.id)
    assert unit_error.value.status_code == 422
    no_coordinates = make_donation(db_session, quantity=10, latitude=None, longitude=None)
    with pytest.raises(HTTPException) as location_error:
        match_donation(db_session, no_coordinates.id)
    assert location_error.value.status_code == 422


def test_unique_constraint_prevents_duplicate_recipient_in_a_cycle(db_session):
    donation = make_donation(db_session, quantity=10)
    recipient = make_recipient(db_session, capacity=20)
    offer = match_donation(db_session, donation.id).allocations[0]
    duplicate = Allocation(
        donation_id=donation.id,
        recipient_id=recipient.id,
        allocated_quantity=1,
        status="offered",
        offered_at=offer.offered_at,
        response_deadline=offer.response_deadline,
        cycle_number=offer.cycle_number,
    )
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_postgresql_matching_lock_queries_emit_for_update():
    donation_lock = str(select(Donation).with_for_update().compile(dialect=postgresql.dialect()))
    recipient_lock = str(select(Recipient).order_by(Recipient.id).with_for_update().compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in donation_lock
    assert "FOR UPDATE" in recipient_lock


def test_provider_cancellation_releases_offers_but_preserves_accepted_allocations(db_session):
    donation = make_donation(db_session, quantity=100)
    a = make_recipient(db_session, name="Kitchen A", capacity=40, latitude=13.045)
    b = make_recipient(db_session, name="Kitchen B", capacity=60, latitude=13.06)
    offers = match_donation(db_session, donation.id).allocations
    accepted = allocation_service.accept_allocation(db_session, next(a for a in offers if a.recipient_id == b.id).id)

    cancelled = donation_service.cancel_donation(db_session, donation.id)
    assert cancelled.status == "cancelled"
    assert db_session.get(Allocation, accepted.id).status == "accepted"
    assert reserved_for(db_session, b.id) == pytest.approx(60)
    assert reserved_for(db_session, a.id) == 0


def test_donation_is_delivered_only_after_delivery_status(db_session):
    donation = make_donation(db_session, quantity=10)
    make_recipient(db_session, capacity=10)
    offer = match_donation(db_session, donation.id).allocations[0]
    accepted = allocation_service.accept_allocation(db_session, offer.id)
    db_session.refresh(donation)
    assert donation.status == "accepted"
    allocation = db_session.get(Allocation, accepted.id)
    allocation.status = "delivered"
    _sync_donation_status(db_session, donation)
    assert donation.status == "delivered"
