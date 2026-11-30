"""Add volunteers, pickup assignments, and chronological pickup events.

Revision ID: 20261201_0004
Revises: 20261130_0003
"""
from alembic import op
import sqlalchemy as sa

revision = "20261201_0004"
down_revision = "20261130_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "volunteers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=False),
        sa.Column("address", sa.String(length=500), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("max_pickup_distance_km", sa.Float(), nullable=False),
        sa.Column("availability_status", sa.String(length=20), server_default="available", nullable=False),
        sa.Column("max_simultaneous_assignments", sa.Integer(), server_default="1", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("demo_identity", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("max_pickup_distance_km > 0", name="ck_volunteers_distance_positive"),
        sa.CheckConstraint("max_simultaneous_assignments > 0", name="ck_volunteers_assignment_limit_positive"),
        sa.CheckConstraint("availability_status IN ('available', 'unavailable')", name="ck_volunteers_availability"),
        sa.CheckConstraint("(latitude IS NULL AND longitude IS NULL) OR (latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)", name="ck_volunteers_coordinates"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_volunteers_email"),
    )
    op.create_table(
        "pickups",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("allocation_id", sa.Uuid(), nullable=False),
        sa.Column("donation_id", sa.Uuid(), nullable=False),
        sa.Column("volunteer_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=24), server_default="assigned", nullable=False),
        sa.Column("code_nonce", sa.String(length=36), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider_code_hash", sa.String(length=64), nullable=False),
        sa.Column("recipient_code_hash", sa.String(length=64), nullable=True),
        sa.Column("pickup_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivery_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("additional_notes", sa.Text(), nullable=True),
        sa.CheckConstraint("status IN ('assigned', 'at_pickup', 'food_collected', 'delivered', 'cancelled', 'issue_reported')", name="ck_pickups_status"),
        sa.ForeignKeyConstraint(["allocation_id"], ["allocations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["donation_id"], ["donations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["volunteer_id"], ["volunteers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("allocation_id", name="uq_pickups_allocation_id"),
    )
    op.create_index("ix_pickups_volunteer_status", "pickups", ["volunteer_id", "status"])
    op.create_index("ix_pickups_status_assigned", "pickups", ["status", "assigned_at"])
    op.create_table(
        "pickup_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("pickup_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["pickup_id"], ["pickups.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_pickup_events_pickup_created", "pickup_events", ["pickup_id", "created_at"])

    recipients = sa.table(
        "volunteers",
        sa.column("id", sa.Uuid()), sa.column("name", sa.String()), sa.column("email", sa.String()),
        sa.column("phone", sa.String()), sa.column("address", sa.String()), sa.column("latitude", sa.Float()),
        sa.column("longitude", sa.Float()), sa.column("max_pickup_distance_km", sa.Float()),
        sa.column("availability_status", sa.String()), sa.column("max_simultaneous_assignments", sa.Integer()),
        sa.column("is_active", sa.Boolean()), sa.column("demo_identity", sa.Boolean()),
    )
    op.bulk_insert(recipients, [
        {"id":"50000000-0000-4000-8000-000000000001", "name":"Arun Kumar", "email":"arun.volunteer@mealrelay.local", "phone":"+91 90000 55501", "address":"Mylapore, Chennai", "latitude":13.0330, "longitude":80.2690, "max_pickup_distance_km":18, "availability_status":"available", "max_simultaneous_assignments":2, "is_active":True, "demo_identity":True},
        {"id":"50000000-0000-4000-8000-000000000002", "name":"Meera Ravi", "email":"meera.volunteer@mealrelay.local", "phone":"+91 90000 55502", "address":"T. Nagar, Chennai", "latitude":13.0418, "longitude":80.2341, "max_pickup_distance_km":15, "availability_status":"available", "max_simultaneous_assignments":1, "is_active":True, "demo_identity":True},
        {"id":"50000000-0000-4000-8000-000000000003", "name":"Karthik S", "email":"karthik.volunteer@mealrelay.local", "phone":"+91 90000 55503", "address":"Adyar, Chennai", "latitude":13.0067, "longitude":80.2570, "max_pickup_distance_km":22, "availability_status":"available", "max_simultaneous_assignments":2, "is_active":True, "demo_identity":True},
    ])


def downgrade() -> None:
    op.drop_index("ix_pickup_events_pickup_created", table_name="pickup_events")
    op.drop_table("pickup_events")
    op.drop_index("ix_pickups_status_assigned", table_name="pickups")
    op.drop_index("ix_pickups_volunteer_status", table_name="pickups")
    op.drop_table("pickups")
    op.drop_table("volunteers")
