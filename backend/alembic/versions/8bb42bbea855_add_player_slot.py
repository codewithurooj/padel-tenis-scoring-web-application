"""add player slot

Revision ID: 8bb42bbea855
Revises: 005f55cc812a
Create Date: 2026-07-08 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8bb42bbea855'
down_revision: Union[str, None] = '005f55cc812a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Nullable first so any pre-existing rows (dev/staging only — this feature
    # predates any production launch) can be backfilled before the NOT NULL
    # constraint is applied (data-model.md).
    op.add_column('player', sa.Column('slot', sa.Integer(), nullable=True))
    op.execute(
        """
        UPDATE player
        SET slot = sub.rn
        FROM (
            SELECT id, ROW_NUMBER() OVER (PARTITION BY team_id ORDER BY id) - 1 AS rn
            FROM player
        ) AS sub
        WHERE player.id = sub.id
        """
    )
    op.alter_column('player', 'slot', nullable=False)


def downgrade() -> None:
    op.drop_column('player', 'slot')
