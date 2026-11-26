"""작품 공유 피드와 계정별 반응을 추가합니다."""
from alembic import op
import sqlalchemy as sa


revision = 'f116_community_posts'
down_revision = 'f115_character_memories'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'shared_posts',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('diary_id', sa.String(36), sa.ForeignKey('diaries.id'), nullable=False),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('title', sa.String(160), nullable=False),
        sa.Column('caption', sa.Text(), nullable=False),
        sa.Column('author_name', sa.String(40), nullable=False),
        sa.Column('anonymous', sa.Boolean(), nullable=False),
        sa.Column('created', sa.Float(53), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('diary_id'),
    )
    op.create_index('ix_shared_posts_diary_id', 'shared_posts', ['diary_id'])
    op.create_index('ix_shared_posts_user_id', 'shared_posts', ['user_id'])
    op.create_table(
        'post_reactions',
        sa.Column('post_id', sa.String(36), sa.ForeignKey('shared_posts.id'), nullable=False),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('reaction', sa.String(12), nullable=False),
        sa.Column('created', sa.Float(53), nullable=False),
        sa.PrimaryKeyConstraint('post_id', 'user_id'),
    )


def downgrade():
    op.drop_table('post_reactions')
    op.drop_index('ix_shared_posts_user_id', table_name='shared_posts')
    op.drop_index('ix_shared_posts_diary_id', table_name='shared_posts')
    op.drop_table('shared_posts')
