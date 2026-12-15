from typing import Annotated

from fastapi import Cookie, Depends
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import Conflict, Forbidden, NotAuthenticated
from app.core.security import read_access_token
from app.models import User
from app.schemas.common import PageParams

ACCESS_COOKIE = "access_token"

Db = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: Db, access_token: Annotated[str | None, Cookie(include_in_schema=False)] = None
) -> User:
    user_id = read_access_token(access_token) if access_token else None
    user = db.get(User, user_id) if user_id else None
    # Checked on every request, so deactivating someone takes effect immediately.
    if user is None or not user.is_active:
        raise NotAuthenticated("Sign in to continue.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_manager(user: CurrentUser) -> User:
    if not user.is_manager:
        raise Forbidden("Only a manager can do this.")
    return user


CurrentManager = Annotated[User, Depends(get_current_manager)]


def paginate(db: Session, query, params: PageParams) -> dict:
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    rows = db.scalars(query.limit(params.page_size).offset((params.page - 1) * params.page_size))
    return {
        "items": rows.all(),
        "total": total,
        "page": params.page,
        "page_size": params.page_size,
    }


def contains(value: str) -> str:
    """LIKE pattern with the user's own % and _ treated as plain characters."""
    escaped = value.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def commit_unique(db: Session, messages: dict[str, str]) -> None:
    """Commit, turning a unique-key violation into a message for the right form field.

    The database decides, so two people saving the same SKU at once is also covered.
    """
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        for column, message in messages.items():
            if f"_{column}'" in str(exc.orig):
                raise Conflict(message, {"fields": {column: message}}, code="duplicate") from exc
        raise
