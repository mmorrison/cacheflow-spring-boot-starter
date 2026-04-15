"""
Cache configuration and service factory for dependency injection
"""

import os
from typing import Optional
import redis.asyncio as redis
from pydantic_settings import BaseSettings

from .cache import RiftBoundCacheService, RiftBoundCacheProperties, EdgeCacheIntegrationService


class CacheSettings(BaseSettings):
    """Cache configuration settings from environment variables."""

    # Basic cache settings
    cache_enabled: bool = True
    cache_default_ttl: int = 3600
    cache_max_size: int = 10000
    cache_storage: str = "in_memory"

    # Redis settings
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: Optional[str] = None
    redis_database: int = 0
    redis_timeout: int = 5000
    redis_key_prefix: str = "rd-cache:"

    # Edge cache settings
    cloudflare_enabled: bool = False
    cloudflare_zone_id: str = ""
    cloudflare_api_token: str = ""

    aws_cloudfront_enabled: bool = False
    aws_cloudfront_distribution_id: str = ""

    fastly_enabled: bool = False
    fastly_service_id: str = ""
    fastly_api_token: str = ""

    base_url: str = "https://yourdomain.com"

    class Config:
        env_prefix = "CACHE_"
        case_sensitive = False


def create_riftbound_cache_properties(settings: CacheSettings) -> RiftBoundCacheProperties:
    """Create RiftBoundCacheProperties from settings."""

    from .cache import (
        RedisProperties,
        CloudflareProperties,
        AwsCloudFrontProperties,
        FastlyProperties,
        MetricsProperties,
        WarmingProperties,
        StorageType,
    )

    return RiftBoundCacheProperties(
        enabled=settings.cache_enabled,
        default_ttl=settings.cache_default_ttl,
        max_size=settings.cache_max_size,
        storage=StorageType(settings.cache_storage),
        redis=RedisProperties(
            key_prefix=settings.redis_key_prefix,
            database=settings.redis_database,
            timeout=settings.redis_timeout,
        ),
        cloudflare=CloudflareProperties(
            enabled=settings.cloudflare_enabled,
            zone_id=settings.cloudflare_zone_id,
            api_token=settings.cloudflare_api_token,
            key_prefix=settings.redis_key_prefix,
        ),
        aws_cloudfront=AwsCloudFrontProperties(
            enabled=settings.aws_cloudfront_enabled,
            distribution_id=settings.aws_cloudfront_distribution_id,
            key_prefix=settings.redis_key_prefix,
        ),
        fastly=FastlyProperties(
            enabled=settings.fastly_enabled,
            service_id=settings.fastly_service_id,
            api_token=settings.fastly_api_token,
            key_prefix=settings.redis_key_prefix,
        ),
        metrics=MetricsProperties(enabled=True),
        warming=WarmingProperties(enabled=True),
        base_url=settings.base_url,
    )


async def create_redis_client(settings: CacheSettings) -> Optional[redis.Redis]:
    """Create Redis client if enabled."""

    if settings.cache_storage != "redis":
        return None

    try:
        redis_client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            password=settings.redis_password,
            db=settings.redis_database,
            socket_timeout=settings.redis_timeout / 1000,
            socket_connect_timeout=settings.redis_timeout / 1000,
            decode_responses=True,
        )

        # Test connection
        await redis_client.ping()
        return redis_client
    except Exception as e:
        print(f"Warning: Could not connect to Redis: {e}")
        return None


def create_edge_cache_service(
    properties: RiftBoundCacheProperties,
) -> Optional[EdgeCacheIntegrationService]:
    """Create edge cache service if enabled."""

    if (
        not properties.cloudflare.enabled
        and not properties.aws_cloudfront.enabled
        and not properties.fastly.enabled
    ):
        return None

    return EdgeCacheIntegrationService(properties)


async def create_riftbound_cache_service(
    settings: Optional[CacheSettings] = None,
) -> RiftBoundCacheService:
    """Create RiftBoundCacheService with all dependencies."""

    if settings is None:
        settings = CacheSettings()

    properties = create_riftbound_cache_properties(settings)
    redis_client = await create_redis_client(settings)
    edge_cache_service = create_edge_cache_service(properties)

    return RiftBoundCacheService(
        properties=properties,
        redis_client=redis_client,
        edge_cache_service=edge_cache_service,
    )


# FastAPI dependency
async def get_riftbound_cache_service() -> RiftBoundCacheService:
    """FastAPI dependency for getting cache service."""
    # This would typically use a singleton or app state
    # For now, we'll create a new instance each time
    return await create_riftbound_cache_service()
