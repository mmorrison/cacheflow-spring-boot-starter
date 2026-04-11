# ABOUTME: Main API router setup

from fastapi import APIRouter
from app.api.endpoints import content, auth, users, discord, search

router = APIRouter()

# Include all endpoint routers
router.include_router(content.router, prefix="/content", tags=["content"])
router.include_router(auth.router, prefix="/auth", tags=["authentication"])
router.include_router(users.router, prefix="/users", tags=["users"])
router.include_router(discord.router, prefix="/discord", tags=["discord"])
router.include_router(search.router, prefix="/search", tags=["search"])
