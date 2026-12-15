from alembic import context

import app.models  # noqa: F401  registers every table on Base.metadata
from app.core.database import Base, UTCDateTime, engine


def render_item(type_, obj, autogen_context):
    """Write our own type as the MySQL type, so migrations never import app code."""
    if type_ == "type" and isinstance(obj, UTCDateTime):
        autogen_context.imports.add("from sqlalchemy.dialects import mysql")
        return "mysql.DATETIME(fsp=6)"
    return False


if context.is_offline_mode():
    raise SystemExit("Offline migrations are not set up. Run against a database.")

with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
        render_item=render_item,
    )
    with context.begin_transaction():
        context.run_migrations()
