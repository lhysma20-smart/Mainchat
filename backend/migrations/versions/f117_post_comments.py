"""작품 피드 댓글을 추가합니다."""
from alembic import op
import sqlalchemy as sa


revision = 'f117_post_comments'
down_revision = 'f116_community_posts'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'post_comments',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('post_id', sa.String(36), sa.ForeignKey('shared_posts.id'), nullable=False),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('author_name', sa.String(40), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('created', sa.Float(53), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_post_comments_post_id', 'post_comments', ['post_id'])
    op.create_index('ix_post_comments_user_id', 'post_comments', ['user_id'])


def downgrade():
    op.drop_index('ix_post_comments_user_id', table_name='post_comments')
    op.drop_index('ix_post_comments_post_id', table_name='post_comments')
    op.drop_table('post_comments')
