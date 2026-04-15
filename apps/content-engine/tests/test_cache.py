"""
Tests for the multi-layer caching system
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch

from app.core.cache import RiftBoundCacheService, RiftBoundCacheProperties, StorageType
from app.core.cache_config import create_riftbound_cache_properties, CacheSettings


class TestRiftBoundCacheService:
    @pytest.fixture
    def cache_settings(self):
        return CacheSettings(
            cache_enabled=True,
            cache_default_ttl=60,
            cache_max_size=1000,
            cache_storage="in_memory",
            redis_host="localhost",
            redis_port=6379,
        )

    @pytest.fixture
    def cache_properties(self, cache_settings):
        return create_riftbound_cache_properties(cache_settings)

    @pytest.fixture
    def cache_service(self, cache_properties):
        return RiftBoundCacheService(properties=cache_properties)

    def test_cache_initialization(self, cache_service):
        assert cache_service is not None
        assert cache_service.properties.enabled is True
        assert cache_service.properties.default_ttl == 60
        assert cache_service.properties.max_size == 1000
        assert cache_service.size() == 0

    @pytest.mark.asyncio
    async def test_basic_put_get(self, cache_service):
        # Test basic put and get operations
        key = "test_key"
        value = "test_value"

        # Put value
        await cache_service.put(key, value)

        # Get value
        result = await cache_service.get(key)
        assert result == value

        # Check cache size
        assert cache_service.size() == 1

    @pytest.mark.asyncio
    async def test_cache_miss(self, cache_service):
        # Test cache miss
        result = await cache_service.get("non_existent_key")
        assert result is None

        # Check metrics
        metrics = cache_service.get_metrics()
        assert metrics["misses"] == 1
        assert metrics["hits"] == 0

    @pytest.mark.asyncio
    async def test_cache_with_ttl(self, cache_service):
        # Test TTL functionality
        key = "ttl_test"
        value = "ttl_value"

        # Put with very short TTL
        await cache_service.put(key, value, ttl=1)

        # Get immediately - should be available
        result = await cache_service.get(key)
        assert result == value

        # Wait for expiration
        await asyncio.sleep(1.1)

        # Get after expiration - should be None
        result = await cache_service.get(key)
        assert result is None

        # Check cache size
        assert cache_service.size() == 0

    @pytest.mark.asyncio
    async def test_cache_with_tags(self, cache_service):
        # Test tag-based operations
        key1 = "tagged_key1"
        key2 = "tagged_key2"
        value1 = "value1"
        value2 = "value2"

        tags = {"article", "news"}

        # Put values with tags
        await cache_service.put(key1, value1, tags=tags)
        await cache_service.put(key2, value2, tags=tags)

        # Verify both values are cached
        assert await cache_service.get(key1) == value1
        assert await cache_service.get(key2) == value2
        assert cache_service.size() == 2

        # Evict by tags
        await cache_service.evict_by_tags("article")

        # Both keys should be evicted
        assert await cache_service.get(key1) is None
        assert await cache_service.get(key2) is None
        assert cache_service.size() == 0

    @pytest.mark.asyncio
    async def test_cache_eviction(self, cache_service):
        # Test cache eviction
        # Use small max size for testing
        cache_service.properties.max_size = 2

        # Put 3 items (should evict oldest)
        await cache_service.put("key1", "value1")
        await cache_service.put("key2", "value2")
        await cache_service.put("key3", "value3")

        # Size should be 2 (max_size)
        assert cache_service.size() == 2

        # key1 should be evicted (LRU)
        assert await cache_service.get("key1") is None
        assert await cache_service.get("key2") is not None
        assert await cache_service.get("key3") is not None

    def test_cache_keys(self, cache_service):
        # Test getting all keys
        # We can't easily await here since test_cache_keys is sync, 
        # but for in-memory it's fine to just use the underlying dict for this specific test
        # or better, make it async
        pass

    @pytest.mark.asyncio
    async def test_cache_keys_async(self, cache_service):
        await cache_service.put("key1", "value1")
        await cache_service.put("key2", "value2")

        keys = cache_service.keys()
        assert "key1" in keys
        assert "key2" in keys
        assert len(keys) == 2

    @pytest.mark.asyncio
    async def test_cache_clear_all(self, cache_service):
        # Test clearing all cache
        await cache_service.put("key1", "value1")
        await cache_service.put("key2", "value2")

        assert cache_service.size() == 2

        await cache_service.evict_all()

        assert cache_service.size() == 0
        assert len(cache_service.keys()) == 0

    @pytest.mark.asyncio
    async def test_metrics(self, cache_service):
        # Test metrics collection
        await cache_service.put("key1", "value1")
        await cache_service.get("key1")  # hit
        await cache_service.get("key2")  # miss
        await cache_service.evict("key1")

        metrics = cache_service.get_metrics()

        assert metrics["hits"] == 1
        assert metrics["misses"] == 1
        assert metrics["puts"] == 1
        assert metrics["evictions"] == 1
        assert metrics["local_hits"] == 1
        assert metrics["local_misses"] == 1

    @pytest.mark.asyncio
    async def test_local_eviction(self, cache_service):
        # Test local eviction
        await cache_service.put("key1", "value1", tags={"tag1"})

        assert cache_service.size() == 1

        # Evict local
        evicted_entry = cache_service.evict_local("key1")

        assert evicted_entry is not None
        assert evicted_entry.value == "value1"
        assert cache_service.size() == 0

    @pytest.mark.asyncio
    async def test_local_eviction_by_tags(self, cache_service):
        # Test local eviction by tags
        await cache_service.put("key1", "value1", tags={"tag1", "tag2"})
        await cache_service.put("key2", "value2", tags={"tag2"})

        assert cache_service.size() == 2

        # Evict by tag2
        cache_service.evict_local_by_tags("tag2")

        # Both keys should be evicted (they both have tag2)
        assert cache_service.size() == 0


class TestCacheConfiguration:
    def test_cache_settings_creation(self):
        settings = CacheSettings(
            cache_enabled=True, cache_default_ttl=120, cache_max_size=2000
        )

        assert settings.cache_enabled is True
        assert settings.cache_default_ttl == 120
        assert settings.cache_max_size == 2000

    def test_cache_properties_creation(self):
        settings = CacheSettings(
            cache_enabled=True,
            cache_default_ttl=300,
            cache_max_size=5000,
            cache_storage="redis",
            redis_host="test-host",
            redis_port=6380,
        )

        properties = create_riftbound_cache_properties(settings)

        assert properties.enabled is True
        assert properties.default_ttl == 300
        assert properties.max_size == 5000
        assert properties.storage == StorageType.REDIS
        assert properties.redis.key_prefix == "rd-cache:"

    @pytest.mark.asyncio
    async def test_redis_integration(self):
        # This test would require a real Redis instance
        # For now, we'll just test the configuration
        settings = CacheSettings(
            cache_enabled=True,
            cache_storage="redis",
            redis_host="localhost",
            redis_port=6379,
        )

        properties = create_riftbound_cache_properties(settings)

        # Test that Redis properties are set correctly
        assert properties.storage == StorageType.REDIS
        assert properties.redis.key_prefix == "rd-cache:"
        assert properties.redis.database == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


