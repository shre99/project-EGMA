"""Add password reset tokens table."""

from alembic import op
import sqlalchemy as sa


revision = "0002_password_reset_tokens"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("admin_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["admin_id"], ["admin_users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index(
        "ix_password_reset_tokens_admin_expires",
        "password_reset_tokens",
        ["admin_id", "expires_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_password_reset_tokens_admin_expires",
        table_name="password_reset_tokens",
    )
    op.drop_table("password_reset_tokens")
