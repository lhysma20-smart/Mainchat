"""Replace role-based matching with saved flower AI counselor sessions."""
from alembic import op
import sqlalchemy as sa


revision = 'g119_ai_counselors'
down_revision = 'g118_counseling_rooms'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'ai_counselor_sessions',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('counselor_id', sa.String(24), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('summary_through', sa.Integer(), nullable=False),
        sa.Column('created', sa.Float(53), nullable=False),
        sa.Column('updated', sa.Float(53), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_ai_counselor_sessions_user_id', 'ai_counselor_sessions', ['user_id'])
    op.create_index('ix_ai_counselor_sessions_counselor_id', 'ai_counselor_sessions', ['counselor_id'])
    op.create_index('ix_ai_counselor_sessions_status', 'ai_counselor_sessions', ['status'])
    op.create_table(
        'ai_counselor_messages',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('session_id', sa.String(36), sa.ForeignKey('ai_counselor_sessions.id'), nullable=False),
        sa.Column('request_id', sa.String(36), nullable=False),
        sa.Column('role', sa.String(16), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('created', sa.Float(53), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('session_id', 'request_id', 'role'),
    )
    op.create_index('ix_ai_counselor_messages_session_id', 'ai_counselor_messages', ['session_id'])


def downgrade():
    op.drop_index('ix_ai_counselor_messages_session_id', table_name='ai_counselor_messages')
    op.drop_table('ai_counselor_messages')
    op.drop_index('ix_ai_counselor_sessions_status', table_name='ai_counselor_sessions')
    op.drop_index('ix_ai_counselor_sessions_counselor_id', table_name='ai_counselor_sessions')
    op.drop_index('ix_ai_counselor_sessions_user_id', table_name='ai_counselor_sessions')
    op.drop_table('ai_counselor_sessions')
