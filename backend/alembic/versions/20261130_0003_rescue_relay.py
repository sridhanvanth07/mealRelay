"""Add recipients and allocation offers for the Rescue Relay engine.

Revision ID: 20261130_0003
Revises: 20261130_0002
Create Date: 2026-11-30
"""
from uuid import UUID

from alembic import op
import sqlalchemy as sa

revision = "20261130_0003"
down_revision = "20261130_0002"
branch_labels = None
depends_on = None

DEMO_PROVIDER_ID = UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01001")
PRE_RELAY_DONATION_STATUS_CHECK = "status IN ('available', 'cancelled')"
RELAY_DONATION_STATUS_CHECK = (
    "status IN ('available', 'matched', 'partially_allocated', 'accepted', "
    "'pickup_in_progress', 'delivered', 'cancelled')"
)


def upgrade() -> None:
    op.add_column("donations", sa.Column("allocation_cycle", sa.Integer(), nullable=False, server_default="0"))
    # Revision 0002 already created this named check with only the original
    # statuses. Replace its definition to allow the Rescue Relay lifecycle.
    op.drop_constraint("ck_donations_status", "donations", type_="check")
    op.create_check_constraint("ck_donations_status", "donations", RELAY_DONATION_STATUS_CHECK)
    op.execute(sa.text(
        "UPDATE donations SET latitude = 13.0418, longitude = 80.2341 "
        "WHERE provider_id = :provider_id AND latitude IS NULL AND longitude IS NULL"
    ).bindparams(provider_id=DEMO_PROVIDER_ID))

    op.create_table(
        "recipients",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("organization_name", sa.String(160), nullable=False),
        sa.Column("contact_name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("phone", sa.String(32), nullable=False),
        sa.Column("address", sa.String(500), nullable=False),
        sa.Column("latitude", sa.Float()),
        sa.Column("longitude", sa.Float()),
        sa.Column("accepted_food_categories", sa.JSON(), nullable=False),
        sa.Column("max_receiving_capacity_meals", sa.Float(), nullable=False),
        sa.Column("max_pickup_distance_km", sa.Float(), nullable=False),
        sa.Column("availability_status", sa.String(20), nullable=False, server_default="accepting"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("demo_identity", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("max_receiving_capacity_meals > 0", name="ck_recipients_capacity_positive"),
        sa.CheckConstraint("max_pickup_distance_km > 0", name="ck_recipients_distance_positive"),
        sa.CheckConstraint("availability_status IN ('accepting', 'unavailable')", name="ck_recipients_availability"),
        sa.CheckConstraint("(latitude IS NULL AND longitude IS NULL) OR (latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)", name="ck_recipients_coordinates"),
    )
    op.create_table(
        "allocations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("donation_id", sa.Uuid(as_uuid=True), sa.ForeignKey("donations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipient_id", sa.Uuid(as_uuid=True), sa.ForeignKey("recipients.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("allocated_quantity", sa.Float(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="offered"),
        sa.Column("offered_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("response_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True)),
        sa.Column("additional_notes", sa.Text()),
        sa.Column("cycle_number", sa.Integer(), nullable=False),
        sa.UniqueConstraint("donation_id", "recipient_id", "cycle_number", name="uq_allocation_recipient_cycle"),
        sa.CheckConstraint("allocated_quantity > 0", name="ck_allocation_quantity_positive"),
        sa.CheckConstraint("cycle_number > 0", name="ck_allocation_cycle_positive"),
        sa.CheckConstraint("status IN ('offered', 'accepted', 'rejected', 'expired', 'pickup_in_progress', 'delivered', 'cancelled')", name="ck_allocation_status"),
    )
    op.create_index("ix_allocations_donation_status", "allocations", ["donation_id", "status"])
    op.create_index("ix_allocations_recipient_status", "allocations", ["recipient_id", "status"])
    op.create_index("ix_allocations_expiry", "allocations", ["status", "response_deadline"])

    op.execute("""
        INSERT INTO recipients (id, organization_name, contact_name, email, phone, address, latitude, longitude,
            accepted_food_categories, max_receiving_capacity_meals, max_pickup_distance_km,
            availability_status, is_active, demo_identity) VALUES
        ('6a99097a-9eb9-44a2-850b-229a9d4d0001', 'Annai Illam Community Kitchen', 'Demo Coordinator A',
            'annai-kitchen@mealrelay.local', '+91 90000 10001', '4 Teynampet Main Road, Chennai, Tamil Nadu 600018',
            13.0401, 80.2402, '["cooked_meal", "rice_grains", "curry"]'::json, 40, 12, 'accepting', true, true),
        ('6a99097a-9eb9-44a2-850b-229a9d4d0002', 'Thozhamai Food Collective', 'Demo Coordinator B',
            'thozhamai@mealrelay.local', '+91 90000 10002', '18 Triplicane High Road, Chennai, Tamil Nadu 600005',
            13.0588, 80.2750, '["cooked_meal", "bakery", "produce", "curry"]'::json, 60, 20, 'accepting', true, true),
        ('6a99097a-9eb9-44a2-850b-229a9d4d0003', 'Little Plates Foundation', 'Demo Coordinator C',
            'little-plates@mealrelay.local', '+91 90000 10003', '22 Gandhi Nagar, Adyar, Chennai, Tamil Nadu 600020',
            13.0067, 80.2572, '["cooked_meal", "rice_grains"]'::json, 25, 10, 'accepting', true, true),
        ('6a99097a-9eb9-44a2-850b-229a9d4d0004', 'Sunrise Neighbourhood Kitchen', 'Demo Coordinator D',
            'sunrise-kitchen@mealrelay.local', '+91 90000 10004', '9 Saidapet West, Chennai, Tamil Nadu 600015',
            13.0213, 80.2255, '["cooked_meal", "rice_grains", "curry", "bakery"]'::json, 50, 15, 'accepting', true, true)
    """)


def downgrade() -> None:
    op.drop_index("ix_allocations_expiry", table_name="allocations")
    op.drop_index("ix_allocations_recipient_status", table_name="allocations")
    op.drop_index("ix_allocations_donation_status", table_name="allocations")
    op.drop_table("allocations")
    op.drop_table("recipients")
    op.execute("UPDATE donations SET status = 'available' WHERE status NOT IN ('available', 'cancelled')")
    op.drop_constraint("ck_donations_status", "donations", type_="check")
    op.create_check_constraint("ck_donations_status", "donations", PRE_RELAY_DONATION_STATUS_CHECK)
    op.drop_column("donations", "allocation_cycle")
