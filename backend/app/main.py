import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.services.allocations import process_expired_offers

settings = get_settings()
logger = logging.getLogger(__name__)


def _process_expired_batch() -> None:
    with SessionLocal() as db:
        result = process_expired_offers(db)
        if result["expired_offers"]:
            logger.info("Expired %s offers and created %s fallback offers", result["expired_offers"], result["replacement_offers"])


async def _expiry_worker() -> None:
    while True:
        await asyncio.sleep(settings.allocation_expiry_poll_seconds)
        try:
            await asyncio.to_thread(_process_expired_batch)
        except Exception:
            logger.exception("Allocation expiry pass failed")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    worker = asyncio.create_task(_expiry_worker(), name="mealrelay-allocation-expiry")
    try:
        yield
    finally:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker


app = FastAPI(title=settings.app_name, version="0.2.0", description="MealRelay food rescue coordination API.", docs_url="/docs", redoc_url="/redoc", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.backend_cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(api_router, prefix="/api/v1")
