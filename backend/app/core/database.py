from collections.abc import Iterator
from datetime import UTC, datetime

from sqlalchemy import MetaData, create_engine
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

from app.core.config import get_settings

# READ COMMITTED: after waiting for a row lock we always see the latest stock,
# and MySQL takes fewer gap locks than under its default REPEATABLE READ.
engine = create_engine(
    get_settings().database_url,
    pool_pre_ping=True,
    isolation_level="READ COMMITTED",
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    # Fixed constraint names keep Alembic migrations predictable.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class UTCDateTime(TypeDecorator):
    """MySQL DATETIME has no timezone, so store UTC and hand back aware values.

    fsp=6 keeps microseconds. Plain DATETIME rounds to the nearest second, which can
    move "now" into the future and make a new email look like it is not due yet.
    """

    impl = DATETIME(fsp=6)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        return value.astimezone(UTC).replace(tzinfo=None) if value else None

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        return value.replace(tzinfo=UTC) if value else None


def utc_now() -> datetime:
    return datetime.now(UTC)


def get_db() -> Iterator[Session]:
    """One session per request. Anything not committed is rolled back on close."""
    with SessionLocal() as db:
        yield db
