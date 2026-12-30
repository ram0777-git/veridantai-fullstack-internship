"""Add support requests and their reply history."""
import sqlalchemy as sa
from alembic import op

revision = "day9_tickets"
down_revision = "day8_login"
branch_labels = depends_on = None


def upgrade():
    op.create_table("tickets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("subject", sa.String(150), nullable=False),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), server_default="Open", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('Open','In Progress','Resolved')", name="ck_ticket_status"))
    op.create_index("ix_tickets_user_id", "tickets", ["user_id"])
    op.create_table("ticket_replies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_ticket_replies_ticket_id", "ticket_replies", ["ticket_id"])


def downgrade():
    op.drop_table("ticket_replies")
    op.drop_table("tickets")
