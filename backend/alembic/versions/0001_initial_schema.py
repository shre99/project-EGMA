"""Create the initial EGMA API schema."""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "admin_users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(length=80), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("username", name="uq_admin_users_username"),
    )
    op.create_table(
        "admin_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("admin_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("csrf_token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["admin_id"], ["admin_users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_admin_sessions_admin_expires", "admin_sessions", ["admin_id", "expires_at"])
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.String(length=32), nullable=False),
        sa.Column("lens_type", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("store", sa.String(length=120), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "lens_type IN ('Single Vision', 'Progressive', 'Bifocal', 'Office')",
            name="ck_orders_lens_type",
        ),
        sa.CheckConstraint(
            "status IN ('New', 'Processing', 'Dispatched', 'Delivered', 'Cancelled')",
            name="ck_orders_status",
        ),
        sa.UniqueConstraint("order_id"),
    )
    op.create_index("ix_orders_order_id", "orders", ["order_id"])
    op.create_index("ix_orders_status", "orders", ["status"])
    op.create_index("ix_orders_lens_type", "orders", ["lens_type"])
    op.create_index("ix_orders_store", "orders", ["store"])
    op.create_index("ix_orders_timestamp", "orders", ["timestamp"])
    op.create_table(
        "order_status_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("old_status", sa.String(length=20), nullable=True),
        sa.Column("new_status", sa.String(length=20), nullable=False),
        sa.Column("changed_by", sa.Integer(), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["changed_by"], ["admin_users.id"]),
    )
    op.create_index(
        "ix_order_status_history_order_changed",
        "order_status_history",
        ["order_id", "changed_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_order_status_history_order_changed", table_name="order_status_history")
    op.drop_table("order_status_history")
    op.drop_index("ix_orders_timestamp", table_name="orders")
    op.drop_index("ix_orders_store", table_name="orders")
    op.drop_index("ix_orders_lens_type", table_name="orders")
    op.drop_index("ix_orders_status", table_name="orders")
    op.drop_index("ix_orders_order_id", table_name="orders")
    op.drop_table("orders")
    op.drop_index("ix_admin_sessions_admin_expires", table_name="admin_sessions")
    op.drop_table("admin_sessions")
    op.drop_table("admin_users")
