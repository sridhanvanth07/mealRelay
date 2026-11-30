"""Initial empty schema baseline for Module 0.

Revision ID: 20261130_0001
Revises:
Create Date: 2026-11-30
"""
revision = "20261130_0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    """Start with no domain tables; later modules add versioned schema changes."""

def downgrade() -> None:
    """Nothing to remove from the initial empty schema."""
