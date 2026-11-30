import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.donation import DonationCreate, DonationRead, DonationUpdate
from app.services import donations as donation_service
from app.schemas.allocation import AllocationRead, MatchResponse
from app.services.matching import engine as matching_service

router = APIRouter(prefix="/donations", tags=["donations"])


@router.post("", response_model=DonationRead, status_code=status.HTTP_201_CREATED)
def create_donation(payload: DonationCreate, db: Session = Depends(get_db)) -> DonationRead:
    return donation_service.create_donation(db, payload)


@router.get("/{donation_id}", response_model=DonationRead)
def read_donation(donation_id: uuid.UUID, db: Session = Depends(get_db)) -> DonationRead:
    return donation_service.get_donation(db, donation_id)


@router.patch("/{donation_id}", response_model=DonationRead)
def edit_donation(donation_id: uuid.UUID, payload: DonationUpdate, db: Session = Depends(get_db)) -> DonationRead:
    return donation_service.update_donation(db, donation_id, payload)


@router.post("/{donation_id}/cancel", response_model=DonationRead)
def cancel_donation(donation_id: uuid.UUID, db: Session = Depends(get_db)) -> DonationRead:
    return donation_service.cancel_donation(db, donation_id)


@router.post("/{donation_id}/match", response_model=MatchResponse)
def match_donation(donation_id: uuid.UUID, db: Session = Depends(get_db)) -> MatchResponse:
    return matching_service.match_donation(db, donation_id)


@router.get("/{donation_id}/allocations", response_model=list[AllocationRead])
def read_donation_allocations(donation_id: uuid.UUID, db: Session = Depends(get_db)) -> list[AllocationRead]:
    return matching_service.list_donation_allocations(db, donation_id)
