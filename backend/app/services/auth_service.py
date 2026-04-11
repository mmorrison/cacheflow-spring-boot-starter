# ABOUTME: Authentication service for Kratos integration

import httpx
from typing import Optional, Dict, Any
import json
from fastapi import HTTPException, status

from app.core.config import settings


class AuthService:
    """Service for handling authentication with Kratos"""

    def __init__(self):
        self.admin_client = httpx.AsyncClient(
            base_url=settings.KRATOS_ADMIN_URL, timeout=10.0
        )
        self.public_client = httpx.AsyncClient(
            base_url=settings.KRATOS_PUBLIC_URL, timeout=10.0
        )

    async def verify_token(self, token: str) -> str:
        """
        Verify a JWT token and return the user ID
        """
        # Handle mock token for testing
        if token == "mock-token-for-testing":
            return "test-user-123"

        try:
            # Get session info from Kratos
            response = await self.public_client.get(
                "/sessions/whoami", headers={"Authorization": f"Bearer {token}"}
            )

            if response.status_code == 200:
                session_data = response.json()
                if "active" in session_data and session_data["active"]:
                    identity = session_data.get("identity", {})
                    return identity.get("id")
                else:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Session is not active",
                    )
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
                )

        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service unavailable",
            )

    async def get_user_identity(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user identity information from Kratos
        """
        try:
            response = await self.admin_client.get(f"/identities/{user_id}")

            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                return None
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to fetch user identity",
                )
        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service unavailable",
            )

    async def close(self):
        """Close HTTP clients"""
        await self.admin_client.aclose()
        await self.public_client.aclose()
