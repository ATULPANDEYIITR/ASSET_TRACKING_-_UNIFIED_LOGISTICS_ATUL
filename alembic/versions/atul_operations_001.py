"""Create event automation and notification tables.

Revision ID: atul_operations_001
Revises: atul_realtime_001
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = "atul_operations_001"
down_revision = "atul_realtime_001"
branch_labels = None
depends_on = None

TABLES = (
    "assets",
    "audit_logs",
    "sync_records",
    "automation_rules",
    "events",
    "notifications",
)


def _ensure_index(name: str, table: str, columns: list[str], unique: bool = False):
    inspector = inspect(op.get_bind())
    indexes = {item["name"] for item in inspector.get_indexes(table)}
    if name not in indexes:
        op.create_index(name, table, columns, unique=unique)


def upgrade() -> None:
    existing_tables = set(inspect(op.get_bind()).get_table_names())

    if "automation_rules" not in existing_tables:
        op.create_table(
            "automation_rules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("event_type", sa.String(150), nullable=False),
            sa.Column("condition", sa.JSON(), nullable=True),
            sa.Column("action", sa.JSON(), nullable=True),
            sa.Column("severity", sa.String(50), nullable=False, server_default="info"),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("execution_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_executed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("name", name="uq_automation_rules_name"),
        )

    if "events" not in existing_tables:
        op.create_table(
            "events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("event_type", sa.String(150), nullable=False),
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("message", sa.Text(), nullable=True),
            sa.Column("severity", sa.String(50), nullable=False, server_default="info"),
            sa.Column("status", sa.String(50), nullable=False, server_default="open"),
            sa.Column("source", sa.String(255), nullable=True),
            sa.Column("asset_id", sa.Integer(), nullable=True),
            sa.Column("asset_code", sa.String(100), nullable=True),
            sa.Column("event_data", sa.JSON(), nullable=True),
            sa.Column("acknowledged", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("acknowledged_at", sa.DateTime(), nullable=True),
            sa.Column("resolved", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )

    if "notifications" not in existing_tables:
        op.create_table(
            "notifications",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("event_id", sa.Integer(), nullable=True),
            sa.Column("notification_type", sa.String(100), nullable=False, server_default="in_app"),
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("severity", sa.String(50), nullable=False, server_default="info"),
            sa.Column("read", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("read_at", sa.DateTime(), nullable=True),
            sa.Column("notification_data", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )

    _ensure_index("ix_automation_rules_event_type", "automation_rules", ["event_type"])
    _ensure_index("ix_automation_rules_enabled", "automation_rules", ["enabled"])
    _ensure_index("ix_events_event_type", "events", ["event_type"])
    _ensure_index("ix_events_severity", "events", ["severity"])
    _ensure_index("ix_events_status", "events", ["status"])
    _ensure_index("ix_events_source", "events", ["source"])
    _ensure_index("ix_events_asset_id", "events", ["asset_id"])
    _ensure_index("ix_events_asset_code", "events", ["asset_code"])
    _ensure_index("ix_events_created_at", "events", ["created_at"])
    _ensure_index("ix_notifications_event_id", "notifications", ["event_id"])
    _ensure_index("ix_notifications_severity", "notifications", ["severity"])
    _ensure_index("ix_notifications_read", "notifications", ["read"])
    _ensure_index("ix_notifications_created_at", "notifications", ["created_at"])

    # The trigger function is installed by atul_realtime_001. Recreate its
    # triggers after all event-related tables exist.
    for table in TABLES:
        trigger_name = f"atul_{table}_realtime_trigger"
        op.execute(f"DROP TRIGGER IF EXISTS {trigger_name} ON {table}")
        op.execute(
            f"""
            CREATE TRIGGER {trigger_name}
            AFTER INSERT OR UPDATE OR DELETE
            ON {table}
            FOR EACH ROW
            EXECUTE FUNCTION atul_realtime_notify();
            """
        )


def downgrade() -> None:
    # Keep operational tables and their data during downgrade. They may have
    # existed before this revision on databases initialized by the legacy
    # create_all_tables.py script.
    pass
