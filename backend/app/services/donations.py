import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Allocation, Donation, Provider
from app.schemas.donation import DonationCreate, DonationUpdate

DEMO_PROVIDER_ID = uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01001")


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def get_demo_provider(db: Session) -> Provider:
    provider = db.get(Provider, DEMO_PROVIDER_ID)
    if provider is None:
        provider = Provider(
            id=DEMO_PROVIDER_ID,
            organization_name="Green Leaf Kitchen",
            contact_name="Demo Provider",
            email="demo-provider@mealrelay.local",
            phone="+91 90000 00000",
            pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
            demo_identity=True,
        )
        db.add(provider)
        db.commit()
        db.refresh(provider)
    return provider


def list_provider_donations(db: Session, provider_id: uuid.UUID) -> list[Donation]:
    if db.get(Provider, provider_id) is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    query = select(Donation).where(Donation.provider_id == provider_id).order_by(Donation.created_at.desc())
    return list(db.scalars(query).all())


def create_donation(db: Session, data: DonationCreate) -> Donation:
    provider = db.get(Provider, data.provider_id)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    if data.collection_deadline <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Collection deadline must be in the future")
    donation_data = data.model_dump()
    if donation_data.get("latitude") is None and donation_data.get("longitude") is None and provider.demo_identity:
        donation_data["latitude"] = 13.0418
        donation_data["longitude"] = 80.2341
    donation = Donation(**donation_data)
    db.add(donation)
    db.commit()
    db.refresh(donation)
    return donation


def get_donation(db: Session, donation_id: uuid.UUID) -> Donation:
    donation = db.get(Donation, donation_id)
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    return donation


def update_donation(db: Session, donation_id: uuid.UUID, data: DonationUpdate) -> Donation:
    donation = get_donation(db, donation_id)
    if donation.status != "available":
        raise HTTPException(status_code=409, detail="Only available donations can be edited")
    updates = data.model_dump(exclude_unset=True)
    values = {
        "preparation_at": _utc(updates.get("preparation_at", donation.preparation_at)),
        "collection_deadline": _utc(updates.get("collection_deadline", donation.collection_deadline)),
    }
    if values["collection_deadline"] <= values["preparation_at"]:
        raise HTTPException(status_code=422, detail="Collection deadline must be after preparation time")
    if values["collection_deadline"] <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Collection deadline must be in the future")
    for key, value in updates.items():
        setattr(donation, key, value)
    db.commit()
    db.refresh(donation)
    return donation


def cancel_donation(db: Session, donation_id: uuid.UUID) -> Donation:
    donation = db.scalar(select(Donation).where(Donation.id == donation_id).with_for_update())
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    if donation.status not in {"available", "matched", "partially_allocated", "accepted"}:
        raise HTTPException(status_code=409, detail="This donation cannot be cancelled")
    allocations = list(db.scalars(select(Allocation).where(Allocation.donation_id == donation_id).with_for_update()).all())
    preserved = sum(
        allocation.allocated_quantity
        for allocation in allocations
        if allocation.status in {"accepted", "pickup_in_progress", "delivered"}
    )
    if preserved >= donation.quantity - 1e-8:
        raise HTTPException(status_code=409, detail="There is no unallocated donation quantity left to cancel")
    now = datetime.now(timezone.utc)
    for allocation in allocations:
        if allocation.status == "offered":
            allocation.status = "cancelled"
            allocation.responded_at = now
    donation.status = "cancelled"
    db.commit()
    db.refresh(donation)
    return donation
