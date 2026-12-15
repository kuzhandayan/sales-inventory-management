from typing import Annotated

from fastapi import APIRouter, Query

from app.routers.deps import CurrentUser, Db
from app.schemas.dashboard import DashboardOut
from app.services.dashboard import build_dashboard

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def get_dashboard(db: Db, user: CurrentUser, days: Annotated[int, Query(ge=7, le=90)] = 30):
    return build_dashboard(db, user, days)
