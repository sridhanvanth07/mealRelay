from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
import os

from app.models import Allocation, Donation, Pickup, PickupEvent
from app.schemas.donation import DonationCreate
from app.schemas.recipient import RecipientCreate
from app.schemas.volunteer import VolunteerFields
from app.services import admin_analytics, allocations, donations, pickups, recipients, volunteers
from app.services.matching.engine import match_donation


def _run_persisted_workflow(db_session):
    now = datetime.now(timezone.utc)
    suffix = uuid4().hex[:10]

    # Provider registration: validated data is persisted as an available donation.
    provider = donations.get_demo_provider(db_session)
    donation = donations.create_donation(db_session, DonationCreate(
        provider_id=provider.id, food_name=f"E2E meal packs {suffix}", food_category="other", quantity=100,
        quantity_unit="meals", preparation_at=now - timedelta(minutes=30),
        pickup_address="Demo catering point, Coimbatore", latitude=11.0, longitude=76.95,
        collection_deadline=now + timedelta(hours=3), input_method="manual",
    ))
    donation_id = donation.id
    assert db_session.get(Donation, donation_id).status == "available"

    # Deterministic matching splits 100 meals across 40/35/25 capacities.
    kitchen_ids = []
    for index, capacity in enumerate((40, 35, 25, 30)):
        kitchen = recipients.create_recipient(db_session, RecipientCreate(
            organization_name=f"E2E kitchen {suffix} {index}", contact_name="Demo Coordinator",
            email=f"e2e-{suffix}-{index}@mealrelay.local", phone="+91 90000 22222",
            address=f"Test delivery point {index}, Coimbatore", latitude=11.001 + index * 0.0002,
            longitude=76.951 + index * 0.0002, accepted_food_categories=["other"],
            max_receiving_capacity_meals=capacity, max_pickup_distance_km=30,
        ))
        kitchen_ids.append(kitchen.id)
    match = match_donation(db_session, donation_id)
    initial_offers = match.allocations
    assert sum(item.allocated_quantity for item in initial_offers) == pytest.approx(100)
    assert sorted(item.allocated_quantity for item in initial_offers) == [25, 35, 40]
    assert len({item.recipient_id for item in initial_offers}) == 3
    for kitchen_id in kitchen_ids:
        assert all(item.recipient_id == kitchen_id for item in recipients.list_recipient_allocations(db_session, kitchen_id))

    # NGO decisions: accept two, reject one, and accept the fallback offer.
    accepted = [allocations.accept_allocation(db_session, offer.id) for offer in initial_offers[:2]]
    rejected = allocations.reject_allocation(db_session, initial_offers[2].id, reason="Demo capacity check")
    assert rejected.status == "rejected"
    assert rejected.additional_notes == "Rejection reason: Demo capacity check"
    fallback_offers = [offer for kitchen_id in kitchen_ids for offer in recipients.list_recipient_allocations(db_session, kitchen_id)
                       if offer.donation_id == donation_id and offer.status == "offered"]
    assert len(fallback_offers) == 1
    fallback = allocations.accept_allocation(db_session, fallback_offers[0].id)
    accepted.append(fallback)
    assert sum(item.allocated_quantity for item in accepted) == pytest.approx(100)
    assert sum(item.allocated_quantity for item in accepted if item.status == "accepted") == pytest.approx(100)
    for offer in accepted:
        reserved = db_session.scalar(select(Allocation.allocated_quantity).where(Allocation.id == offer.id))
        assert reserved == pytest.approx(offer.allocated_quantity)

    # Volunteer claims are bounded, unique, and return no handover-code fields.
    volunteer = volunteers.create_volunteer(db_session, VolunteerFields(
        name=f"E2E volunteer {suffix}", email=f"e2e-vol-{suffix}@mealrelay.local", phone="+91 90000 33333",
        address="Coimbatore", latitude=11.0, longitude=76.95, max_pickup_distance_km=15,
        availability_status="available", max_simultaneous_assignments=3,
    ), demo_identity=True)
    opportunities = pickups.list_available_pickups(db_session, volunteer.id)
    assert {row["allocation_id"] for row in opportunities} == {item.id for item in accepted}
    pickup_records = [pickups.claim_pickup(db_session, item.id, volunteer.id) for item in accepted]
    with pytest.raises(HTTPException) as duplicate:
        pickups.claim_pickup(db_session, accepted[0].id, volunteer.id)
    assert duplicate.value.status_code == 409
    assert not hasattr(pickup_records[0], "provider_handover_code")

    # Provider code gates collection; a separate NGO code gates completed delivery.
    for pickup in pickup_records:
        pickups.update_pickup_status(db_session, pickup.id, volunteer.id, "at_pickup")
        provider_view = next(row for row in pickups.provider_pickups(db_session, provider.id) if row["id"] == pickup.id)
        provider_code = provider_view["provider_handover_code"]
        assert provider_code and provider_view["recipient_handover_code"] is None
        invalid_provider_code = "000000" if provider_code != "000000" else "000001"
        with pytest.raises(HTTPException) as wrong_pickup:
            pickups.verify_provider_handover(db_session, pickup.id, volunteer.id, invalid_provider_code)
        assert wrong_pickup.value.status_code == 422
        assert any(event.event_type == "verification_failed" for event in pickups.pickup_history(db_session, pickup.id))
        collected = pickups.verify_provider_handover(db_session, pickup.id, volunteer.id, provider_code)
        assert collected.status == "food_collected"
        assert db_session.get(Allocation, pickup.allocation_id).status == "pickup_in_progress"
        recipient_view = next(row for row in pickups.recipient_pickups(db_session, pickup.allocation.recipient_id) if row["id"] == pickup.id)
        assert recipient_view["provider_handover_code"] is None
        recipient_code = recipient_view["recipient_handover_code"]
        assert recipient_code
        invalid_recipient_code = "000000" if recipient_code != "000000" else "000001"
        with pytest.raises(HTTPException) as wrong_delivery:
            pickups.verify_recipient_handover(db_session, pickup.id, volunteer.id, invalid_recipient_code)
        assert wrong_delivery.value.status_code == 422
        delivered = pickups.verify_recipient_handover(db_session, pickup.id, volunteer.id, recipient_code)
        assert delivered.status == "delivered"
        assert db_session.get(Allocation, pickup.allocation_id).status == "delivered"

    # Persisted allocation rows, events, donation lifecycle, and admin totals agree.
    db_session.refresh(donation)
    assert donation.status == "delivered"
    persisted_allocations = db_session.scalars(select(Allocation).where(Allocation.donation_id == donation_id)).all()
    assert sum(item.allocated_quantity for item in persisted_allocations if item.status == "delivered") == pytest.approx(100)
    assert sum(item.allocated_quantity for item in persisted_allocations if item.status in {"offered", "accepted", "pickup_in_progress", "delivered"}) == pytest.approx(100)
    assert len(db_session.scalars(select(Pickup).where(Pickup.donation_id == donation_id, Pickup.status == "delivered")).all()) == 3
    assert admin_analytics.impact_analytics(db_session)["delivered_meals"] == pytest.approx(100)
    assert admin_analytics.dashboard_summary(db_session)["delivered_meals"] == pytest.approx(100)
    detail = admin_analytics.donation_detail(db_session, donation_id)
    assert detail["delivered_quantity"] == pytest.approx(100)
    assert len(detail["pickup_events"]) >= 12


def test_persisted_service_workflow_from_provider_donation_to_admin_impact(db_session):
    _run_persisted_workflow(db_session)


@pytest.fixture
def postgres_test_session():
    database_url = os.getenv("MEALRELAY_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set MEALRELAY_TEST_DATABASE_URL to run the isolated PostgreSQL workflow")
    parsed = make_url(database_url)
    if parsed.get_backend_name() != "postgresql" or not (parsed.database or "").startswith("mealrelay_test_"):
        pytest.fail("PostgreSQL integration tests require a database named mealrelay_test_<unique-suffix>; no destructive operations were run")
    engine = create_engine(database_url, pool_pre_ping=True, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as connection:
            current_revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
            assert current_revision == "20261202_0005", "Run alembic upgrade head against the dedicated test database first"
        factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        with factory() as session:
            yield session
    finally:
        engine.dispose()


@pytest.mark.postgresql
def test_postgresql_complete_rescue_workflow(postgres_test_session):
    _run_persisted_workflow(postgres_test_session)
