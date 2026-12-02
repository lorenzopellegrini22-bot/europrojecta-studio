"""Temi di interesse per cliente (edilizia scolastica, strade, digitale…) e «solo questi temi».

Revision ID: 0030
Revises: 0029
Create Date: 2026-12-02 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0030"
down_revision: str | None = "0029"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "azienda", sa.Column("temi_interesse", postgresql.ARRAY(sa.Text()), nullable=True)
    )
    op.add_column(
        "azienda",
        sa.Column("solo_temi", sa.Boolean(), server_default="false", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("azienda", "solo_temi")
    op.drop_column("azienda", "temi_interesse")
