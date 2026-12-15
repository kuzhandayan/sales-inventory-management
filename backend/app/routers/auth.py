from fastapi import APIRouter, Response
from sqlalchemy import select

from app.core.config import get_settings
from app.core.errors import NotAuthenticated
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.routers.deps import ACCESS_COOKIE, CurrentUser, Db
from app.schemas.user import LoginIn, SessionOut

router = APIRouter(prefix="/auth", tags=["auth"])

# Checked when the email is unknown, so both cases take the same time to answer.
_DUMMY_HASH = hash_password("not-a-real-password")


def _session(user: User) -> dict:
    return {"user": user, "approval_limit": get_settings().approval_limit}


@router.post("/login", response_model=SessionOut)
def login(data: LoginIn, response: Response, db: Db):
    user = db.scalar(select(User).where(User.email == data.email))
    password_ok = verify_password(data.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok or not user.is_active:
        raise NotAuthenticated("Email or password is incorrect.")

    settings = get_settings()
    # httponly: scripts on the page cannot read the token.
    # samesite=lax: other websites cannot send requests with it.
    response.set_cookie(
        ACCESS_COOKIE,
        create_access_token(user.id),
        max_age=settings.access_token_minutes * 60,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return _session(user)


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(ACCESS_COOKIE)


@router.get("/me", response_model=SessionOut)
def me(user: CurrentUser):
    return _session(user)
