"""
Multi-layer caching service with Local -> Redis -> Edge hierarchy
"""

import asyncio
import time
import json
from typing import Any, Dict, Set, Optional, Union
from collections import OrderedDict
from dataclasses import dataclass, field
from enum import Enum
import logging

import redis.asyncio as redis
from pydantic import BaseModel, Field

from app.core.russian_doll import CacheDependencyTracker, FragmentComposer

logger = logging.getLogger(__name__)


class StorageType(str, Enum):
    IN_MEMORY = "in_memory"
    REDIS = "redis"
    CAFFEINE = "caffeine"
    CLOUDFLARE = "cloudflare"


class RateLimit(BaseModel):
    requests_per_second: int = 10
    burst_size: int = 20
    window_size: int = 60


class CircuitBreakerConfig(BaseModel):
    failure_threshold: int = 5
    recovery_timeout: int = 60
    half_open_max_calls: int = 3


class RedisProperties(BaseModel):
    key_prefix: str = "rd-cache:"
    database: int = 0
    timeout: int = 5000


class CloudflareProperties(BaseModel):
    enabled: bool = False
    zone_id: str = ""
    api_token: str = ""
    key_prefix: str = "rd-cache:"
    default_ttl: int = 3600
    auto_purge: bool = True
    purge_on_evict: bool = True
    rate_limit: Optional[RateLimit] = None
    circuit_breaker: Optional[CircuitBreakerConfig] = None


class AwsCloudFrontProperties(BaseModel):
    enabled: bool = False
    distribution_id: str = ""
    key_prefix: str = "rd-cache:"
    default_ttl: int = 3600
    auto_purge: bool = True
    purge_on_evict: bool = True
    rate_limit: Optional[RateLimit] = None
    circuit_breaker: Optional[CircuitBreakerConfig] = None


class FastlyProperties(BaseModel):
    enabled: bool = False
    service_id: str = ""
    api_token: str = ""
    key_prefix: str = "rd-cache:"
    default_ttl: int = 3600
    auto_purge: bool = True
    purge_on_evict: bool = True
    rate_limit: Optional[RateLimit] = None
    circuit_breaker: Optional[CircuitBreakerConfig] = None


class MetricsProperties(BaseModel):
    enabled: bool = True
    export_interval: int = 60


class WarmingProperties(BaseModel):
    enabled: bool = True


class RiftBoundCacheProperties(BaseModel):
    enabled: bool = True
    default_ttl: int = 3600
    max_size: int = 10000
    storage: StorageType = StorageType.IN_MEMORY
    redis: RedisProperties = Field(default_factory=RedisProperties)
    cloudflare: CloudflareProperties = Field(default_factory=CloudflareProperties)
    aws_cloudfront: AwsCloudFrontProperties = Field(
        default_factory=AwsCloudFrontProperties
    )
    fastly: FastlyProperties = Field(default_factory=FastlyProperties)
    metrics: MetricsProperties = Field(default_factory=MetricsProperties)
    warming: WarmingProperties = Field(default_factory=WarmingProperties)
    base_url: str = "https://yourdomain.com"


@dataclass
class CacheEntry:
    value: Any
    expires_at: float
    tags: Set[str] = field(default_factory=set)


class CacheMetrics:
    def __init__(self):
        self.hits = 0
        self.misses = 0
        self.puts = 0
        self.evictions = 0
        self.local_hits = 0
        self.local_misses = 0
        self.redis_hits = 0
        self.redis_misses = 0

    def increment(self, metric_name: str):
        if hasattr(self, metric_name):
            current_value = getattr(self, metric_name)
            setattr(self, metric_name, current_value + 1)


class EdgeCacheIntegrationService:
    def __init__(self, properties: RiftBoundCacheProperties):
        self.properties = properties
        self.session = None

    async def _get_session(self):
        import aiohttp

        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session

    async def purge_cache_key(self, base_url: str, key: str):
        session = await self._get_session()

        results = []

        if self.properties.cloudflare.enabled:
            result = await self._purge_cloudflare_key(key)
            results.append(result)

        if self.properties.aws_cloudfront.enabled:
            result = await self._purge_cloudfront_key(key)
            results.append(result)

        if self.properties.fastly.enabled:
            result = await self._purge_fastly_key(key)
            results.append(result)

        return results

    async def _purge_cloudflare_key(self, key: str):
        if not self.properties.cloudflare.enabled:
            return {"success": True, "provider": "cloudflare", "message": "disabled"}

        # Implement Cloudflare purge logic
        return {"success": True, "provider": "cloudflare", "key": key}

    async def _purge_cloudfront_key(self, key: str):
        if not self.properties.aws_cloudfront.enabled:
            return {"success": True, "provider": "cloudfront", "message": "disabled"}

        # Implement CloudFront purge logic
        return {"success": True, "provider": "cloudfront", "key": key}

    async def _purge_fastly_key(self, key: str):
        if not self.properties.fastly.enabled:
            return {"success": True, "provider": "fastly", "message": "disabled"}

        # Implement Fastly purge logic
        return {"success": True, "provider": "fastly", "key": key}

    async def purge_all(self):
        # Implement purge all logic
        pass

    async def purge_by_tag(self, tag: str):
        # Implement purge by tag logic
        pass


class RedisCacheInvalidator:
    def __init__(self, redis_client: redis.Redis):
        self.redis_client = redis_client

    async def publish(
        self,
        invalidation_type: str,
        keys: Optional[Set[str]] = None,
        tags: Optional[Set[str]] = None,
    ):
        message = {
            "type": invalidation_type,
            "keys": keys or [],
            "tags": tags or [],
            "timestamp": time.time(),
        }

        try:
            await self.redis_client.publish("cache:invalidations", json.dumps(message))
        except Exception as e:
            logger.error(f"Error publishing invalidation message: {e}")


class RiftBoundCacheService:
    def __init__(
        self,
        properties: RiftBoundCacheProperties,
        redis_client: Optional[redis.Redis] = None,
        edge_cache_service: Optional[EdgeCacheIntegrationService] = None,
    ):
        self.properties = properties
        self.redis_client = redis_client
        self.edge_cache_service = edge_cache_service
        self.metrics = CacheMetrics()

        # Local cache (L1) using OrderedDict for LRU-like behavior
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.local_tag_index: Dict[str, Set[str]] = {}

        # Russian Doll components
        self.dependency_tracker = None
        if redis_client:
            self.dependency_tracker = CacheDependencyTracker(
                redis_client, key_prefix=properties.redis.key_prefix
            )
        self.fragment_composer = FragmentComposer()

        # Redis invalidator
        self.redis_invalidator = None
        if redis_client:
            self.redis_invalidator = RedisCacheInvalidator(redis_client)

        self.is_redis_enabled = (
            properties.storage == StorageType.REDIS and redis_client is not None
        )

        self._milliseconds_per_second = 1000

    async def get(self, key: str) -> Optional[Any]:
        # 1. Check Local Cache
        local_entry = self.cache.get(key)
        if local_entry is not None:
            if not self._is_expired(local_entry):
                logger.debug(f"Local cache hit for key: {key}")
                self.metrics.increment("local_hits")
                self.metrics.increment("hits")
                return local_entry.value
            else:
                await self.evict(key)  # Explicitly evict to clean up indexes

        self.metrics.increment("local_misses")

        # 2. Check Redis Cache
        if self.is_redis_enabled:
            try:
                redis_result = await self._get_redis_value(key)
                if redis_result is not None:
                    logger.debug(f"Redis cache hit for key: {key}")
                    self.metrics.increment("redis_hits")
                    self.metrics.increment("hits")

                    # Parse Redis result
                    if isinstance(redis_result, dict):
                        value = redis_result.get("value")
                        tags = set(redis_result.get("tags", []))
                        remaining_ttl = redis_result.get("expires_at", 0) - time.time()
                        ttl = max(0, int(remaining_ttl))
                    else:
                        # Handle legacy data
                        value = redis_result
                        tags = set()
                        ttl = self.properties.default_ttl

                    # Populate local cache (L1) from Redis (L2)
                    if ttl > 0:
                        self._put_local(key, value, ttl, tags)

                    return value
                else:
                    self.metrics.increment("redis_misses")
            except Exception as e:
                logger.error(f"Error retrieving from Redis: {e}")
                self.metrics.increment("redis_misses")

        self.metrics.increment("misses")
        return None

    async def _get_redis_value(self, key: str) -> Optional[Any]:
        if not self.redis_client:
            return None

        redis_key = self._get_redis_key(key)
        try:
            result = await self.redis_client.get(redis_key)
            if result:
                return json.loads(result)
            return None
        except Exception as e:
            logger.error(f"Error getting value from Redis: {e}")
            return None

    async def put(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tags: Optional[Set[str]] = None,
        dependencies: Optional[Set[str]] = None,
    ):
        ttl = ttl or self.properties.default_ttl
        tags = tags or set()

        self.metrics.increment("puts")

        # 1. Put Local
        self._put_local(key, value, ttl, tags)

        # 2. Put Redis
        if self.is_redis_enabled:
            try:
                await self._put_redis_value(key, value, ttl, tags)

                # Track dependencies if provided (Russian Doll)
                if dependencies and self.dependency_tracker:
                    for dep_key in dependencies:
                        await self.dependency_tracker.track_dependency(key, dep_key)
            except Exception as e:
                logger.error(f"Error writing to Redis: {e}")

    async def _put_redis_value(self, key: str, value: Any, ttl: int, tags: Set[str]):
        if not self.redis_client:
            return

        redis_key = self._get_redis_key(key)
        expires_at = time.time() + ttl

        entry_data = {"value": value, "expires_at": expires_at, "tags": list(tags)}

        try:
            await self.redis_client.setex(redis_key, ttl, json.dumps(entry_data))

            # Index tags in Redis
            for tag in tags:
                tag_key = self._get_redis_tag_key(tag)
                await self.redis_client.sadd(tag_key, key)
        except Exception as e:
            logger.error(f"Error putting value to Redis: {e}")

    def _put_local(self, key: str, value: Any, ttl: int, tags: Set[str]):
        expires_at = time.time() + ttl
        entry = CacheEntry(value=value, expires_at=expires_at, tags=tags)

        # Manage cache size (LRU eviction)
        if len(self.cache) >= self.properties.max_size:
            # Remove oldest item
            self.cache.popitem(last=False)

        self.cache[key] = entry
        self.cache.move_to_end(key)  # Move to end (most recently used)

        # Update local tag index
        for tag in tags:
            if tag not in self.local_tag_index:
                self.local_tag_index[tag] = set()
            self.local_tag_index[tag].add(key)

    async def evict(self, key: str):
        self.metrics.increment("evictions")

        # 1. Invalidate dependent caches first (Russian Doll)
        if self.is_redis_enabled and self.dependency_tracker:
            try:
                dependents = await self.dependency_tracker.get_dependent_caches(key)
                for dep_key in dependents:
                    logger.debug(f"Invalidating dependent cache: {dep_key} due to eviction of: {key}")
                    await self.evict(dep_key) # Recursive eviction
            except Exception as e:
                logger.error(f"Error invalidating dependents in Redis: {e}")

        # 2. Evict Local and clean up index
        entry = self.evict_local(key)

        # 3. Evict Redis
        if self.is_redis_enabled:
            try:
                await self._evict_redis_value(key, entry)

                # Clear dependencies for this key
                if self.dependency_tracker:
                    await self.dependency_tracker.clear_dependencies(key)
            except Exception as e:
                logger.error(f"Error evicting from Redis: {e}")

        # 4. Evict Edge
        if self.edge_cache_service:
            await self._evict_edge_key(key)

    async def _evict_redis_value(self, key: str, entry: Optional[CacheEntry]):
        if not self.redis_client:
            return

        redis_key = self._get_redis_key(key)
        try:
            await self.redis_client.delete(redis_key)

            # Clean up tag index in Redis
            if entry:
                for tag in entry.tags:
                    tag_key = self._get_redis_tag_key(tag)
                    await self.redis_client.srem(tag_key, key)

            # Publish invalidation message
            if self.redis_invalidator:
                await self.redis_invalidator.publish("evict", keys={key})
        except Exception as e:
            logger.error(f"Error evicting from Redis: {e}")

    async def _evict_edge_key(self, key: str):
        if not self.edge_cache_service:
            return

        try:
            results = await self.edge_cache_service.purge_cache_key(
                self.properties.base_url, key
            )
            for result in results:
                if not result.get("success"):
                    logger.warning(
                        f"Failed to purge edge cache for key {key}: {result.get('message', 'Unknown error')}"
                    )
        except Exception as e:
            logger.error(f"Error purging edge cache: {e}")

    async def evict_all(self):
        self.metrics.increment("evictions")

        # 1. Local Eviction
        self.cache.clear()
        self.local_tag_index.clear()

        # 2. Redis Eviction
        if self.is_redis_enabled:
            try:
                await self._evict_redis_all()
            except Exception as e:
                logger.error(f"Error clearing Redis cache: {e}")

        # 3. Edge Eviction
        if self.edge_cache_service:
            await self._evict_edge_all()

    async def _evict_redis_all(self):
        if not self.redis_client:
            return

        try:
            # Delete all cache data keys
            data_keys = await self.redis_client.keys(self._get_redis_key("*"))
            if data_keys:
                await self.redis_client.delete(*data_keys)

            # Delete all tag index keys
            tag_keys = await self.redis_client.keys(self._get_redis_tag_key("*"))
            if tag_keys:
                await self.redis_client.delete(*tag_keys)

            # Publish invalidation message
            if self.redis_invalidator:
                await self.redis_invalidator.publish("evict_all")
        except Exception as e:
            logger.error(f"Error clearing Redis cache: {e}")

    async def _evict_edge_all(self):
        if not self.edge_cache_service:
            return

        try:
            await self.edge_cache_service.purge_all()
        except Exception as e:
            logger.error(f"Error purging all from edge cache: {e}")

    async def evict_by_tags(self, *tags: str):
        self.metrics.increment("evictions")

        for tag in tags:
            # 1. Local Eviction
            self.evict_local_by_tags(tag)

            # 2. Redis Eviction
            if self.is_redis_enabled:
                try:
                    await self._evict_redis_by_tag(tag)
                except Exception as e:
                    logger.error(f"Error evicting by tag from Redis: {e}")

            # 3. Edge Eviction
            if self.edge_cache_service:
                await self._evict_edge_by_tag(tag)

    async def _evict_redis_by_tag(self, tag: str):
        if not self.redis_client:
            return

        try:
            tag_key = self._get_redis_tag_key(tag)
            keys = await self.redis_client.smembers(tag_key)

            if keys:
                # Delete actual data keys
                redis_keys = [self._get_redis_key(key.decode()) for key in keys]
                await self.redis_client.delete(*redis_keys)

                # Remove tag key
                await self.redis_client.delete(tag_key)

            # Publish invalidation message
            if self.redis_invalidator:
                await self.redis_invalidator.publish("evict_by_tags", tags={tag})
        except Exception as e:
            logger.error(f"Error evicting by tag from Redis: {e}")

    async def _evict_edge_by_tag(self, tag: str):
        if not self.edge_cache_service:
            return

        try:
            await self.edge_cache_service.purge_by_tag(tag)
        except Exception as e:
            logger.error(f"Error purging tag {tag} from edge cache: {e}")

    def evict_local(self, key: str) -> Optional[CacheEntry]:
        entry = self.cache.pop(key, None)
        if entry:
            for tag in entry.tags:
                if tag in self.local_tag_index:
                    self.local_tag_index[tag].discard(key)
                    if not self.local_tag_index[tag]:
                        del self.local_tag_index[tag]
        return entry

    def evict_local_by_tags(self, *tags: str):
        for tag in tags:
            if tag in self.local_tag_index:
                keys_to_remove = self.local_tag_index.pop(tag)
                for key in keys_to_remove:
                    self.cache.pop(key, None)

    def evict_local_all(self):
        self.cache.clear()
        self.local_tag_index.clear()

    def size(self) -> int:
        return len(self.cache)

    def keys(self) -> Set[str]:
        return set(self.cache.keys())

    def _is_expired(self, entry: CacheEntry) -> bool:
        return time.time() > entry.expires_at

    def _get_redis_key(self, key: str) -> str:
        return f"{self.properties.redis.key_prefix}data:{key}"

    def _get_redis_tag_key(self, tag: str) -> str:
        return f"{self.properties.redis.key_prefix}tag:{tag}"

    def get_metrics(self) -> Dict[str, int]:
        return {
            "hits": self.metrics.hits,
            "misses": self.metrics.misses,
            "puts": self.metrics.puts,
            "evictions": self.metrics.evictions,
            "local_hits": self.metrics.local_hits,
            "local_misses": self.metrics.local_misses,
            "redis_hits": self.metrics.redis_hits,
            "redis_misses": self.metrics.redis_misses,
            "size": self.size(),
        }
