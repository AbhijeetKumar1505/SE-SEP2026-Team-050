"""reassignment window is 7 days after the Inactive flag (SCRUM-160)

The seed data gave the reassignment_needed window 504 hours (21 days), but the escalation rule counts
it from the Inactive flag, which comes 14 days in: "7 days later it becomes Reassignment needed"
(Milestone 2 design, C4 and C11). Only the seeded value changes; a value IIC chose is kept.

Revision ID: 1768d4ed2428
Revises: 5243b0d97aef
Create Date: 2026-11-29 15:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1768d4ed2428'
down_revision = '5243b0d97aef'
branch_labels = None
depends_on = None

timing_window = sa.table('timing_window', sa.column('rule_name', sa.String), sa.column('hours', sa.Integer))


def _set_hours(old, new):
    op.execute(
        timing_window.update()
        .where(timing_window.c.rule_name == 'reassignment_needed', timing_window.c.hours == old)
        .values(hours=new)
    )


def upgrade():
    _set_hours(504, 168)


def downgrade():
    _set_hours(168, 504)
