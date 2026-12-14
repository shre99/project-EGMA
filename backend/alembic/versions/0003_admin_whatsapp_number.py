"""Add optional whatsapp_number column to admin_users."""

from alembic import op
import sqlalchemy as sa


revision = "0003_admin_whatsapp_number"
down_revision = "0002_password_reset_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admin_users",
        sa.Column("whatsapp_number", sa.String(length=20), nullable=True),
    )
    op.create_unique_constraint(
        "uq_admin_users_whatsapp_number",
        "admin_users",
        ["whatsapp_number"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_admin_users_whatsapp_number",
        "admin_users",
        type_="unique",
    )
    op.drop_column("admin_users", "whatsapp_number")
