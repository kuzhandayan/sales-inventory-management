import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from sqlalchemy import text

from app.core.errors import register_error_handlers
from app.routers import auth, customers, dashboard, orders, products, users
from app.routers.deps import Db
from app.services.mailer import deliver_due_emails

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

EMAIL_RETRY_SECONDS = 30


async def _retry_emails_forever() -> None:
    """Picks up emails whose first attempt failed or that were queued before a restart."""
    while True:
        try:
            await asyncio.to_thread(deliver_due_emails)
        except Exception:
            logger.exception("Email retry run failed")
        await asyncio.sleep(EMAIL_RETRY_SECONDS)


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(_retry_emails_forever())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


app = FastAPI(
    title="Godown API",
    description="Sales and inventory management with an order approval workflow.",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
    lifespan=lifespan,
)
register_error_handlers(app)

for module in (auth, users, customers, products, orders, dashboard):
    app.include_router(module.router, prefix="/api")


@app.get("/api/health", tags=["health"])
def health(db: Db) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
