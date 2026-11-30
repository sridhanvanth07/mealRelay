import uuid
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Allocation, Donation
from app.services.matching.engine import _offer_for_remaining, _sync_donation_status


def _locked_allocation_context(db: Session, allocation_id: uuid.UUID) -> tuple[Donation, Allocation]:
    reference = db.get(Allocation, allocation_id)
    if reference is None:
        raise HTTPException(status_code=404, detail="Allocation not found")
    donation = db.scalar(select(Donation).where(Donation.id == reference.donation_id).with_for_update())
    allocation = db.scalar(select(Allocation).where(Allocation.id == allocation_id).with_for_update())
    if donation is None or allocation is None:
        raise HTTPException(status_code=404, detail="Allocation not found")
    return donation, allocation


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _expire_locked(db: Session, donation: Donation, allocation: Allocation, now: datetime) -> int:
    if allocation.status != "offered" or _utc(allocation.response_deadline) > _utc(now):
        return 0
    allocation.status = "expired"
    allocation.responded_at = now
    db.flush()
    replacement_offers = _offer_for_remaining(db, donation, allocation.cycle_number, now)
    _sync_donation_status(db, donation)
    return len(replacement_offers)


def accept_allocation(db: Session, allocation_id: uuid.UUID, now: datetime | None = None) -> Allocation:
    now = _utc(now or datetime.now(timezone.utc))
    donation, allocation = _locked_allocation_context(db, allocation_id)
    if allocation.status != "offered":
        raise HTTPException(status_code=409, detail="Only an offered allocation can be accepted")
    if _utc(allocation.response_deadline) <= now:
        _expire_locked(db, donation, allocation, now)
        db.commit()
        raise HTTPException(status_code=409, detail="This allocation offer has expired")
    allocation.status = "accepted"
    allocation.responded_at = now
    allocation.accepted_at = now
    _sync_donation_status(db, donation)
    db.commit()
    db.refresh(allocation)
    return allocation


def reject_allocation(db: Session, allocation_id: uuid.UUID, now: datetime | None = None, reason: str | None = None) -> Allocation:
    now = _utc(now or datetime.now(timezone.utc))
    donation, allocation = _locked_allocation_context(db, allocation_id)
    if allocation.status != "offered":
        raise HTTPException(status_code=409, detail="Only an offered allocation can be rejected")
    if _utc(allocation.response_deadline) <= now:
        _expire_locked(db, donation, allocation, now)
        db.commit()
        db.refresh(allocation)
        return allocation
    allocation.status = "rejected"
    allocation.responded_at = now
    if reason and reason.strip():
        allocation.additional_notes = f"Rejection reason: {reason.strip()[:500]}"
    db.flush()
    _offer_for_remaining(db, donation, allocation.cycle_number, now)
    _sync_donation_status(db, donation)
    db.commit()
    db.refresh(allocation)
    return allocation


def _expire_one(db: Session, allocation_id: uuid.UUID, now: datetime) -> tuple[bool, int]:
    reference = db.get(Allocation, allocation_id)
    if reference is None:
        return False, 0
    donation = db.scalar(select(Donation).where(Donation.id == reference.donation_id).with_for_update())
    allocation = db.scalar(select(Allocation).where(Allocation.id == allocation_id).with_for_update())
    if donation is None or allocation is None:
        return False, 0
    replacements = _expire_locked(db, donation, allocation, now)
    if not replacements and allocation.status == "offered":
        return False, 0
    if allocation.status == "expired":
        db.commit()
        return True, replacements
    return False, 0


def process_expired_offers(db: Session, now: datetime | None = None, limit: int = 100) -> dict[str, int]:
    """Expire due offers and try replacements in their existing matching cycle."""
    now = now or datetime.now(timezone.utc)
    offered_ids = list(db.scalars(
        select(Allocation.id)
        .where(Allocation.status == "offered")
        .order_by(Allocation.response_deadline, Allocation.id)
        .limit(limit)
    ).all())
    db.rollback()  # Release the selection snapshot before taking donation-first locks.
    expired = replacements = 0
    for allocation_id in offered_ids:
        try:
            did_expire, replacement_count = _expire_one(db, allocation_id, now)
            expired += int(did_expire)
            replacements += replacement_count
        except Exception:
            db.rollback()
            raise
    return {"expired_offers": expired, "replacement_offers": replacements}
