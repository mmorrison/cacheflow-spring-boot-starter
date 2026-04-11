# ABOUTME: Authentication endpoints (placeholder)

from fastapi import APIRouter

router = APIRouter()


@router.get("/me")
async def get_current_user():
    """Get current user information from Kratos"""
    # TODO: Implement Kratos integration
    return {"message": "Authentication endpoint - to be implemented"}
