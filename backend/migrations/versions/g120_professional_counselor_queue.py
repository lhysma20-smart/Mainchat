"""Assign counseling rooms to configured flower counselor accounts."""
from alembic import op
import sqlalchemy as sa


revision = 'g120_professional_counselor_queue'
down_revision = 'g119_ai_counselors'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('counseling_rooms', sa.Column('counselor_key', sa.String(24), nullable=True))
    op.create_index('ix_counseling_rooms_counselor_key', 'counseling_rooms', ['counselor_key'])


def downgrade():
    op.drop_index('ix_counseling_rooms_counselor_key', table_name='counseling_rooms')
    op.drop_column('counseling_rooms', 'counselor_key')
