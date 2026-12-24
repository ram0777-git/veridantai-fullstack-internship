from alembic import op
import sqlalchemy as sa

revision = "day7_roles"
down_revision = "day6_courses"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users",
        sa.Column(
            "role",
            sa.String(length=20),
            nullable=False,
            server_default="viewer"
        )
    )


def downgrade():
    op.drop_column("users", "role")
