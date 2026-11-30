import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Pickup, Volunteer
from app.schemas.volunteer import VolunteerFields, VolunteerUpdate

ACTIVE_PICKUP_STATUSES = ("assigned", "at_pickup", "food_collected", "issue_reported")


def list_volunteers(db: Session) -> list[Volunteer]:
    return list(db.scalars(select(Volunteer).order_by(Volunteer.name, Volunteer.id)).all())


def get_volunteer(db: Session, volunteer_id: uuid.UUID) -> Volunteer:
    volunteer = db.get(Volunteer, volunteer_id)
    if volunteer is None:
        raise HTTPException(status_code=404, detail="Volunteer not found")
    return volunteer


def create_volunteer(db: Session, data: VolunteerFields, *, demo_identity: bool = False) -> Volunteer:
    volunteer = Volunteer(**data.model_dump(), demo_identity=demo_identity)
    db.add(volunteer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A volunteer with this email already exists") from exc
    db.refresh(volunteer)
    return volunteer


def update_volunteer(db: Session, volunteer_id: uuid.UUID, data: VolunteerUpdate) -> Volunteer:
    volunteer = db.scalar(select(Volunteer).where(Volunteer.id == volunteer_id).with_for_update())
    if volunteer is None:
        raise HTTPException(status_code=404, detail="Volunteer not found")
    changes = data.model_dump(exclude_unset=True)
    max_assignments = changes.get("max_simultaneous_assignments", volunteer.max_simultaneous_assignments)
    active_count = db.scalar(select(func.count(Pickup.id)).where(Pickup.volunteer_id == volunteer_id, Pickup.status.in_(ACTIVE_PICKUP_STATUSES))) or 0
    if max_assignments < active_count:
        raise HTTPException(status_code=409, detail="Assignment limit cannot be lower than your active pickups")
    for field, value in changes.items():
        setattr(volunteer, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A volunteer with this email already exists") from exc
    db.refresh(volunteer)
    return volunteer


def list_volunteer_pickups(db: Session, volunteer_id: uuid.UUID) -> list[Pickup]:
    get_volunteer(db, volunteer_id)
    return list(db.scalars(select(Pickup).where(Pickup.volunteer_id == volunteer_id).order_by(Pickup.assigned_at.desc())).all())
