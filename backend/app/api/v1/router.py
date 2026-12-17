from fastapi import APIRouter

from app.api.v1.chat import router as chat_router
from app.api.v1.info import router as info_router
from app.api.v1.keys import router as keys_router
from app.api.v1.logs import router as logs_router
from app.api.v1.providers import router as providers_router
from app.api.v1.routing import router as routing_router
from app.api.v1.usage import router as usage_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(info_router)
api_v1_router.include_router(providers_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(routing_router)
api_v1_router.include_router(logs_router)
api_v1_router.include_router(keys_router)
api_v1_router.include_router(usage_router)
