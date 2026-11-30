"""Add explicit allocation acceptance timestamp for analytics.

Revision ID: 20261202_0005
Revises: 20261201_0004
"""
from alembic import op
import sqlalchemy as sa

revision = "20261202_0005"
down_revision = "20261201_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("allocations", sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_allocations_accepted_at", "allocations", ["accepted_at"])
    op.create_index("ix_pickups_delivered_at", "pickups", ["delivered_at"])
    op.add_column("donations", sa.Column("last_match_attempt_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_donations_last_match_attempt_at", "donations", ["last_match_attempt_at"])


def downgrade() -> None:
    op.drop_index("ix_donations_last_match_attempt_at", table_name="donations")
    op.drop_column("donations", "last_match_attempt_at")
    op.drop_index("ix_pickups_delivered_at", table_name="pickups")
    op.drop_index("ix_allocations_accepted_at", table_name="allocations")
    op.drop_column("allocations", "accepted_at")
