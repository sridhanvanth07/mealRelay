import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.pickup import AvailablePickupRead, PickupEventRead, PickupIssue, PickupRead, PickupStakeholderRead
from app.schemas.volunteer import PickupClaim, PickupStatusUpdate, VerificationCode
from app.services import pickups as service

router = APIRouter(prefix="/pickups", tags=["pickups"])


@router.get("", response_model=list[PickupStakeholderRead])
def read_all_pickups(db: Session = Depends(get_db)):
    return service.list_all_pickups_for_relay(db)


@router.get("/available", response_model=list[AvailablePickupRead])
def read_available_pickups(volunteer_id: uuid.UUID = Query(), db: Session = Depends(get_db)):
    return service.list_available_pickups(db, volunteer_id)


@router.post("", response_model=PickupRead, status_code=201)
def claim_pickup(payload: PickupClaim, db: Session = Depends(get_db)):
    return service.claim_pickup(db, payload.allocation_id, payload.volunteer_id)


@router.get("/{pickup_id}", response_model=PickupRead)
def read_pickup(pickup_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.get_pickup(db, pickup_id)


@router.patch("/{pickup_id}/status", response_model=PickupRead)
def update_status(pickup_id: uuid.UUID, payload: PickupStatusUpdate, volunteer_id: uuid.UUID = Query(), db: Session = Depends(get_db)):
    return service.update_pickup_status(db, pickup_id, volunteer_id, payload.status, payload.notes)


@router.post("/{pickup_id}/verify-pickup", response_model=PickupRead)
def verify_pickup(pickup_id: uuid.UUID, payload: VerificationCode, volunteer_id: uuid.UUID = Query(), db: Session = Depends(get_db)):
    return service.verify_provider_handover(db, pickup_id, volunteer_id, payload.code)


@router.post("/{pickup_id}/verify-delivery", response_model=PickupRead)
def verify_delivery(pickup_id: uuid.UUID, payload: VerificationCode, volunteer_id: uuid.UUID = Query(), db: Session = Depends(get_db)):
    return service.verify_recipient_handover(db, pickup_id, volunteer_id, payload.code)


@router.post("/{pickup_id}/cancel", response_model=PickupRead)
def cancel_pickup(pickup_id: uuid.UUID, volunteer_id: uuid.UUID = Query(), payload: PickupIssue | None = None, db: Session = Depends(get_db)):
    return service.cancel_pickup(db, pickup_id, volunteer_id, payload.notes if payload else None)


@router.post("/{pickup_id}/report-issue", response_model=PickupRead)
def report_issue(pickup_id: uuid.UUID, payload: PickupIssue, volunteer_id: uuid.UUID = Query(), db: Session = Depends(get_db)):
    return service.report_pickup_issue(db, pickup_id, volunteer_id, payload.notes)


@router.get("/{pickup_id}/history", response_model=list[PickupEventRead])
def read_pickup_history(pickup_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.pickup_history(db, pickup_id)
