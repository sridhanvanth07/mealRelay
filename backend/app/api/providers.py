import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.donation import DonationRead
from app.schemas.provider import ProviderRead
from app.services import donations as donation_service
from app.schemas.pickup import PickupStakeholderRead
from app.services.pickups import provider_pickups

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("/demo", response_model=ProviderRead)
def read_demo_provider(db: Session = Depends(get_db)) -> ProviderRead:
    return donation_service.get_demo_provider(db)


@router.get("/{provider_id}/donations", response_model=list[DonationRead])
def read_provider_donations(provider_id: uuid.UUID, db: Session = Depends(get_db)) -> list[DonationRead]:
    return donation_service.list_provider_donations(db, provider_id)


@router.get("/{provider_id}/pickups", response_model=list[PickupStakeholderRead])
def read_provider_pickups(provider_id: uuid.UUID, db: Session = Depends(get_db)):
    return provider_pickups(db, provider_id)
