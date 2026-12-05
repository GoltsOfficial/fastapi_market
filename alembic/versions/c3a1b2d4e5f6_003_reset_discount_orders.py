"""003: password reset, discount_percent, orders, order_items

Revision ID: c3a1b2d4e5f6
Revises: 7eb3d68a7a0b
Create Date: 2026-12-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3a1b2d4e5f6"
down_revision: Union[str, None] = "7eb3d68a7a0b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # users: токен сброса пароля
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("password_reset_token", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("password_reset_expires", sa.DateTime(), nullable=True))
        batch.create_index("ix_users_password_reset_token", ["password_reset_token"])

    # products: скидка
    with op.batch_alter_table("products") as batch:
        batch.add_column(
            sa.Column("discount_percent", sa.Integer(), server_default="0", nullable=False)
        )

    # orders
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("total_amount", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=50), server_default="pending", nullable=False),
        sa.Column("yookassa_payment_id", sa.String(length=100), nullable=True, index=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
    )

    # order_items
    op.create_table(
        "order_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id"), nullable=False, index=True),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey("products.id"), nullable=True),
        sa.Column("product_name", sa.String(length=200), nullable=False),
        sa.Column("unit_price", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("discount_percent", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_table("order_items")
    op.drop_table("orders")
    with op.batch_alter_table("products") as batch:
        batch.drop_column("discount_percent")
    with op.batch_alter_table("users") as batch:
        batch.drop_index("ix_users_password_reset_token")
        batch.drop_column("password_reset_expires")
        batch.drop_column("password_reset_token")
