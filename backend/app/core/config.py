from decimal import Decimal
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """All configuration comes from environment variables. See .env.example."""

    database_url: str
    jwt_secret: str = Field(min_length=32)
    access_token_minutes: int = 480
    cookie_secure: bool = False

    approval_limit: Decimal = Decimal("50000")
    business_timezone: str = "Asia/Kolkata"
    frontend_url: str = "http://localhost:5173"

    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = False
    mail_from: str = "Godown <no-reply@godown.example>"
    mail_max_attempts: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()
