from datetime import datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.main import app
from app.schemas.donation import DonationCreate, DonationUpdate
from app.services import donations


def valid_payload(provider_id: UUID) -> dict:
    now = datetime.now(ZoneInfo("Asia/Kolkata")).replace(second=0, microsecond=0)
    return {
        "provider_id": provider_id,
        "food_name": "Rice and sambar",
        "food_category": "cooked_meal",
        "quantity": 40,
        "quantity_unit": "meals",
        "preparation_at": now - timedelta(hours=1),
        "pickup_address": "12 Anna Salai, Teynampet, Chennai",
        "collection_deadline": now + timedelta(hours=3),
        "additional_notes": "Packed in food-safe containers",
        "input_method": "voice",
        "language_code": "en-IN",
    }


def test_demo_provider_and_empty_donation_list(db_session):
    provider = donations.get_demo_provider(db_session)
    assert provider.demo_identity is True
    assert provider.organization_name == "Green Leaf Kitchen"
    assert donations.list_provider_donations(db_session, provider.id) == []


def test_create_and_retrieve_donation(db_session):
    provider = donations.get_demo_provider(db_session)
    created = donations.create_donation(db_session, DonationCreate(**valid_payload(provider.id)))
    fetched = donations.get_donation(db_session, created.id)
    assert fetched.food_name == "Rice and sambar"
    assert fetched.status == "available"
    assert fetched.input_method == "voice"
    assert len(donations.list_provider_donations(db_session, provider.id)) == 1


def test_edit_and_cancel_available_donation(db_session):
    provider = donations.get_demo_provider(db_session)
    created = donations.create_donation(db_session, DonationCreate(**valid_payload(provider.id)))
    edited = donations.update_donation(db_session, created.id, DonationUpdate(quantity=32, additional_notes=None))
    assert edited.quantity == 32
    assert edited.additional_notes is None

    cancelled = donations.cancel_donation(db_session, created.id)
    assert cancelled.status == "cancelled"
    with pytest.raises(HTTPException) as edit_error:
        donations.update_donation(db_session, created.id, DonationUpdate(quantity=10))
    assert edit_error.value.status_code == 409
    with pytest.raises(HTTPException) as cancel_error:
        donations.cancel_donation(db_session, created.id)
    assert cancel_error.value.status_code == 409


def test_validation_and_not_found_errors(db_session):
    provider = donations.get_demo_provider(db_session)
    invalid = valid_payload(provider.id)
    invalid["quantity"] = 0
    with pytest.raises(ValidationError):
        DonationCreate(**invalid)

    invalid_window = valid_payload(provider.id)
    invalid_window["collection_deadline"] = invalid_window["preparation_at"]
    with pytest.raises(ValidationError):
        DonationCreate(**invalid_window)

    expired = valid_payload(provider.id)
    expired["preparation_at"] = datetime.now(ZoneInfo("Asia/Kolkata")) - timedelta(hours=5)
    expired["collection_deadline"] = datetime.now(ZoneInfo("Asia/Kolkata")) - timedelta(hours=1)
    with pytest.raises(HTTPException) as deadline_error:
        donations.create_donation(db_session, DonationCreate(**expired))
    assert deadline_error.value.status_code == 422

    with pytest.raises(HTTPException) as missing_donation:
        donations.get_donation(db_session, UUID("00000000-0000-0000-0000-000000000001"))
    assert missing_donation.value.status_code == 404

    other_provider = UUID("00000000-0000-0000-0000-000000000001")
    with pytest.raises(HTTPException) as missing_provider:
        donations.create_donation(db_session, DonationCreate(**valid_payload(other_provider)))
    assert missing_provider.value.status_code == 404


def test_api_contract_routes_are_registered():
    paths = app.openapi()["paths"]
    assert "/api/v1/providers/demo" in paths
    assert "/api/v1/providers/{provider_id}/donations" in paths
    assert "/api/v1/donations" in paths
    assert {"get", "patch"}.issubset(paths["/api/v1/donations/{donation_id}"].keys())
    assert "post" in paths["/api/v1/donations/{donation_id}/cancel"]
    assert "get" in paths["/api/v1/recipients"]
    assert "post" in paths["/api/v1/donations/{donation_id}/match"]
    assert "get" in paths["/api/v1/donations/{donation_id}/allocations"]
    assert "post" in paths["/api/v1/allocations/{allocation_id}/accept"]
    assert "post" in paths["/api/v1/allocations/{allocation_id}/reject"]
