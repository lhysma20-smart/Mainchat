"""Add two-person counseling rooms and messages."""
from alembic import op
import sqlalchemy as sa

revision = 'g118_counseling_rooms'
down_revision = 'f117_post_comments'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'counseling_rooms',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('counselor_id', sa.String(36), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('guest_id', sa.String(36), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('counselor_diary_id', sa.String(36), sa.ForeignKey('diaries.id'), nullable=True),
        sa.Column('guest_diary_id', sa.String(36), sa.ForeignKey('diaries.id'), nullable=True),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('created', sa.Float(53), nullable=False),
        sa.Column('updated', sa.Float(53), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_counseling_rooms_counselor_id', 'counseling_rooms', ['counselor_id'])
    op.create_index('ix_counseling_rooms_guest_id', 'counseling_rooms', ['guest_id'])
    op.create_index('ix_counseling_rooms_status', 'counseling_rooms', ['status'])
    op.create_table(
        'counseling_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('room_id', sa.String(36), sa.ForeignKey('counseling_rooms.id'), nullable=False),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('created', sa.Float(53), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_counseling_messages_room_id', 'counseling_messages', ['room_id'])
    op.create_index('ix_counseling_messages_user_id', 'counseling_messages', ['user_id'])


def downgrade():
    op.drop_index('ix_counseling_messages_user_id', table_name='counseling_messages')
    op.drop_index('ix_counseling_messages_room_id', table_name='counseling_messages')
    op.drop_table('counseling_messages')
    op.drop_index('ix_counseling_rooms_status', table_name='counseling_rooms')
    op.drop_index('ix_counseling_rooms_guest_id', table_name='counseling_rooms')
    op.drop_index('ix_counseling_rooms_counselor_id', table_name='counseling_rooms')
    op.drop_table('counseling_rooms')
