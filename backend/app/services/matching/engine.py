import math
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Allocation, Donation, Recipient
from app.schemas.allocation import AllocationRead, MatchResponse

EARTH_RADIUS_KM = 6371.0088
CAPACITY_RESERVED_STATUSES = ("offered", "accepted", "pickup_in_progress")
DONATION_COMMITTED_STATUSES = ("offered", "accepted", "pickup_in_progress", "delivered")
EPSILON = 1e-8


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def haversine_km(latitude_a: float, longitude_a: float, latitude_b: float, longitude_b: float) -> float:
    """Great-circle surface distance between two latitude/longitude points."""
    lat_a, lat_b = math.radians(latitude_a), math.radians(latitude_b)
    delta_lat = math.radians(latitude_b - latitude_a)
    delta_lon = math.radians(longitude_b - longitude_a)
    hav = math.sin(delta_lat / 2) ** 2 + math.cos(lat_a) * math.cos(lat_b) * math.sin(delta_lon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(hav)))


def _remaining_donation(db: Session, donation: Donation) -> float:
    committed = db.scalar(
        select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).where(
            Allocation.donation_id == donation.id,
            Allocation.status.in_(DONATION_COMMITTED_STATUSES),
        )
    ) or 0
    return max(0.0, float(donation.quantity) - float(committed))


def _sync_donation_status(db: Session, donation: Donation) -> None:
    if donation.status == "cancelled":
        return
    db.flush()
    allocations = list(db.scalars(select(Allocation).where(Allocation.donation_id == donation.id)).all())
    quantity = float(donation.quantity)
    delivered = sum(a.allocated_quantity for a in allocations if a.status == "delivered")
    pickup = sum(a.allocated_quantity for a in allocations if a.status == "pickup_in_progress")
    accepted = sum(a.allocated_quantity for a in allocations if a.status in {"accepted", "pickup_in_progress", "delivered"})
    committed = sum(a.allocated_quantity for a in allocations if a.status in DONATION_COMMITTED_STATUSES)
    if delivered >= quantity - EPSILON:
        donation.status = "delivered"
    elif pickup > EPSILON:
        donation.status = "pickup_in_progress"
    elif accepted >= quantity - EPSILON:
        donation.status = "accepted"
    elif committed >= quantity - EPSILON:
        donation.status = "matched"
    elif committed > EPSILON:
        donation.status = "partially_allocated"
    else:
        donation.status = "available"


def _locked_recipients(db: Session) -> list[Recipient]:
    # Lock in UUID order. This serializes capacity calculations across simultaneous donation matches.
    return list(db.scalars(select(Recipient).order_by(Recipient.id).with_for_update()).all())


def _offer_for_remaining(db: Session, donation: Donation, cycle: int, now: datetime) -> list[Allocation]:
    remaining = _remaining_donation(db, donation)
    if donation.status in {"cancelled", "delivered"} or remaining <= EPSILON or _utc(donation.collection_deadline) <= _utc(now):
        return []
    if donation.quantity_unit != "meals":
        return []
    if donation.latitude is None or donation.longitude is None:
        return []

    recipients = _locked_recipients(db)
    already_offered = set(db.scalars(select(Allocation.recipient_id).where(
        Allocation.donation_id == donation.id,
        Allocation.cycle_number == cycle,
    )).all())
    reserved_rows = db.execute(
        select(Allocation.recipient_id, func.sum(Allocation.allocated_quantity))
        .where(Allocation.status.in_(CAPACITY_RESERVED_STATUSES))
        .group_by(Allocation.recipient_id)
    ).all()
    reserved = {recipient_id: float(total) for recipient_id, total in reserved_rows}

    ranked: list[tuple[float, float, float, str, Recipient, float]] = []
    category = donation.food_category
    for recipient in recipients:
        if recipient.id in already_offered or not recipient.is_active or recipient.availability_status != "accepting":
            continue
        if category not in (recipient.accepted_food_categories or []):
            continue
        if recipient.latitude is None or recipient.longitude is None:
            continue
        distance = haversine_km(donation.latitude, donation.longitude, recipient.latitude, recipient.longitude)
        if distance > recipient.max_pickup_distance_km:
            continue
        capacity = max(0.0, float(recipient.max_receiving_capacity_meals) - reserved.get(recipient.id, 0.0))
        if capacity <= EPSILON:
            continue
        # Sort by distance, then avoid excess capacity, then prefer more useful capacity, then stable UUID.
        overfit = max(0.0, capacity - remaining)
        useful_capacity = min(capacity, remaining)
        ranked.append((distance, overfit, -useful_capacity, str(recipient.id), recipient, capacity))
    ranked.sort(key=lambda entry: entry[:4])

    response_minutes = get_settings().allocation_acceptance_timeout_minutes
    response_deadline = min(_utc(donation.collection_deadline), _utc(now) + timedelta(minutes=response_minutes))
    offers: list[Allocation] = []
    for _, _, _, _, recipient, capacity in ranked:
        amount = min(remaining, capacity)
        if amount <= EPSILON:
            continue
        offer = Allocation(
            donation_id=donation.id,
            recipient_id=recipient.id,
            allocated_quantity=amount,
            status="offered",
            offered_at=now,
            response_deadline=response_deadline,
            cycle_number=cycle,
        )
        db.add(offer)
        offers.append(offer)
        remaining -= amount
        if remaining <= EPSILON:
            break
    db.flush()
    return offers


def _cycle_allocations(db: Session, donation_id: uuid.UUID, cycle: int) -> list[Allocation]:
    records = list(db.scalars(
        select(Allocation).where(Allocation.donation_id == donation_id, Allocation.cycle_number == cycle)
    ).all())
    donation = db.get(Donation, donation_id)
    if donation is None or donation.latitude is None or donation.longitude is None:
        return records
    recipient_ids = {record.recipient_id for record in records}
    recipients = {item.id: item for item in db.scalars(select(Recipient).where(Recipient.id.in_(recipient_ids))).all()}
    return sorted(records, key=lambda record: (
        haversine_km(donation.latitude, donation.longitude, recipients[record.recipient_id].latitude, recipients[record.recipient_id].longitude)
        if recipients.get(record.recipient_id) and recipients[record.recipient_id].latitude is not None and recipients[record.recipient_id].longitude is not None
        else float("inf"),
        -record.allocated_quantity,
        str(record.recipient_id),
    ))


def _response(db: Session, donation: Donation, cycle: int) -> MatchResponse:
    _sync_donation_status(db, donation)
    records = _cycle_allocations(db, donation.id, cycle) if cycle else []
    allocated = float(donation.quantity) - _remaining_donation(db, donation)
    return MatchResponse(
        donation_id=donation.id,
        donation_status=donation.status,
        matching_cycle=cycle,
        allocated_quantity=max(0.0, allocated),
        unallocated_quantity=max(0.0, _remaining_donation(db, donation)),
        allocations=[AllocationRead.model_validate(record) for record in records],
    )


def match_donation(db: Session, donation_id: uuid.UUID, now: datetime | None = None) -> MatchResponse:
    now = _utc(now or datetime.now(timezone.utc))
    donation = db.scalar(select(Donation).where(Donation.id == donation_id).with_for_update())
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    if donation.status == "cancelled" or donation.status == "delivered":
        raise HTTPException(status_code=409, detail="This donation cannot be matched")
    if donation.quantity_unit != "meals":
        raise HTTPException(status_code=422, detail="Only donations measured in meals can be matched against recipient meal capacity")
    if donation.latitude is None or donation.longitude is None:
        raise HTTPException(status_code=422, detail="Pickup coordinates are required for distance-based matching")
    if _utc(donation.collection_deadline) <= now:
        raise HTTPException(status_code=409, detail="The donation collection deadline has passed")

    cycle = max(1, donation.allocation_cycle)
    open_offers = list(db.scalars(select(Allocation).where(
        Allocation.donation_id == donation_id,
        Allocation.cycle_number == cycle,
        Allocation.status == "offered",
    )).all())
    if open_offers:
        response = _response(db, donation, cycle)
        db.commit()
        return response

    remaining = _remaining_donation(db, donation)
    if remaining <= EPSILON:
        response = _response(db, donation, cycle)
        db.commit()
        return response

    previous_cycle_records = _cycle_allocations(db, donation_id, donation.allocation_cycle)
    new_cycle = donation.allocation_cycle + 1 if previous_cycle_records else max(1, donation.allocation_cycle)
    donation.last_match_attempt_at = now
    offers = _offer_for_remaining(db, donation, new_cycle, now)
    if offers:
        donation.allocation_cycle = new_cycle
    _sync_donation_status(db, donation)
    response = _response(db, donation, new_cycle if offers else donation.allocation_cycle)
    db.commit()
    return response


def list_donation_allocations(db: Session, donation_id: uuid.UUID) -> list[Allocation]:
    if db.get(Donation, donation_id) is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    return list(db.scalars(select(Allocation).where(Allocation.donation_id == donation_id).order_by(Allocation.offered_at, Allocation.recipient_id)).all())
