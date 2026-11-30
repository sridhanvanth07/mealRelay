from datetime import date, datetime, time, timedelta, timezone
from typing import Any
import uuid

from fastapi import HTTPException
from sqlalchemy import case, cast, distinct, func, select
from sqlalchemy.orm import Session

from app.models import Allocation, Donation, Pickup, PickupEvent, Provider, Recipient, Volunteer
from app.schemas.admin import AdminDonationRow
from app.services.matching.engine import CAPACITY_RESERVED_STATUSES, DONATION_COMMITTED_STATUSES
from app.services.volunteers import ACTIVE_PICKUP_STATUSES


def _bounds(start_date: date | None, end_date: date | None) -> tuple[datetime | None, datetime | None]:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date")
    start = datetime.combine(start_date, time.min, tzinfo=timezone.utc) if start_date else None
    end = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc) if end_date else None
    return start, end


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _date_filter(query, column, start, end):
    if start is not None:
        query = query.where(column >= start)
    if end is not None:
        query = query.where(column < end)
    return query


def _count(db: Session, model, *conditions) -> int:
    return int(db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0)


def dashboard_summary(db: Session) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    delivered = db.scalar(select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).where(Allocation.status == "delivered")) or 0
    active_donations = _count(db, Donation, Donation.status.in_(("available", "matched", "partially_allocated", "accepted", "pickup_in_progress")), Donation.collection_deadline > now)
    in_progress = _count(db, Pickup, Pickup.status.in_(ACTIVE_PICKUP_STATUSES))
    return {
        "total_donations": _count(db, Donation), "delivered_meals": float(delivered),
        "active_donations": active_donations, "pending_allocations": _count(db, Allocation, Allocation.status == "offered"),
        "pickups_in_progress": in_progress, "completed_pickups": _count(db, Pickup, Pickup.status == "delivered"),
        "expired_donations": _count(db, Donation, Donation.collection_deadline <= now, Donation.status.not_in(("delivered", "cancelled"))),
        "cancelled_donations": _count(db, Donation, Donation.status == "cancelled"),
        "registered_providers": _count(db, Provider), "active_recipients": _count(db, Recipient, Recipient.is_active.is_(True)),
        "available_volunteers": _count(db, Volunteer, Volunteer.is_active.is_(True), Volunteer.availability_status == "available"),
    }


def _grouped_dates(db: Session, query, date_col, value_col, *, is_float=False) -> list[dict[str, Any]]:
    rows = db.execute(query.group_by(func.date(date_col)).order_by(func.date(date_col))).all()
    return [{"date": date.fromisoformat(str(day)[:10]), "value": float(value or 0) if is_float else int(value or 0)} for day, value in rows]


def _avg_duration_seconds(db: Session, start_col, end_col, conditions) -> float | None:
    if db.bind and db.bind.dialect.name == "sqlite":
        expression = (func.julianday(end_col) - func.julianday(start_col)) * 86400.0
    else:
        expression = func.extract("epoch", end_col - start_col)
    result = db.scalar(select(func.avg(expression)).where(*conditions))
    return float(result) if result is not None else None


def impact_analytics(db: Session, start_date: date | None = None, end_date: date | None = None) -> dict[str, Any]:
    start, end = _bounds(start_date, end_date)
    donations_q = select(Donation.id, Donation.provider_id, Donation.status, Donation.created_at, Donation.updated_at)
    donations_q = _date_filter(donations_q, Donation.created_at, start, end)
    donations = donations_q.subquery()
    total_donations = db.scalar(select(func.count()).select_from(donations)) or 0
    completed_donations = db.scalar(select(func.count()).select_from(donations).where(donations.c.status == "delivered")) or 0
    completion_rate = (completed_donations / total_donations * 100) if total_donations else 0.0

    delivered_query = select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).select_from(Allocation).outerjoin(Pickup, Pickup.allocation_id == Allocation.id).where(Allocation.status == "delivered")
    delivered_allocations = select(Allocation.id, Allocation.recipient_id, Donation.provider_id, Allocation.allocated_quantity).join(Donation, Donation.id == Allocation.donation_id).outerjoin(Pickup, Pickup.allocation_id == Allocation.id).where(Allocation.status == "delivered")
    if start is not None or end is not None:
        delivered_query = _date_filter(delivered_query, Pickup.delivered_at, start, end)
        delivered_allocations = _date_filter(delivered_allocations, Pickup.delivered_at, start, end)
    delivered_meals = float(db.scalar(delivered_query) or 0)
    delivered_rows = delivered_allocations.subquery()
    participating_providers = int(db.scalar(select(func.count(distinct(delivered_rows.c.provider_id))).select_from(delivered_rows)) or 0)
    served_recipients = int(db.scalar(select(func.count(distinct(delivered_rows.c.recipient_id))).select_from(delivered_rows)) or 0)

    completed_pickups_q = select(func.count(Pickup.id)).where(Pickup.status == "delivered")
    completed_pickups_q = _date_filter(completed_pickups_q, Pickup.delivered_at, start, end)
    completed_pickups = int(db.scalar(completed_pickups_q) or 0)

    outcomes_q = select(Allocation.status, func.count(Allocation.id)).where(Allocation.status.in_(("accepted", "pickup_in_progress", "delivered", "rejected", "expired")))
    outcomes_q = _date_filter(outcomes_q, Allocation.offered_at, start, end).group_by(Allocation.status).order_by(Allocation.status)
    outcomes = {status: int(count) for status, count in db.execute(outcomes_q).all()}
    accepted = outcomes.get("accepted", 0) + outcomes.get("pickup_in_progress", 0) + outcomes.get("delivered", 0)
    decided = accepted + outcomes.get("rejected", 0) + outcomes.get("expired", 0)

    accepted_by_donation = select(Allocation.donation_id.label("donation_id"), func.min(Allocation.accepted_at).label("first_accepted_at")).where(Allocation.accepted_at.is_not(None)).group_by(Allocation.donation_id).subquery()
    first_accept_condition = [Donation.id == accepted_by_donation.c.donation_id]
    if start is not None:
        first_accept_condition.append(Donation.created_at >= start)
    if end is not None:
        first_accept_condition.append(Donation.created_at < end)
    registration_to_acceptance = _avg_duration_seconds(db, Donation.created_at, accepted_by_donation.c.first_accepted_at, first_accept_condition)
    assignment_to_delivery = _avg_duration_seconds(db, Pickup.assigned_at, Pickup.delivered_at,
        [Pickup.status == "delivered"] + ([Pickup.delivered_at >= start] if start else []) + ([Pickup.delivered_at < end] if end else []))

    donations_series_query = select(func.date(Donation.created_at), func.count(Donation.id))
    donations_series_query = _date_filter(donations_series_query, Donation.created_at, start, end)
    donations_over_time = _grouped_dates(db, donations_series_query, Donation.created_at, func.count(Donation.id))

    meals_series_query = select(func.date(Pickup.delivered_at), func.coalesce(func.sum(Allocation.allocated_quantity), 0)).join(Allocation, Allocation.id == Pickup.allocation_id).where(Pickup.status == "delivered", Pickup.delivered_at.is_not(None))
    meals_series_query = _date_filter(meals_series_query, Pickup.delivered_at, start, end)
    delivered_over_time = _grouped_dates(db, meals_series_query, Pickup.delivered_at, func.sum(Allocation.allocated_quantity), is_float=True)

    status_query = select(Donation.status, func.count(Donation.id)).group_by(Donation.status).order_by(Donation.status)
    status_query = _date_filter(status_query, Donation.created_at, start, end)
    donation_statuses = [{"status": key, "count": int(value)} for key, value in db.execute(status_query).all()]
    pickup_query = select(Pickup.status, func.count(Pickup.id)).group_by(Pickup.status).order_by(Pickup.status)
    pickup_query = _date_filter(pickup_query, Pickup.assigned_at, start, end)
    pickup_statuses = [{"status": key, "count": int(value)} for key, value in db.execute(pickup_query).all()]
    outcome_items = [{"status": status, "count": count} for status, count in sorted(outcomes.items())]

    return {
        "start_date": start_date, "end_date": end_date, "delivered_meals": delivered_meals,
        "completed_donations": int(completed_donations), "participating_providers": participating_providers,
        "recipient_organisations_served": served_recipients, "completed_volunteer_pickups": completed_pickups,
        "donation_completion_rate": round(completion_rate, 2),
        "allocation_acceptance_rate": round(accepted / decided * 100, 2) if decided else 0.0,
        "average_registration_to_acceptance_hours": registration_to_acceptance / 3600 if registration_to_acceptance is not None else None,
        "average_assignment_to_delivery_hours": assignment_to_delivery / 3600 if assignment_to_delivery is not None else None,
        "donations_over_time": donations_over_time, "delivered_meals_over_time": delivered_over_time,
        "donation_status_distribution": donation_statuses, "allocation_outcomes": outcome_items,
        "pickup_status_distribution": pickup_statuses,
    }


def list_donations(db: Session, *, limit: int = 50, offset: int = 0, category: str | None = None,
                   provider_id: uuid.UUID | None = None, status: str | None = None,
                   start_date: date | None = None, end_date: date | None = None, search: str | None = None) -> dict[str, Any]:
    start, end = _bounds(start_date, end_date)
    allocated_sq = select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).where(Allocation.donation_id == Donation.id, Allocation.status.in_(DONATION_COMMITTED_STATUSES)).scalar_subquery()
    delivered_sq = select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).where(Allocation.donation_id == Donation.id, Allocation.status == "delivered").scalar_subquery()
    query = select(Donation, Provider.organization_name, allocated_sq.label("allocated"), delivered_sq.label("delivered")).join(Provider, Provider.id == Donation.provider_id)
    conditions = []
    if category: conditions.append(Donation.food_category == category)
    if provider_id: conditions.append(Donation.provider_id == provider_id)
    if search:
        term = f"%{search.strip()}%"
        conditions.append(Donation.food_name.ilike(term) | Provider.organization_name.ilike(term))
    if start: conditions.append(Donation.created_at >= start)
    if end: conditions.append(Donation.created_at < end)
    now = datetime.now(timezone.utc)
    if status == "expired":
        conditions.extend([Donation.collection_deadline <= now, Donation.status.not_in(("delivered", "cancelled"))])
    elif status:
        conditions.append(Donation.status == status)
    if conditions: query = query.where(*conditions)
    total = int(db.scalar(select(func.count()).select_from(query.subquery())) or 0)
    rows = db.execute(query.order_by(Donation.created_at.desc()).limit(limit).offset(offset)).all()
    items = []
    for donation, provider_name, allocated, delivered in rows:
        allocated, delivered = float(allocated or 0), float(delivered or 0)
        items.append({"id": donation.id, "provider_id": donation.provider_id, "provider_name": provider_name,
                      "food_name": donation.food_name, "food_category": donation.food_category,
                      "quantity": donation.quantity, "quantity_unit": donation.quantity_unit,
                      "allocated_quantity": allocated, "delivered_quantity": delivered,
                      "remaining_quantity": max(0, float(donation.quantity) - allocated),
                      "created_at": donation.created_at, "collection_deadline": donation.collection_deadline,
                      "status": "expired" if _as_utc(donation.collection_deadline) <= now and donation.status not in {"delivered", "cancelled"} else donation.status})
    return {"items": items, "total": total, "limit": limit, "offset": offset}


def donation_detail(db: Session, donation_id: uuid.UUID) -> dict[str, Any]:
    donation = db.get(Donation, donation_id)
    if donation is None: raise HTTPException(status_code=404, detail="Donation not found")
    allocations = list(db.scalars(select(Allocation).where(Allocation.donation_id == donation_id).order_by(Allocation.offered_at, Allocation.id)).all())
    pickups = list(db.scalars(select(Pickup).where(Pickup.donation_id == donation_id).order_by(Pickup.assigned_at, Pickup.id)).all())
    pickup_ids = [pickup.id for pickup in pickups]
    events = list(db.scalars(select(PickupEvent).where(PickupEvent.pickup_id.in_(pickup_ids)).order_by(PickupEvent.created_at, PickupEvent.id)).all()) if pickup_ids else []
    allocated = sum(a.allocated_quantity for a in allocations if a.status in DONATION_COMMITTED_STATUSES)
    delivered = sum(a.allocated_quantity for a in allocations if a.status == "delivered")
    return {"donation": donation, "provider": donation.provider, "allocated_quantity": allocated,
            "delivered_quantity": delivered, "remaining_quantity": max(0, donation.quantity - allocated),
            "allocations": allocations, "pickups": pickups, "pickup_events": events}


def network_providers(db: Session) -> list[dict[str, Any]]:
    donation_count = select(func.count(Donation.id)).where(Donation.provider_id == Provider.id).scalar_subquery()
    listed = select(func.coalesce(func.sum(Donation.quantity), 0)).where(Donation.provider_id == Provider.id, Donation.quantity_unit == "meals").scalar_subquery()
    delivered = select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).join(Donation, Donation.id == Allocation.donation_id).where(Donation.provider_id == Provider.id, Allocation.status == "delivered").scalar_subquery()
    return [{"provider": p, "donation_count": int(count or 0), "meals_listed": float(meals or 0), "meals_delivered": float(rescued or 0)}
            for p, count, meals, rescued in db.execute(select(Provider, donation_count, listed, delivered).order_by(Provider.organization_name)).all()]


def network_recipients(db: Session) -> list[dict[str, Any]]:
    reserved = select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).where(Allocation.recipient_id == Recipient.id, Allocation.status.in_(CAPACITY_RESERVED_STATUSES)).scalar_subquery()
    received = select(func.count(Allocation.id)).where(Allocation.recipient_id == Recipient.id).scalar_subquery()
    delivered = select(func.coalesce(func.sum(Allocation.allocated_quantity), 0)).where(Allocation.recipient_id == Recipient.id, Allocation.status == "delivered").scalar_subquery()
    return [{"recipient": r, "reserved_capacity": float(res or 0), "allocations_received": int(count or 0), "meals_delivered": float(meals or 0)}
            for r, res, count, meals in db.execute(select(Recipient, reserved, received, delivered).order_by(Recipient.organization_name)).all()]


def network_volunteers(db: Session) -> list[dict[str, Any]]:
    active = select(func.count(Pickup.id)).where(Pickup.volunteer_id == Volunteer.id, Pickup.status.in_(ACTIVE_PICKUP_STATUSES)).scalar_subquery()
    completed = select(func.count(Pickup.id)).where(Pickup.volunteer_id == Volunteer.id, Pickup.status == "delivered").scalar_subquery()
    issues = select(func.count(PickupEvent.id)).join(Pickup, Pickup.id == PickupEvent.pickup_id).where(Pickup.volunteer_id == Volunteer.id, PickupEvent.event_type == "issue_reported").scalar_subquery()
    return [{"volunteer": v, "active_assignments": int(active_count or 0), "completed_pickups": int(done or 0), "reported_issues": int(issue_count or 0)}
            for v, active_count, done, issue_count in db.execute(select(Volunteer, active, completed, issues).order_by(Volunteer.name)).all()]


def operational_issues(db: Session, limit: int = 100) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    issues: list[dict[str, Any]] = []
    allocation_exists = select(Allocation.id).where(Allocation.donation_id == Donation.id).exists()
    no_matches = db.scalars(select(Donation).where(Donation.last_match_attempt_at.is_not(None), ~allocation_exists, Donation.status.not_in(("cancelled", "delivered"))).order_by(Donation.last_match_attempt_at.desc()).limit(limit)).all()
    issues.extend({"issue_type":"no_offers_after_match", "reference_id":d.id, "title":"No eligible recipient offer recorded", "detail":"A matching attempt was recorded but created no allocation offers.", "occurred_at":d.last_match_attempt_at} for d in no_matches)

    remaining_query = select(Donation).where(Donation.status == "partially_allocated", Donation.quantity_unit == "meals").order_by(Donation.collection_deadline).limit(limit)
    for d in db.scalars(remaining_query).all():
        committed = db.scalar(select(func.coalesce(func.sum(Allocation.allocated_quantity),0)).where(Allocation.donation_id == d.id, Allocation.status.in_(DONATION_COMMITTED_STATUSES))) or 0
        if d.quantity - committed > 0:
            issues.append({"issue_type":"unallocated_remainder", "reference_id":d.id, "title":"Donation has unallocated meals", "detail":f"{d.quantity - committed:g} meals remain unallocated.", "occurred_at":d.updated_at})

    expired = db.scalars(select(Allocation).where(Allocation.status == "expired").order_by(Allocation.responded_at.desc()).limit(limit)).all()
    issues.extend({"issue_type":"offer_expired", "reference_id":a.id, "title":"Offer expired without response", "detail":f"An offer for {a.allocated_quantity:g} meals expired.", "occurred_at":a.responded_at} for a in expired)
    delayed = db.execute(select(Pickup, Donation).join(Donation, Donation.id == Pickup.donation_id).where(Pickup.status.in_(ACTIVE_PICKUP_STATUSES), Donation.collection_deadline < now).order_by(Donation.collection_deadline).limit(limit)).all()
    issues.extend({"issue_type":"pickup_past_deadline", "reference_id":p.id, "title":"Pickup remains active past deadline", "detail":f"Pickup status: {p.status}.", "occurred_at":d.collection_deadline} for p,d in delayed)
    cancelled = db.scalars(select(Pickup).where(Pickup.status == "cancelled").order_by(Pickup.assigned_at.desc()).limit(limit)).all()
    issues.extend({"issue_type":"pickup_cancelled", "reference_id":p.id, "title":"Pickup assignment cancelled", "detail":p.additional_notes or "The volunteer pickup assignment was cancelled.", "occurred_at":p.assigned_at} for p in cancelled)
    report_rows = db.execute(select(PickupEvent, Pickup).join(Pickup, Pickup.id == PickupEvent.pickup_id).where(PickupEvent.event_type == "issue_reported").order_by(PickupEvent.created_at.desc()).limit(limit)).all()
    issues.extend({"issue_type":"volunteer_issue", "reference_id":p.id, "title":"Volunteer issue reported", "detail":event.description, "occurred_at":event.created_at} for event,p in report_rows)

    reject_rate = select(Allocation.recipient_id.label("recipient_id"), func.sum(case((Allocation.status == "rejected", 1), else_=0)).label("rejected"), func.count(Allocation.id).label("decided")).where(Allocation.status.in_(("accepted", "pickup_in_progress", "delivered", "rejected"))).group_by(Allocation.recipient_id).having(func.count(Allocation.id) >= 3)
    for recipient_id, rejected, decided in db.execute(reject_rate).all():
        ratio = rejected / decided if decided else 0
        if ratio >= .5:
            recipient = db.get(Recipient, recipient_id)
            issues.append({"issue_type":"high_rejection_rate", "reference_id":recipient_id, "title":"High allocation rejection rate", "detail":f"{recipient.organization_name if recipient else 'Recipient'} rejected {rejected} of {decided} decided offers ({ratio:.0%}).", "occurred_at":None})
    issues.sort(key=lambda item: (item["occurred_at"] is not None, _as_utc(item["occurred_at"]).timestamp() if item["occurred_at"] is not None else 0), reverse=True)
    return issues[:limit]
