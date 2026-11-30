import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.allocation import AllocationRead
from app.schemas.recipient import RecipientCreate, RecipientRead, RecipientUpdate
from app.services import recipients as recipient_service
from app.schemas.pickup import PickupStakeholderRead
from app.services.pickups import recipient_pickups

router = APIRouter(prefix="/recipients", tags=["recipients"])


@router.get("", response_model=list[RecipientRead])
def read_recipients(db: Session = Depends(get_db)) -> list[RecipientRead]:
    return recipient_service.list_recipients(db)


@router.post("", response_model=RecipientRead, status_code=status.HTTP_201_CREATED)
def create_recipient(payload: RecipientCreate, db: Session = Depends(get_db)) -> RecipientRead:
    return recipient_service.create_recipient(db, payload)


@router.get("/{recipient_id}", response_model=RecipientRead)
def read_recipient(recipient_id: uuid.UUID, db: Session = Depends(get_db)) -> RecipientRead:
    return recipient_service.get_recipient(db, recipient_id)


@router.patch("/{recipient_id}", response_model=RecipientRead)
def edit_recipient(recipient_id: uuid.UUID, payload: RecipientUpdate, db: Session = Depends(get_db)) -> RecipientRead:
    return recipient_service.update_recipient(db, recipient_id, payload)


@router.get("/{recipient_id}/allocations", response_model=list[AllocationRead])
def read_recipient_allocations(recipient_id: uuid.UUID, db: Session = Depends(get_db)) -> list[AllocationRead]:
    return recipient_service.list_recipient_allocations(db, recipient_id)


@router.get("/{recipient_id}/pickups", response_model=list[PickupStakeholderRead])
def read_recipient_pickups(recipient_id: uuid.UUID, db: Session = Depends(get_db)):
    return recipient_pickups(db, recipient_id)
