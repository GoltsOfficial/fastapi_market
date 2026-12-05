"""004: delivery_status, address, tracking, updated_at

Revision ID: d4e5f6a7b8c9
Revises: c3a1b2d4e5f6
Create Date: 2026-12-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, None] = "c3a1b2d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("orders") as batch:
        batch.add_column(
            sa.Column("delivery_status", sa.String(50), server_default="awaiting", nullable=False)
        )
        batch.add_column(sa.Column("shipping_address", sa.String(500), server_default="", nullable=False))
        batch.add_column(sa.Column("tracking_number", sa.String(100), server_default="", nullable=False))
        batch.add_column(sa.Column("delivery_comment", sa.String(500), server_default="", nullable=False))
        batch.add_column(sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("orders") as batch:
        batch.drop_column("updated_at")
        batch.drop_column("delivery_comment")
        batch.drop_column("tracking_number")
        batch.drop_column("shipping_address")
        batch.drop_column("delivery_status")
