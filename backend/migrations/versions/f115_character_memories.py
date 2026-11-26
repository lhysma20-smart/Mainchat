"""캐릭터별 장기 대화 기억을 저장합니다."""
from alembic import op
import sqlalchemy as sa


revision = 'f115_character_memories'
down_revision = 'e114_art_preview_range'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'character_memories',
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('place_id', sa.String(20), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('summary_through', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('user_id', 'place_id'),
    )


def downgrade():
    op.drop_table('character_memories')
