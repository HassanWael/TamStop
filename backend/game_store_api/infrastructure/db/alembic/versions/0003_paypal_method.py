"""add 'paypal' to the payment_method enum

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-25

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ALTER TYPE ... ADD VALUE cannot run inside a transaction on older Postgres,
    # so use an autocommit block to be safe across versions.
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE payment_method ADD VALUE IF NOT EXISTS 'paypal'")


def downgrade() -> None:
    # Postgres has no DROP VALUE for enums; removing 'paypal' would require
    # recreating the type. Intentionally a no-op.
    pass
