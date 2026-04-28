from fastapi import APIRouter

from app.api.v1 import evaluations, files

api_router = APIRouter()
api_router.include_router(evaluations.router)
api_router.include_router(files.router)
