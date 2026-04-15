"""
Third-party API integration service with async support and caching
"""

import asyncio
import json
import logging
import os
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum
import httpx

from app.core.cache import RiftBoundCacheService

logger = logging.getLogger(__name__)


class IntegrationType(str, Enum):
    """Types of third-party integrations supported."""

    DISCORD = "discord"
    POSTHOG = "posthog"
    GA4 = "ga4"
    WEBHOOK = "webhook"
    NEWSLETTER = "newsletter"


@dataclass
class IntegrationConfig:
    """Configuration for a third-party integration."""

    name: str
    type: IntegrationType
    base_url: str
    api_key: Optional[str] = None
    timeout: int = 30
    retry_count: int = 3
    cache_ttl: int = 300  # 5 minutes default
    enabled: bool = True


class IntegrationResponse:
    """Standard response wrapper for integration calls."""

    def __init__(
        self,
        success: bool,
        data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        status_code: Optional[int] = None,
    ):
        self.success = success
        self.data = data or {}
        self.error = error
        self.status_code = status_code


class IntegrationService:
    """
    Service for managing third-party API integrations with async support and caching.
    """

    def __init__(self, cache_service: RiftBoundCacheService):
        self.cache_service = cache_service
        self.integrations: Dict[str, IntegrationConfig] = {}
        self.http_client: Optional[httpx.AsyncClient] = None
        self._init_default_integrations()

    def _init_default_integrations(self):
        """Initialize default integration configurations."""
        # Discord Bot API
        self.integrations["discord_bot"] = IntegrationConfig(
            name="Discord Bot",
            type=IntegrationType.DISCORD,
            base_url="https://discord.com/api/v10",
            api_key=os.getenv("DISCORD_BOT_TOKEN"),
            cache_ttl=600,  # 10 minutes for Discord data
        )

        # PostHog Analytics
        self.integrations["posthog"] = IntegrationConfig(
            name="PostHog Analytics",
            type=IntegrationType.POSTHOG,
            base_url="https://app.posthog.com",
            cache_ttl=1800,  # 30 minutes for analytics data
        )

        # Google Analytics 4
        self.integrations["ga4"] = IntegrationConfig(
            name="Google Analytics 4",
            type=IntegrationType.GA4,
            base_url="https://www.googleapis.com/analytics/v3",
            cache_ttl=1800,  # 30 minutes for analytics data
        )

        # SendGrid Email API
        self.integrations["sendgrid"] = IntegrationConfig(
            name="SendGrid Email",
            type=IntegrationType.NEWSLETTER,
            base_url="https://api.sendgrid.com/v3",
            api_key=os.getenv("SENDGRID_API_KEY"),
            cache_ttl=60,  # 1 minute for email status
        )

    async def get_http_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client."""
        if self.http_client is None:
            self.http_client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
            )
        return self.http_client

    async def close(self):
        """Close the HTTP client."""
        if self.http_client:
            await self.http_client.aclose()
            self.http_client = None

    def _get_cache_key(self, integration_name: str, endpoint: str, **kwargs) -> str:
        """Generate cache key for integration call."""
        params = "&".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
        return f"integration:{integration_name}:{endpoint}:{params}"

    async def call_integration(
        self,
        integration_name: str,
        method: str = "GET",
        endpoint: str = "",
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        use_cache: bool = True,
        **kwargs,
    ) -> IntegrationResponse:
        """
        Make a call to a third-party integration.

        Args:
            integration_name: Name of the integration (must be registered)
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (without base URL)
            data: Request body data
            headers: Additional headers
            use_cache: Whether to use caching for GET requests
            **kwargs: Additional query parameters

        Returns:
            IntegrationResponse with result or error
        """
        if integration_name not in self.integrations:
            return IntegrationResponse(
                success=False, error=f"Integration '{integration_name}' not found"
            )

        config = self.integrations[integration_name]

        if not config.enabled:
            return IntegrationResponse(
                success=False, error=f"Integration '{integration_name}' is disabled"
            )

        # Generate cache key for GET requests
        cache_key = None
        if use_cache and method.upper() == "GET":
            cache_key = self._get_cache_key(integration_name, endpoint, **kwargs)
            cached_response = await self.cache_service.get(cache_key)
            if cached_response:
                logger.debug(f"Cache hit for {integration_name}:{endpoint}")
                return IntegrationResponse(success=True, data=cached_response)

        # Make the API call
        client = await self.get_http_client()
        url = f"{config.base_url}/{endpoint.lstrip('/')}"

        # Prepare headers
        request_headers = headers.copy() if headers else {}
        if config.api_key and "Authorization" not in request_headers:
            request_headers["Authorization"] = f"Bearer {config.api_key}"

        try:
            if method.upper() == "GET":
                response = await client.get(url, headers=request_headers, params=kwargs)
            elif method.upper() == "POST":
                response = await client.post(
                    url, headers=request_headers, json=data, params=kwargs
                )
            elif method.upper() == "PUT":
                response = await client.put(
                    url, headers=request_headers, json=data, params=kwargs
                )
            elif method.upper() == "DELETE":
                response = await client.delete(
                    url, headers=request_headers, params=kwargs
                )
            else:
                return IntegrationResponse(
                    success=False, error=f"Unsupported HTTP method: {method}"
                )

            # Process response
            if response.status_code >= 400:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                logger.error(f"Integration error for {integration_name}: {error_msg}")
                return IntegrationResponse(
                    success=False, error=error_msg, status_code=response.status_code
                )

            try:
                response_data = response.json()
            except json.JSONDecodeError:
                response_data = {"content": response.text}

            # Cache successful GET responses
            if use_cache and method.upper() == "GET" and response.status_code == 200:
                await self.cache_service.put(
                    cache_key,
                    response_data,
                    ttl=config.cache_ttl,
                    tags={"integration", integration_name},
                )

            logger.debug(f"Integration success: {integration_name}:{endpoint}")
            return IntegrationResponse(
                success=True, data=response_data, status_code=response.status_code
            )

        except httpx.TimeoutException as e:
            error_msg = f"Timeout error for {integration_name}: {str(e)}"
            logger.error(error_msg)
            return IntegrationResponse(success=False, error=error_msg)

        except httpx.HTTPError as e:
            error_msg = f"HTTP error for {integration_name}: {str(e)}"
            logger.error(error_msg)
            return IntegrationResponse(success=False, error=error_msg)

        except Exception as e:
            error_msg = f"Unexpected error for {integration_name}: {str(e)}"
            logger.error(error_msg)
            return IntegrationResponse(success=False, error=error_msg)

    async def register_integration(self, config: IntegrationConfig):
        """Register a new integration configuration."""
        self.integrations[config.name] = config
        logger.info(f"Registered integration: {config.name}")

    async def enable_integration(self, integration_name: str):
        """Enable an integration."""
        if integration_name in self.integrations:
            self.integrations[integration_name].enabled = True
            logger.info(f"Enabled integration: {integration_name}")

    async def disable_integration(self, integration_name: str):
        """Disable an integration."""
        if integration_name in self.integrations:
            self.integrations[integration_name].enabled = False
            logger.info(f"Disabled integration: {integration_name}")

    def get_integration_status(self, integration_name: str) -> Dict[str, Any]:
        """Get the status of an integration."""
        if integration_name not in self.integrations:
            return {"error": f"Integration '{integration_name}' not found"}

        config = self.integrations[integration_name]
        return {
            "name": config.name,
            "type": config.type.value,
            "enabled": config.enabled,
            "base_url": config.base_url,
            "has_api_key": bool(config.api_key),
        }

    def get_all_integrations_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all registered integrations."""
        return {name: self.get_integration_status(name) for name in self.integrations}


class DiscordIntegration:
    """Discord-specific integration methods."""

    def __init__(self, integration_service: IntegrationService):
        self.integration_service = integration_service

    async def send_channel_message(
        self,
        channel_id: str,
        content: str,
        embeds: Optional[List[Dict[str, Any]]] = None,
    ) -> IntegrationResponse:
        """Send a message to a Discord channel."""
        data = {"content": content}
        if embeds:
            data["embeds"] = embeds

        headers = None
        if (
            "discord_bot" in self.integration_service.integrations
            and self.integration_service.integrations["discord_bot"].api_key
        ):
            token = self.integration_service.integrations["discord_bot"].api_key
            headers = {"Authorization": f"Bot {token}"}

        return await self.integration_service.call_integration(
            "discord_bot",
            method="POST",
            endpoint=f"channels/{channel_id}/messages",
            data=data,
            headers=headers,
        )

    async def create_webhook(
        self, channel_id: str, name: str, avatar_url: Optional[str] = None
    ) -> IntegrationResponse:
        """Create a webhook for a Discord channel."""
        data = {"name": name}
        if avatar_url:
            data["avatar"] = avatar_url

        headers = None
        if (
            "discord_bot" in self.integration_service.integrations
            and self.integration_service.integrations["discord_bot"].api_key
        ):
            token = self.integration_service.integrations["discord_bot"].api_key
            headers = {"Authorization": f"Bot {token}"}

        return await self.integration_service.call_integration(
            "discord_bot",
            method="POST",
            endpoint=f"channels/{channel_id}/webhooks",
            data=data,
            headers=headers,
        )

    async def execute_webhook(
        self,
        webhook_id: str,
        webhook_token: str,
        content: str,
        username: Optional[str] = None,
        avatar_url: Optional[str] = None,
        embeds: Optional[List[Dict[str, Any]]] = None,
    ) -> IntegrationResponse:
        """Execute a Discord webhook."""
        data = {"content": content}
        if username:
            data["username"] = username
        if avatar_url:
            data["avatar_url"] = avatar_url
        if embeds:
            data["embeds"] = embeds

        return await self.integration_service.call_integration(
            "discord_bot",
            method="POST",
            endpoint=f"webhooks/{webhook_id}/{webhook_token}",
            data=data,
        )


class AnalyticsIntegration:
    """Analytics-specific integration methods for PostHog and GA4."""

    def __init__(self, integration_service: IntegrationService):
        self.integration_service = integration_service

    async def track_event(
        self,
        event_name: str,
        properties: Optional[Dict[str, Any]] = None,
        distinct_id: Optional[str] = None,
    ) -> IntegrationResponse:
        """Track an event in PostHog."""
        data = {
            "event": event_name,
            "properties": properties or {},
            "distinct_id": distinct_id or "anonymous",
        }

        return await self.integration_service.call_integration(
            "posthog", method="POST", endpoint="capture", data=data
        )

    async def get_user_analytics(
        self,
        user_id: str,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> IntegrationResponse:
        """Get analytics data for a specific user."""
        params = {"distinct_id": user_id}
        if date_from:
            params["date_from"] = date_from
        if date_to:
            params["date_to"] = date_to

        return await self.integration_service.call_integration(
            "posthog", method="GET", endpoint="api/person", **params
        )


class SendGridIntegration:
    """SendGrid-specific integration methods for email dispatch."""

    def __init__(self, integration_service: IntegrationService):
        self.integration_service = integration_service

    async def send_email(
        self,
        to_email: str,
        subject: str,
        content_html: str,
        from_email: str = "newsletter@riftbound.com",
        from_name: str = "RiftBound Digest",
    ) -> IntegrationResponse:
        """Send a single email via SendGrid."""
        data = {
            "personalizations": [{"to": [{"email": to_email}]}],
            "from": {"email": from_email, "name": from_name},
            "subject": subject,
            "content": [{"type": "text/html", "value": content_html}],
        }

        return await self.integration_service.call_integration(
            "sendgrid", method="POST", endpoint="mail/send", data=data
        )

    async def send_bulk_email(
        self,
        to_emails: List[str],
        subject: str,
        content_html: str,
        from_email: str = "newsletter@riftbound.com",
        from_name: str = "RiftBound Digest",
    ) -> IntegrationResponse:
        """Send bulk emails via SendGrid (simplified implementation)."""
        # Note: SendGrid supports multiple personalizations in one request
        personalizations = [{"to": [{"email": email}]} for email in to_emails]

        data = {
            "personalizations": personalizations,
            "from": {"email": from_email, "name": from_name},
            "subject": subject,
            "content": [{"type": "text/html", "value": content_html}],
        }

        return await self.integration_service.call_integration(
            "sendgrid", method="POST", endpoint="mail/send", data=data
        )
