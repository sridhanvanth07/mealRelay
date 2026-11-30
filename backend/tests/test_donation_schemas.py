from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.donation import DonationCreate, DonationUpdate


def test_naive_local_timestamps_are_interpreted_as_india_time():
    payload = {
        "provider_id": "cd23e5e7-19f7-4c6a-8c8a-1826e4d01001",
        "food_name": "Fresh idli",
        "food_category": "cooked_meal",
        "quantity": 10,
        "quantity_unit": "meals",
        "preparation_at": "2026-12-01T10:00:00",
        "pickup_address": "Chennai, Tamil Nadu",
        "collection_deadline": "2026-12-01T14:00:00",
    }
    donation = DonationCreate(**payload)
    assert donation.preparation_at == datetime(2026, 12, 1, 4, 30, tzinfo=timezone.utc)


@pytest.mark.parametrize("quantity", [0, -1, 100001])
def test_quantity_must_be_positive_and_within_supported_limit(quantity):
    with pytest.raises(ValidationError):
        DonationUpdate(quantity=quantity)


def test_patch_rejects_empty_body_and_null_required_values():
    with pytest.raises(ValidationError):
        DonationUpdate()
    with pytest.raises(ValidationError):
        DonationUpdate(food_name=None)
