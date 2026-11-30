import hashlib
import hmac
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Allocation, Donation, Pickup, PickupEvent, Provider, Recipient, Volunteer
from app.services.matching.engine import _sync_donation_status, haversine_km
from app.services.volunteers import ACTIVE_PICKUP_STATUSES, get_volunteer


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _derive_code(pickup: Pickup, kind: str) -> str:
    message = f"{pickup.id}:{pickup.code_nonce}:{kind}".encode()
    number = int.from_bytes(hmac.new(get_settings().handover_code_secret.encode(), message, hashlib.sha256).digest()[:8], "big") % 1_000_000
    return f"{number:06d}"


def _digest(pickup: Pickup, kind: str, code: str) -> str:
    return hashlib.sha256(f"{pickup.id}:{pickup.code_nonce}:{kind}:{code.strip()}".encode()).hexdigest()


def _new_codes(pickup: Pickup) -> None:
    pickup.code_nonce = str(uuid.uuid4())
    pickup.provider_code_hash = _digest(pickup, "provider", _derive_code(pickup, "provider"))
    pickup.recipient_code_hash = _digest(pickup, "recipient", _derive_code(pickup, "recipient"))


def _event(db: Session, pickup: Pickup, event_type: str, description: str, now: datetime | None = None) -> None:
    db.add(PickupEvent(pickup_id=pickup.id, event_type=event_type, description=description[:500], created_at=now or _now()))


def _candidate_rows(db: Session) -> list[tuple[Allocation, Donation, Provider, Recipient]]:
    query = (select(Allocation, Donation, Provider, Recipient)
             .join(Donation, Donation.id == Allocation.donation_id)
             .join(Provider, Provider.id == Donation.provider_id)
             .join(Recipient, Recipient.id == Allocation.recipient_id)
             .where(Allocation.status == "accepted")
             .order_by(Donation.collection_deadline, Allocation.id))
    return list(db.execute(query).all())


def list_available_pickups(db: Session, volunteer_id: uuid.UUID) -> list[dict]:
    volunteer = get_volunteer(db, volunteer_id)
    if not volunteer.is_active or volunteer.availability_status != "available":
        return []
    if volunteer.latitude is None or volunteer.longitude is None:
        return []
    assigned_ids = set(db.scalars(select(Pickup.allocation_id).where(Pickup.status.in_(ACTIVE_PICKUP_STATUSES))).all())
    opportunities = []
    for allocation, donation, provider, recipient in _candidate_rows(db):
        if _utc(donation.collection_deadline) <= _now():
            continue
        if allocation.id in assigned_ids or donation.latitude is None or donation.longitude is None:
            continue
        distance = haversine_km(volunteer.latitude, volunteer.longitude, donation.latitude, donation.longitude)
        if distance > volunteer.max_pickup_distance_km:
            continue
        opportunities.append({
            "allocation_id": allocation.id, "donation_id": donation.id,
            "allocated_quantity": allocation.allocated_quantity, "donation": donation,
            "recipient": {"id": recipient.id, "organization_name": recipient.organization_name, "address": recipient.address,
                          "latitude": recipient.latitude, "longitude": recipient.longitude},
            "provider_name": provider.organization_name, "distance_to_provider_km": distance,
            # Road-route distance is not available; do not substitute a straight-line estimate.
            "journey_distance_km": None,
        })
    return opportunities


def _locked_pickup_context(db: Session, pickup_id: uuid.UUID) -> tuple[Pickup, Allocation]:
    reference = db.get(Pickup, pickup_id)
    if reference is None:
        raise HTTPException(status_code=404, detail="Pickup not found")
    db.scalar(select(Donation).where(Donation.id == reference.donation_id).with_for_update())
    allocation = db.scalar(select(Allocation).where(Allocation.id == reference.allocation_id).with_for_update())
    pickup = db.scalar(select(Pickup).where(Pickup.id == pickup_id).with_for_update())
    if allocation is None or pickup is None:
        raise HTTPException(status_code=404, detail="Pickup not found")
    return pickup, allocation


def claim_pickup(db: Session, allocation_id: uuid.UUID, volunteer_id: uuid.UUID) -> Pickup:
    volunteer = db.scalar(select(Volunteer).where(Volunteer.id == volunteer_id).with_for_update())
    if volunteer is None:
        raise HTTPException(status_code=404, detail="Volunteer not found")
    if not volunteer.is_active or volunteer.availability_status != "available":
        raise HTTPException(status_code=409, detail="Volunteer is not currently available")
    allocation_ref = db.get(Allocation, allocation_id)
    if allocation_ref is None:
        raise HTTPException(status_code=404, detail="Allocation not found")
    donation = db.scalar(select(Donation).where(Donation.id == allocation_ref.donation_id).with_for_update())
    allocation = db.scalar(select(Allocation).where(Allocation.id == allocation_id).with_for_update())
    if allocation is None:
        raise HTTPException(status_code=404, detail="Allocation not found")
    if allocation.status != "accepted" or donation is None:
        raise HTTPException(status_code=409, detail="Only accepted allocations can be claimed")
    if _utc(donation.collection_deadline) <= _now():
        raise HTTPException(status_code=409, detail="The pickup deadline has passed")
    existing = db.scalar(select(Pickup).where(Pickup.allocation_id == allocation_id).with_for_update())
    if existing is not None and existing.status != "cancelled":
        raise HTTPException(status_code=409, detail="This pickup already has an active volunteer assignment")
    if volunteer.latitude is None or volunteer.longitude is None or donation.latitude is None or donation.longitude is None:
        raise HTTPException(status_code=409, detail="Volunteer and provider locations are required to claim this pickup")
    recipient = db.get(Recipient, allocation.recipient_id)
    distance = haversine_km(volunteer.latitude, volunteer.longitude, donation.latitude, donation.longitude)
    max_distance = volunteer.max_pickup_distance_km
    if distance > max_distance:
        raise HTTPException(status_code=409, detail="Pickup is outside the volunteer's maximum distance")
    active_count = db.scalar(select(func.count(Pickup.id)).where(Pickup.volunteer_id == volunteer_id, Pickup.status.in_(ACTIVE_PICKUP_STATUSES))) or 0
    if active_count >= volunteer.max_simultaneous_assignments:
        raise HTTPException(status_code=409, detail="Volunteer has reached the simultaneous pickup limit")
    now = _now()
    if existing is None:
        pickup = Pickup(id=uuid.uuid4(), allocation_id=allocation.id, donation_id=donation.id, volunteer_id=volunteer.id,
                        status="assigned", assigned_at=now, code_nonce=str(uuid.uuid4()), provider_code_hash="pending")
        db.add(pickup)
        db.flush()
    else:
        pickup = existing
        pickup.volunteer_id = volunteer.id
        pickup.status = "assigned"
        pickup.assigned_at = now
        pickup.collected_at = None
        pickup.delivered_at = None
        pickup.pickup_verified_at = None
        pickup.delivery_verified_at = None
        pickup.additional_notes = None
    _new_codes(pickup)
    _event(db, pickup, "assigned", f"Pickup assigned to {volunteer.name}.", now)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Another volunteer claimed this pickup") from exc
    db.refresh(pickup)
    return pickup


def update_pickup_status(db: Session, pickup_id: uuid.UUID, volunteer_id: uuid.UUID, status: str, notes: str | None = None) -> Pickup:
    volunteer = db.scalar(select(Volunteer).where(Volunteer.id == volunteer_id).with_for_update())
    if volunteer is None:
        raise HTTPException(status_code=404, detail="Volunteer not found")
    pickup, allocation = _locked_pickup_context(db, pickup_id)
    if pickup.volunteer_id != volunteer_id:
        raise HTTPException(status_code=403, detail="Pickup is assigned to another volunteer")
    now = _now()
    transitions = {"assigned": {"at_pickup", "issue_reported", "cancelled"}, "at_pickup": {"issue_reported", "cancelled"},
                   "issue_reported": {"assigned", "at_pickup", "issue_reported", "cancelled"}}
    if status not in transitions.get(pickup.status, set()):
        raise HTTPException(status_code=409, detail=f"Cannot change pickup from {pickup.status} to {status}")
    pickup.status = status
    if notes and notes.strip():
        pickup.additional_notes = notes.strip()[:1000]
    if status == "at_pickup":
        allocation.status = "pickup_in_progress"
        _sync_donation_status(db, db.get(Donation, pickup.donation_id))
    if status == "cancelled" and allocation.status == "pickup_in_progress":
        allocation.status = "accepted"
        _sync_donation_status(db, db.get(Donation, pickup.donation_id))
    descriptions = {"at_pickup": "Volunteer arrived at the pickup location.", "issue_reported": pickup.additional_notes or "Volunteer reported an issue.",
                    "assigned": "Pickup resumed after an issue report.", "cancelled": "Volunteer cancelled the pickup assignment."}
    _event(db, pickup, status, descriptions[status], now)
    db.commit()
    db.refresh(pickup)
    return pickup


def verify_provider_handover(db: Session, pickup_id: uuid.UUID, volunteer_id: uuid.UUID, code: str) -> Pickup:
    pickup, allocation = _locked_pickup_context(db, pickup_id)
    if pickup.volunteer_id != volunteer_id:
        raise HTTPException(status_code=403, detail="Pickup is assigned to another volunteer")
    if pickup.status != "at_pickup":
        raise HTTPException(status_code=409, detail="Pickup must be at the provider location before verification")
    if not hmac.compare_digest(pickup.provider_code_hash, _digest(pickup, "provider", code)):
        _event(db, pickup, "verification_failed", "Provider handover code was rejected.")
        db.commit()
        raise HTTPException(status_code=422, detail="Provider handover code is incorrect")
    now = _now()
    pickup.status = "food_collected"
    pickup.collected_at = now
    pickup.pickup_verified_at = now
    recipient_code = _derive_code(pickup, "recipient")
    pickup.recipient_code_hash = _digest(pickup, "recipient", recipient_code)
    _event(db, pickup, "food_collected", "Provider handover code verified; food collected.", now)
    db.commit()
    db.refresh(pickup)
    return pickup


def verify_recipient_handover(db: Session, pickup_id: uuid.UUID, volunteer_id: uuid.UUID, code: str) -> Pickup:
    pickup, allocation = _locked_pickup_context(db, pickup_id)
    if pickup.volunteer_id != volunteer_id:
        raise HTTPException(status_code=403, detail="Pickup is assigned to another volunteer")
    if pickup.status != "food_collected" or pickup.recipient_code_hash is None:
        raise HTTPException(status_code=409, detail="Food must be collected before recipient handover")
    if not hmac.compare_digest(pickup.recipient_code_hash, _digest(pickup, "recipient", code)):
        _event(db, pickup, "verification_failed", "Recipient handover code was rejected.")
        db.commit()
        raise HTTPException(status_code=422, detail="Recipient handover code is incorrect")
    now = _now()
    pickup.status = "delivered"
    pickup.delivered_at = now
    pickup.delivery_verified_at = now
    allocation.status = "delivered"
    _sync_donation_status(db, db.get(Donation, pickup.donation_id))
    _event(db, pickup, "delivered", "Recipient handover code verified; delivery confirmed.", now)
    db.commit()
    db.refresh(pickup)
    return pickup


def cancel_pickup(db: Session, pickup_id: uuid.UUID, volunteer_id: uuid.UUID, notes: str | None = None) -> Pickup:
    return update_pickup_status(db, pickup_id, volunteer_id, "cancelled", notes)


def report_pickup_issue(db: Session, pickup_id: uuid.UUID, volunteer_id: uuid.UUID, notes: str) -> Pickup:
    return update_pickup_status(db, pickup_id, volunteer_id, "issue_reported", notes)


def get_pickup(db: Session, pickup_id: uuid.UUID) -> Pickup:
    pickup = db.get(Pickup, pickup_id)
    if pickup is None:
        raise HTTPException(status_code=404, detail="Pickup not found")
    return pickup


def pickup_history(db: Session, pickup_id: uuid.UUID) -> list[PickupEvent]:
    get_pickup(db, pickup_id)
    return list(db.scalars(select(PickupEvent).where(PickupEvent.pickup_id == pickup_id).order_by(PickupEvent.created_at, PickupEvent.id)).all())


def volunteer_code_view(db: Session, pickup: Pickup) -> dict:
    return {"provider_handover_code": None, "recipient_handover_code": None}


def provider_pickups(db: Session, provider_id: uuid.UUID) -> list[dict]:
    provider = db.get(Provider, provider_id)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    query = select(Pickup).join(Donation).where(Donation.provider_id == provider_id).order_by(Pickup.assigned_at.desc())
    return [_stakeholder_data(pickup, show_provider=True, show_recipient=False) for pickup in db.scalars(query).all()]


def recipient_pickups(db: Session, recipient_id: uuid.UUID) -> list[dict]:
    recipient = db.get(Recipient, recipient_id)
    if recipient is None:
        raise HTTPException(status_code=404, detail="Recipient not found")
    query = select(Pickup).join(Allocation).where(Allocation.recipient_id == recipient_id).order_by(Pickup.assigned_at.desc())
    return [_stakeholder_data(pickup, show_provider=False, show_recipient=True) for pickup in db.scalars(query).all()]


def list_all_pickups_for_relay(db: Session) -> list[dict]:
    query = select(Pickup).order_by(Pickup.assigned_at.desc())
    return [_stakeholder_data(pickup, show_provider=True, show_recipient=True) for pickup in db.scalars(query).all()]


def _stakeholder_data(pickup: Pickup, *, show_provider: bool, show_recipient: bool) -> dict:
    return {
        "id": pickup.id,
        "allocation_id": pickup.allocation_id,
        "donation_id": pickup.donation_id,
        "volunteer_id": pickup.volunteer_id,
        "status": pickup.status,
        "assigned_at": pickup.assigned_at,
        "collected_at": pickup.collected_at,
        "delivered_at": pickup.delivered_at,
        "additional_notes": pickup.additional_notes,
        "donation": pickup.donation,
        "volunteer": pickup.volunteer,
        "recipient": {
            "id": pickup.allocation.recipient.id,
            "organization_name": pickup.allocation.recipient.organization_name,
            "address": pickup.allocation.recipient.address,
            "latitude": pickup.allocation.recipient.latitude,
            "longitude": pickup.allocation.recipient.longitude,
        },
        "provider_name": pickup.donation.provider.organization_name,
        "allocated_quantity": pickup.allocation.allocated_quantity,
        "journey_distance_km": None,
        "provider_handover_code": _derive_code(pickup, "provider") if show_provider and pickup.status != "cancelled" else None,
        "recipient_handover_code": _derive_code(pickup, "recipient") if show_recipient and pickup.status != "cancelled" else None,
        "provider_code_verified": pickup.pickup_verified_at is not None,
        "recipient_code_verified": pickup.delivery_verified_at is not None,
    }
