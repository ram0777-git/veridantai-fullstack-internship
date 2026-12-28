"""Persist per-email login windows across workers and restarts."""
from alembic import op
import sqlalchemy as sa

revision = "day8_login"
down_revision = "day8_audit"
branch_labels = depends_on = None


def upgrade():
    op.create_table("login_windows",
        sa.Column("email_key", sa.String(64), primary_key=True),
        sa.Column("failures", sa.JSON(), nullable=False),
        sa.Column("blocked_until", sa.Float(), nullable=False))


def downgrade():
    op.drop_table("login_windows")
