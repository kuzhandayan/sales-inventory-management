from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field

from app.models import Role
from app.schemas.common import ReadModel, text


def _check_password(value: str) -> str:
    if len(value.encode()) > 72:
        raise ValueError("Use at most 72 characters")
    return value


Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, Field(min_length=8), AfterValidator(_check_password)]


class LoginIn(BaseModel):
    email: Email
    password: str


class UserCreate(BaseModel):
    name: text(100)
    email: Email
    password: NewPassword
    role: Role = Role.SALES


class UserUpdate(BaseModel):
    name: text(100)
    role: Role
    is_active: bool


class UserOut(ReadModel):
    id: int
    name: str
    email: str
    role: Role
    is_active: bool
    created_at: datetime


class UserRef(ReadModel):
    id: int
    name: str


class SessionOut(BaseModel):
    """The signed-in user plus the settings the screens need."""

    user: UserOut
    approval_limit: float
