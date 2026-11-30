import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Allocation, Recipient
from app.schemas.recipient import RecipientCreate, RecipientUpdate

CAPACITY_RESERVED_STATUSES = ("offered", "accepted", "pickup_in_progress")


def list_recipients(db: Session) -> list[Recipient]:
    return list(db.scalars(select(Recipient).order_by(Recipient.organization_name, Recipient.id)).all())


def get_recipient(db: Session, recipient_id: uuid.UUID) -> Recipient:
    recipient = db.get(Recipient, recipient_id)
    if recipient is None:
        raise HTTPException(status_code=404, detail="Recipient not found")
    return recipient


def create_recipient(db: Session, data: RecipientCreate) -> Recipient:
    recipient = Recipient(**data.model_dump(), demo_identity=False)
    db.add(recipient)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A recipient with this email already exists") from exc
    db.refresh(recipient)
    return recipient


def update_recipient(db: Session, recipient_id: uuid.UUID, data: RecipientUpdate) -> Recipient:
    recipient = db.scalar(select(Recipient).where(Recipient.id == recipient_id).with_for_update())
    if recipient is None:
        raise HTTPException(status_code=404, detail="Recipient not found")
    updates = data.model_dump(exclude_unset=True)
    new_capacity = updates.get("max_receiving_capacity_meals", recipient.max_receiving_capacity_meals)
    reserved = db.scalar(
        select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).where(
            Allocation.recipient_id == recipient_id,
            Allocation.status.in_(CAPACITY_RESERVED_STATUSES),
        )
    ) or 0
    if new_capacity + 1e-9 < float(reserved):
        raise HTTPException(status_code=409, detail="Capacity cannot be reduced below meals already reserved")
    for key, value in updates.items():
        setattr(recipient, key, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A recipient with this email already exists") from exc
    db.refresh(recipient)
    return recipient


def list_recipient_allocations(db: Session, recipient_id: uuid.UUID) -> list[Allocation]:
    get_recipient(db, recipient_id)
    query = select(Allocation).where(Allocation.recipient_id == recipient_id).order_by(Allocation.offered_at.desc())
    return list(db.scalars(query).all())
