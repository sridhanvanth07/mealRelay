from fastapi import APIRouter

from app.api.allocations import router as allocations_router
from app.api.donations import router as donations_router
from app.api.health import router as health_router
from app.api.providers import router as providers_router
from app.api.recipients import router as recipients_router
from app.api.volunteers import router as volunteers_router
from app.api.pickups import router as pickups_router
from app.api.admin import router as admin_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(providers_router)
api_router.include_router(recipients_router)
api_router.include_router(donations_router)
api_router.include_router(allocations_router)
api_router.include_router(volunteers_router)
api_router.include_router(pickups_router)
api_router.include_router(admin_router)
