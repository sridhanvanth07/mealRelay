"""Add demo providers and donations.

Revision ID: 20261130_0002
Revises: 20261130_0001
Create Date: 2026-11-30
"""
from datetime import datetime, timedelta, timezone
from uuid import UUID

from alembic import op
import sqlalchemy as sa

revision = "20261130_0002"
down_revision = "20261130_0001"
branch_labels = None
depends_on = None

DEMO_PROVIDER_ID = UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01001")


def upgrade() -> None:
    op.create_table(
        "providers",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("organization_name", sa.String(160), nullable=False),
        sa.Column("contact_name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("phone", sa.String(32), nullable=False),
        sa.Column("pickup_address", sa.String(500), nullable=False),
        sa.Column("demo_identity", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "donations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("provider_id", sa.Uuid(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("food_name", sa.String(160), nullable=False),
        sa.Column("food_category", sa.String(40), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("quantity_unit", sa.String(32), nullable=False),
        sa.Column("preparation_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pickup_address", sa.String(500), nullable=False),
        sa.Column("latitude", sa.Float()),
        sa.Column("longitude", sa.Float()),
        sa.Column("collection_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("additional_notes", sa.Text()),
        sa.Column("input_method", sa.String(12), nullable=False),
        sa.Column("language_code", sa.String(8)),
        sa.Column("status", sa.String(20), nullable=False, server_default="available"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("quantity > 0", name="ck_donations_quantity_positive"),
        sa.CheckConstraint("input_method IN ('voice', 'manual')", name="ck_donations_input_method"),
        sa.CheckConstraint("status IN ('available', 'cancelled')", name="ck_donations_status"),
    )
    op.create_index("ix_donations_provider_created", "donations", ["provider_id", "created_at"])

    now = datetime.now(timezone.utc)
    op.bulk_insert(
        sa.table(
            "providers",
            sa.column("id", sa.Uuid(as_uuid=True)),
            sa.column("organization_name", sa.String),
            sa.column("contact_name", sa.String),
            sa.column("email", sa.String),
            sa.column("phone", sa.String),
            sa.column("pickup_address", sa.String),
            sa.column("demo_identity", sa.Boolean),
            sa.column("created_at", sa.DateTime(timezone=True)),
        ),
        [{
            "id": DEMO_PROVIDER_ID,
            "organization_name": "Green Leaf Kitchen",
            "contact_name": "Demo Provider",
            "email": "demo-provider@mealrelay.local",
            "phone": "+91 90000 00000",
            "pickup_address": "12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
            "demo_identity": True,
            "created_at": now,
        }],
    )
    demo_rows = sa.table(
        "donations",
        sa.column("id", sa.Uuid(as_uuid=True)), sa.column("provider_id", sa.Uuid(as_uuid=True)),
        sa.column("food_name", sa.String), sa.column("food_category", sa.String),
        sa.column("quantity", sa.Float), sa.column("quantity_unit", sa.String),
        sa.column("preparation_at", sa.DateTime(timezone=True)), sa.column("pickup_address", sa.String),
        sa.column("collection_deadline", sa.DateTime(timezone=True)), sa.column("input_method", sa.String),
        sa.column("language_code", sa.String), sa.column("status", sa.String),
        sa.column("created_at", sa.DateTime(timezone=True)), sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(demo_rows, [
        {"id": UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01011"), "provider_id": DEMO_PROVIDER_ID,
         "food_name": "Rice and sambar", "food_category": "cooked_meal", "quantity": 40,
         "quantity_unit": "meals", "preparation_at": now - timedelta(minutes=45),
         "pickup_address": "12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
         "collection_deadline": now + timedelta(hours=4), "input_method": "manual", "language_code": None,
         "status": "available", "created_at": now - timedelta(minutes=20), "updated_at": now - timedelta(minutes=20)},
        {"id": UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01012"), "provider_id": DEMO_PROVIDER_ID,
         "food_name": "Fresh idli", "food_category": "cooked_meal", "quantity": 24,
         "quantity_unit": "meals", "preparation_at": now - timedelta(hours=2),
         "pickup_address": "12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
         "collection_deadline": now + timedelta(hours=2), "input_method": "manual", "language_code": None,
         "status": "available", "created_at": now - timedelta(hours=1), "updated_at": now - timedelta(hours=1)},
        {"id": UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01013"), "provider_id": DEMO_PROVIDER_ID,
         "food_name": "Vegetable pulao", "food_category": "cooked_meal", "quantity": 18,
         "quantity_unit": "meals", "preparation_at": now - timedelta(days=2),
         "pickup_address": "12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
         "collection_deadline": now - timedelta(days=2) + timedelta(hours=3), "input_method": "manual", "language_code": None,
         "status": "cancelled", "created_at": now - timedelta(days=2), "updated_at": now - timedelta(days=2)},
    ])


def downgrade() -> None:
    op.drop_index("ix_donations_provider_created", table_name="donations")
    op.drop_table("donations")
    op.drop_table("providers")
