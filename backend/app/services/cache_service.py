# ABOUTME: Redis cache service for async caching operations

import redis.asyncio as redis
from typing import Optional, Any
import json
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheFlowService:
    """Async Redis cache service for high-performance data caching"""

    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        self._connected = False

    async def initialize(self):
        """Initialize Redis connection"""
        try:
            self.redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
            # Test connection
            await self.redis.ping()
            self._connected = True
            logger.info("Redis cache connection established")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self._connected = False
            raise

    async def close(self):
        """Close Redis connection"""
        if self.redis and self._connected:
            await self.redis.close()
            self._connected = False
            logger.info("Redis cache connection closed")

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache by key"""
        if not self._connected or not self.redis:
            return None

        try:
            data = await self.redis.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.warning(f"Cache get failed for key {key}: {e}")
            return None

    async def set(self, key: str, value: Any, expire: int = 3600) -> bool:
        """Set value in cache with expiration"""
        if not self._connected or not self.redis:
            return False

        try:
            await self.redis.setex(key, expire, json.dumps(value, default=str))
            return True
        except Exception as e:
            logger.warning(f"Cache set failed for key {key}: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self._connected or not self.redis:
            return False

        try:
            result = await self.redis.delete(key)
            return result > 0
        except Exception as e:
            logger.warning(f"Cache delete failed for key {key}: {e}")
            return False

    async def invalidate_pattern(self, pattern: str) -> int:
        """Delete all keys matching a pattern"""
        if not self._connected or not self.redis:
            return 0

        try:
            keys = await self.redis.keys(pattern)
            if keys:
                deleted = await self.redis.delete(*keys)
                logger.info(f"Invalidated {deleted} keys matching pattern: {pattern}")
                return deleted
            return 0
        except Exception as e:
            logger.warning(f"Cache invalidation failed for pattern {pattern}: {e}")
            return 0

    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        if not self._connected or not self.redis:
            return False

        try:
            return await self.redis.exists(key) > 0
        except Exception as e:
            logger.warning(f"Cache exists check failed for key {key}: {e}")
            return False

    async def get_ttl(self, key: str) -> int:
        """Get time-to-live for key in seconds"""
        if not self._connected or not self.redis:
            return -1

        try:
            return await self.redis.ttl(key)
        except Exception as e:
            logger.warning(f"Cache TTL check failed for key {key}: {e}")
            return -1


# Global cache service instance
cache_flow_service = CacheFlowService()
