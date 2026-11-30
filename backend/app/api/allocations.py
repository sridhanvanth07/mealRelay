import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.allocation import AllocationRead, AllocationRejection, ExpiryProcessResponse
from app.services import allocations as allocation_service

router = APIRouter(prefix="/allocations", tags=["allocations"])


@router.post("/process-expired", response_model=ExpiryProcessResponse)
def run_expiry_processing(db: Session = Depends(get_db)) -> ExpiryProcessResponse:
    return ExpiryProcessResponse(**allocation_service.process_expired_offers(db))


@router.post("/{allocation_id}/accept", response_model=AllocationRead)
def accept_allocation(allocation_id: uuid.UUID, db: Session = Depends(get_db)) -> AllocationRead:
    return allocation_service.accept_allocation(db, allocation_id)


@router.post("/{allocation_id}/reject", response_model=AllocationRead)
def reject_allocation(allocation_id: uuid.UUID, payload: AllocationRejection | None = None, db: Session = Depends(get_db)) -> AllocationRead:
    return allocation_service.reject_allocation(db, allocation_id, reason=payload.reason if payload else None)
