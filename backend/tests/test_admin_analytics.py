from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from app.models import Allocation, Pickup, PickupEvent
from app.schemas.admin import AdminDashboardSummary, AdminDonationDetail, AdminDonationRow, ImpactAnalytics
from app.schemas.donation import DonationCreate
from app.schemas.recipient import RecipientCreate
from app.schemas.volunteer import VolunteerFields
from app.services import admin_analytics
from app.services import donations as donation_service
from app.services import recipients as recipient_service
from app.services import volunteers as volunteer_service


def make_delivered_donation(db, *, meal_split=(20, 30)):
    provider = donation_service.get_demo_provider(db)
    now = datetime.now(timezone.utc)
    donation = donation_service.create_donation(db, DonationCreate(
        provider_id=provider.id, food_name="Lunch packs", food_category="cooked_meal", quantity=sum(meal_split),
        quantity_unit="meals", preparation_at=now - timedelta(hours=2), pickup_address="Anna Salai, Chennai",
        latitude=13.04, longitude=80.23, collection_deadline=now + timedelta(hours=2),
    ))
    recipient_ids = []
    for index in range(len(meal_split)):
        recipient = recipient_service.create_recipient(db, RecipientCreate(
            organization_name=f"Impact kitchen {uuid4().hex[:6]}", contact_name="Coordinator", email=f"{uuid4().hex}@impact.test",
            phone="+91 90000 88888", address="Chennai, Tamil Nadu", latitude=13.05, longitude=80.24,
            accepted_food_categories=["cooked_meal"], max_receiving_capacity_meals=100, max_pickup_distance_km=20,
        ))
        recipient_ids.append(recipient.id)
    volunteer = volunteer_service.create_volunteer(db, VolunteerFields(
        name="Impact Volunteer", email=f"{uuid4().hex}@impact.test", phone="+91 90000 10000", address="Chennai",
        latitude=13.04, longitude=80.23, max_pickup_distance_km=20, max_simultaneous_assignments=2,
    ))
    for index, (recipient_id, quantity) in enumerate(zip(recipient_ids, meal_split, strict=True)):
        accepted_at = now - timedelta(hours=1)
        allocation = Allocation(donation_id=donation.id, recipient_id=recipient_id, allocated_quantity=quantity,
                                status="delivered", offered_at=now - timedelta(hours=2), responded_at=now,
                                accepted_at=accepted_at, response_deadline=now - timedelta(hours=1), cycle_number=index + 1)
        db.add(allocation)
        db.flush()
        pickup = Pickup(allocation_id=allocation.id, donation_id=donation.id, volunteer_id=volunteer.id,
                        status="delivered", code_nonce=str(uuid4()), provider_code_hash="stored-digest",
                        assigned_at=now - timedelta(hours=3), collected_at=now - timedelta(minutes=30), delivered_at=now,
                        pickup_verified_at=now - timedelta(minutes=30), delivery_verified_at=now)
        db.add(pickup)
    donation.status = "delivered"
    db.commit()
    return donation


def test_delivered_meals_and_split_allocations_are_counted_once(db_session):
    donation = make_delivered_donation(db_session)
    today = date.today()
    impact = admin_analytics.impact_analytics(db_session, today, today)
    summary = admin_analytics.dashboard_summary(db_session)
    ImpactAnalytics.model_validate(impact)
    AdminDashboardSummary.model_validate(summary)
    assert impact["delivered_meals"] == 50
    assert impact["completed_donations"] == 1
    assert impact["participating_providers"] == 1
    assert impact["recipient_organisations_served"] == 2
    assert impact["completed_volunteer_pickups"] == 2
    assert impact["donation_completion_rate"] == 100
    assert impact["average_registration_to_acceptance_hours"] is not None
    assert impact["average_assignment_to_delivery_hours"] == 3
    assert summary["delivered_meals"] == 50
    page = admin_analytics.list_donations(db_session)
    assert page["total"] == 1
    row = page["items"][0]
    assert row["id"] == donation.id
    assert row["allocated_quantity"] == row["delivered_quantity"] == 50
    assert row["remaining_quantity"] == 0
    AdminDonationRow.model_validate(row)
    AdminDonationDetail.model_validate(admin_analytics.donation_detail(db_session, donation.id))


def test_date_filtering_and_empty_database_metrics(db_session):
    make_delivered_donation(db_session)
    yesterday = date.today() - timedelta(days=1)
    filtered = admin_analytics.impact_analytics(db_session, yesterday, yesterday)
    assert filtered["delivered_meals"] == 0
    assert filtered["completed_donations"] == 0


def test_summary_and_impact_are_safe_for_an_empty_database(db_session):
    summary = admin_analytics.dashboard_summary(db_session)
    impact = admin_analytics.impact_analytics(db_session)
    assert summary["total_donations"] == 0
    assert summary["delivered_meals"] == 0
    assert impact["donation_completion_rate"] == 0
    assert impact["allocation_acceptance_rate"] == 0
    assert impact["average_registration_to_acceptance_hours"] is None
    assert admin_analytics.list_donations(db_session)["items"] == []


def test_matching_attempt_without_offers_is_visible_as_an_operational_issue(db_session):
    provider = donation_service.get_demo_provider(db_session)
    now = datetime.now(timezone.utc)
    donation = donation_service.create_donation(db_session, DonationCreate(
        provider_id=provider.id, food_name="Unmatched meal", food_category="cooked_meal", quantity=12,
        quantity_unit="meals", preparation_at=now - timedelta(minutes=10), pickup_address="Chennai, Tamil Nadu",
        latitude=13.04, longitude=80.23, collection_deadline=now + timedelta(hours=1),
    ))
    donation.last_match_attempt_at = now
    donation.allocation_cycle = 0
    db_session.commit()
    issues = admin_analytics.operational_issues(db_session)
    assert any(issue["reference_id"] == donation.id and issue["issue_type"] == "no_offers_after_match" for issue in issues)


def test_admin_donation_pagination_and_filters(db_session):
    delivered = make_delivered_donation(db_session)
    provider = donation_service.get_demo_provider(db_session)
    now = datetime.now(timezone.utc)
    other = donation_service.create_donation(db_session, DonationCreate(
        provider_id=provider.id, food_name="Bread boxes", food_category="bakery", quantity=8,
        quantity_unit="boxes", preparation_at=now - timedelta(minutes=5), pickup_address="T. Nagar, Chennai",
        latitude=13.04, longitude=80.23, collection_deadline=now + timedelta(hours=1),
    ))
    first_page = admin_analytics.list_donations(db_session, limit=1, offset=0)
    next_page = admin_analytics.list_donations(db_session, limit=1, offset=1)
    assert first_page["total"] == 2 and len(first_page["items"]) == 1
    assert next_page["total"] == 2 and len(next_page["items"]) == 1
    filtered = admin_analytics.list_donations(db_session, category="bakery", status="available", search="Bread")
    assert filtered["total"] == 1
    assert filtered["items"][0]["id"] == other.id
    delivered_only = admin_analytics.list_donations(db_session, status="delivered")
    assert delivered_only["total"] == 1
    assert delivered_only["items"][0]["id"] == delivered.id


def test_admin_analytics_routes_are_read_only():
    from app.main import app
    paths = app.openapi()["paths"]
    assert "/api/v1/admin/dashboard/summary" in paths
    assert "/api/v1/admin/analytics/impact" in paths
    assert "/api/v1/admin/donations" in paths
    assert "/api/v1/admin/donations/{donation_id}" in paths
    assert "/api/v1/admin/operations/issues" in paths
    assert set(paths["/api/v1/admin/donations/{donation_id}"].keys()) == {"get"}
