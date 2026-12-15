import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator

from app.schemas.common import ReadModel, text
from app.schemas.user import Email


def _blank_to_none(value):
    """HTML forms send "" for an empty optional field."""
    return None if isinstance(value, str) and not value.strip() else value


def _check_phone(value: str) -> str:
    value = value.strip()
    if not re.fullmatch(r"\+?[0-9][0-9 \-]{6,17}[0-9]", value):
        raise ValueError("Enter a valid phone number")
    return value


def _check_gstin(value: str) -> str:
    value = value.strip().upper()
    if not re.fullmatch(r"[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]", value):
        raise ValueError("Enter the 15 character GSTIN, like 33ABCDE1234F1Z5")
    return value


Phone = Annotated[str, AfterValidator(_check_phone)]
Gstin = Annotated[str, AfterValidator(_check_gstin)]


class CustomerIn(BaseModel):
    name: text(150)
    email: Annotated[Email | None, BeforeValidator(_blank_to_none)] = None
    phone: Phone
    gstin: Annotated[Gstin | None, BeforeValidator(_blank_to_none)] = None
    address: text(500, min_length=0) = ""
    is_active: bool = True


class CustomerOut(ReadModel):
    id: int
    name: str
    email: str | None
    phone: str
    gstin: str | None
    address: str
    is_active: bool
    created_at: datetime


class CustomerRef(ReadModel):
    id: int
    name: str
