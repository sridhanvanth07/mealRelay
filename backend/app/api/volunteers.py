import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.pickup import PickupRead
from app.schemas.volunteer import VolunteerFields, VolunteerRead, VolunteerUpdate
from app.services import volunteers as service

router = APIRouter(prefix="/volunteers", tags=["volunteers"])


@router.get("", response_model=list[VolunteerRead])
def read_volunteers(db: Session = Depends(get_db)):
    return service.list_volunteers(db)


@router.post("", response_model=VolunteerRead, status_code=status.HTTP_201_CREATED)
def create_volunteer(payload: VolunteerFields, db: Session = Depends(get_db)):
    return service.create_volunteer(db, payload)


@router.get("/{volunteer_id}", response_model=VolunteerRead)
def read_volunteer(volunteer_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.get_volunteer(db, volunteer_id)


@router.patch("/{volunteer_id}", response_model=VolunteerRead)
def edit_volunteer(volunteer_id: uuid.UUID, payload: VolunteerUpdate, db: Session = Depends(get_db)):
    return service.update_volunteer(db, volunteer_id, payload)


@router.get("/{volunteer_id}/tasks", response_model=list[PickupRead])
def read_volunteer_tasks(volunteer_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.list_volunteer_pickups(db, volunteer_id)
