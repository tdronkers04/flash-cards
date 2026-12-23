"""baseline

Revision ID: d654cb5ccc3c
Revises:
Create Date: 2026-12-22 14:57:10.364173
"""

from collections.abc import Sequence

revision: str = "d654cb5ccc3c"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
