import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.admin import AdminDashboardSummary, AdminDonationDetail, AdminDonationRow, ImpactAnalytics, ProviderNetworkRow, RecipientNetworkRow, VolunteerNetworkRow
from app.schemas.pickup import PickupRead
from app.services import admin_analytics as service

router = APIRouter(prefix="/admin", tags=["admin analytics"])


@router.get("/dashboard/summary", response_model=AdminDashboardSummary)
def read_dashboard_summary(db: Session = Depends(get_db)):
    return service.dashboard_summary(db)


@router.get("/analytics/impact", response_model=ImpactAnalytics)
def read_impact_analytics(start_date: date | None = None, end_date: date | None = None, db: Session = Depends(get_db)):
    return service.impact_analytics(db, start_date, end_date)


@router.get("/analytics/donations")
def read_donation_analytics(start_date: date | None = None, end_date: date | None = None, db: Session = Depends(get_db)):
    impact = service.impact_analytics(db, start_date, end_date)
    return {"donations_over_time": impact["donations_over_time"], "delivered_meals_over_time": impact["delivered_meals_over_time"],
            "donation_status_distribution": impact["donation_status_distribution"], "donation_completion_rate": impact["donation_completion_rate"]}


@router.get("/analytics/allocations")
def read_allocation_analytics(start_date: date | None = None, end_date: date | None = None, db: Session = Depends(get_db)):
    impact = service.impact_analytics(db, start_date, end_date)
    return {"allocation_outcomes": impact["allocation_outcomes"], "allocation_acceptance_rate": impact["allocation_acceptance_rate"]}


@router.get("/analytics/pickups")
def read_pickup_analytics(start_date: date | None = None, end_date: date | None = None, db: Session = Depends(get_db)):
    impact = service.impact_analytics(db, start_date, end_date)
    return {"pickup_status_distribution": impact["pickup_status_distribution"], "completed_volunteer_pickups": impact["completed_volunteer_pickups"],
            "average_assignment_to_delivery_hours": impact["average_assignment_to_delivery_hours"]}


@router.get("/donations", response_model=dict)
def read_donations(limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0),
                   category: str | None = None, provider_id: uuid.UUID | None = None, status: str | None = None,
                   start_date: date | None = None, end_date: date | None = None, search: str | None = None, db: Session = Depends(get_db)):
    return service.list_donations(db, limit=limit, offset=offset, category=category, provider_id=provider_id,
                                  status=status, start_date=start_date, end_date=end_date, search=search)


@router.get("/donations/{donation_id}", response_model=AdminDonationDetail)
def read_donation(donation_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.donation_detail(db, donation_id)


@router.get("/providers", response_model=list[ProviderNetworkRow])
def read_providers(db: Session = Depends(get_db)):
    return service.network_providers(db)


@router.get("/recipients", response_model=list[RecipientNetworkRow])
def read_recipients(db: Session = Depends(get_db)):
    return service.network_recipients(db)


@router.get("/volunteers", response_model=list[VolunteerNetworkRow])
def read_volunteers(db: Session = Depends(get_db)):
    return service.network_volunteers(db)


@router.get("/operations/issues")
def read_operational_issues(limit: int = Query(default=100, ge=1, le=500), db: Session = Depends(get_db)):
    return {"items": service.operational_issues(db, limit)}
