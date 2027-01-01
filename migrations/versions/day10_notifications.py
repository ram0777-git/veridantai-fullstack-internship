"""Owner notifications and resolution timestamps."""
from alembic import op
import sqlalchemy as sa

revision = "day10_notifications"
down_revision = "day9_tickets"
branch_labels = depends_on = None


def upgrade():
    op.add_column("tickets", sa.Column("resolved_at", sa.DateTime(timezone=True)))
    # A later reply can change updated_at without changing the resolution time.
    op.execute("""UPDATE tickets SET resolved_at = (
        SELECT MAX(created_at) FROM audit_logs
        WHERE record_type = 'ticket' AND record_id = tickets.id
        AND action = 'status_change' AND created_at >= tickets.created_at
    ) WHERE status = 'Resolved'""")
    op.create_table("notifications",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("ticket_id", sa.Integer, sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("text", sa.String(160), nullable=False),
        sa.Column("is_read", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_notice_owner_time", "notifications", ["user_id", "created_at", "id"])
    op.create_index("ix_notice_owner_read", "notifications", ["user_id", "is_read"])


def downgrade():
    op.drop_table("notifications")
    op.drop_column("tickets", "resolved_at")
