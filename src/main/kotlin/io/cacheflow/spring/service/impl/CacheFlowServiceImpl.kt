package io.cacheflow.spring.service.impl

import io.cacheflow.spring.config.CacheFlowProperties
import io.cacheflow.spring.pubsub.CacheInvalidationMessage
import io.cacheflow.spring.pubsub.CacheInvalidationPublisher
import io.cacheflow.spring.pubsub.RedisCacheInvalidationSubscriber
import io.micrometer.core.instrument.Counter
import io.micrometer.core.instrument.MeterRegistry
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import org.slf4j.LoggerFactory
import org.springframework.data.redis.core.RedisTemplate
import org.springframework.stereotype.Service
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.TimeUnit

/** Implementation of CacheFlowService supporting Local -> Redis -> Edge layering. */
@Service
class CacheFlowServiceImpl(
    private val properties: CacheFlowProperties,
    private val redisTemplate: RedisTemplate<String, Any>? = null,
    private val edgeCacheService: EdgeCacheIntegrationService? = null,
    private val meterRegistry: MeterRegistry? = null,
    private val publisher: CacheInvalidationPublisher? = null,
    private val subscriber: RedisCacheInvalidationSubscriber? = null
) : CacheFlowService {
    private val cache = ConcurrentHashMap<String, CacheEntry>()
    private val localTagIndex = ConcurrentHashMap<String, MutableSet<String>>()
    private val logger = LoggerFactory.getLogger(CacheFlowServiceImpl::class.java)
    private val millisecondsPerSecond = 1_000L
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())

    // Metrics
    private val hits = meterRegistry?.counter("cacheflow.hits")
    private val misses = meterRegistry?.counter("cacheflow.misses")
    private val puts = meterRegistry?.counter("cacheflow.puts")
    private val evictions = meterRegistry?.counter("cacheflow.evictions")

    private val localHits: Counter? = meterRegistry?.counter("cacheflow.local.hits")
    private val localMisses: Counter? = meterRegistry?.counter("cacheflow.local.misses")
    private val redisHits: Counter? = meterRegistry?.counter("cacheflow.redis.hits")
    private val redisMisses: Counter? = meterRegistry?.counter("cacheflow.redis.misses")

    private val sizeGauge =
        meterRegistry?.gauge(
            "cacheflow.size",
            cache,
        ) { it.size.toDouble() }

    private val isRedisEnabled = properties.storage == CacheFlowProperties.StorageType.REDIS && redisTemplate != null
    private val isPubSubEnabled = properties.pubsub.enabled && publisher != null && subscriber != null

    override fun get(key: String): Any? {
        // 1. Check Local Cache
        val localEntry = cache[key]
        if (localEntry != null) {
            if (!isExpired(localEntry)) {
                logger.debug("Local cache hit for key: {}", key)
                localHits?.increment()
                return localEntry.value
            }
            evict(key, localOnly = true) // Explicitly evict to clean up indexes
        }
        localMisses?.increment()

        // 2. Check Redis Cache
        if (isRedisEnabled) {
            return try {
                val redisResult = redisTemplate?.opsForValue()?.get(getRedisKey(key))
                if (redisResult != null) {
                    logger.debug("Redis cache hit for key: {}", key)
                    redisHits?.increment()
                    
                    val value: Any
                    val tags: Set<String>
                    val ttl: Long
                    
                    if (redisResult is CacheEntry) {
                        value = redisResult.value
                        tags = redisResult.tags
                        // Calculate remaining TTL
                        val remainingMillis = redisResult.expiresAt - System.currentTimeMillis()
                        ttl = if (remainingMillis > 0) remainingMillis / millisecondsPerSecond else 0
                    } else {
                        // Handle legacy data or cases where CacheEntry is not used
                        value = redisResult
                        tags = emptySet()
                        ttl = properties.defaultTtl
                    }
                    
                    // Populate local cache (L1) from Redis (L2)
                    if (ttl > 0) {
                        putLocal(key, value, ttl, tags)
                    }
                    value
                } else {
                    redisMisses?.increment()
                    null
                }
            } catch (e: Exception) {
                logger.error("Error retrieving from Redis", e)
                redisMisses?.increment()
                null
            }
        }

        return null
    }

    private fun isExpired(entry: CacheEntry): Boolean = System.currentTimeMillis() > entry.expiresAt

    override fun put(
        key: String,
        value: Any,
        ttl: Long,
        tags: Set<String>,
    ) {
        puts?.increment()
        // 1. Put Local
        putLocal(key, value, ttl, tags)

        // 2. Put Redis
        if (isRedisEnabled) {
            try {
                val redisKey = getRedisKey(key)
                val expiresAt = System.currentTimeMillis() + ttl * millisecondsPerSecond
                val entry = CacheEntry(value, expiresAt, tags)
                redisTemplate?.opsForValue()?.set(redisKey, entry, ttl, TimeUnit.SECONDS)

                // Index tags in Redis
                tags.forEach { tag ->
                    redisTemplate?.opsForSet()?.add(getRedisTagKey(tag), key)
                }
            } catch (e: Exception) {
                logger.error("Error writing to Redis", e)
            }
        }
    }

    private fun putLocal(
        key: String,
        value: Any,
        ttl: Long,
        tags: Set<String>,
    ) {
        val expiresAt = System.currentTimeMillis() + ttl * millisecondsPerSecond
        cache[key] = CacheEntry(value, expiresAt, tags)

        // Update local tag index
        tags.forEach { tag ->
            localTagIndex.computeIfAbsent(tag) { ConcurrentHashMap.newKeySet() }.add(key)
        }
    }

    override fun evict(key: String) {
        evict(key, localOnly = false)
    }

    override fun evict(key: String, localOnly: Boolean) {
        evict(listOf(key), localOnly)
    }

    override fun evict(keys: Collection<String>, localOnly: Boolean) {
        evictions?.increment(keys.size.toDouble())

        // 1. Evict Local and clean up index
        val entries = keys.mapNotNull { evictLocal(it) as? CacheEntry }

        if (localOnly) {
            return
        }

        // 2. Evict Redis
        if (isRedisEnabled) {
            try {
                val redisKeys = keys.map { getRedisKey(it) }
                redisTemplate?.delete(redisKeys)

                // Clean up tag index in Redis
                entries.forEach { entry ->
                    entry.tags.forEach { tag ->
                        keys.forEach { key ->
                            redisTemplate?.opsForSet()?.remove(getRedisTagKey(tag), key)
                        }
                    }
                }

                // 3. Publish Invalidation Message
                if (isPubSubEnabled) {
                    val message = CacheInvalidationMessage(
                        type = CacheInvalidationMessage.InvalidationType.EVICT,
                        keys = keys.toList(),
                        origin = subscriber!!.getInstanceId()
                    )
                    publisher!!.publish(message)
                }

            } catch (e: Exception) {
                logger.error("Error evicting from Redis", e)
            }
        }

        // 4. Evict Edge
        if (edgeCacheService != null) {
            scope.launch {
                try {
                    keys.forEach { key ->
                        edgeCacheService.purgeCacheKey(properties.baseUrl, key).collect { result ->
                            if (!result.success) {
                                logger.warn(
                                    "Failed to purge edge cache for key {}: {}",
                                    key,
                                    result.error?.message ?: "Unknown error",
                                )
                            }
                        }
                    }
                } catch (e: Exception) {
                    logger.error("Error purging edge cache", e)
                }
            }
        }
    }

    override fun evictAll() {
        evictions?.increment()
        evictLocalAll()

        // 2. Redis Eviction
        if (isRedisEnabled) {
            try {
                // Delete all cache data keys
                val dataKeys = redisTemplate?.keys(getRedisKey("*"))
                if (!dataKeys.isNullOrEmpty()) {
                    redisTemplate?.delete(dataKeys)
                }

                // Delete all tag index keys
                val tagKeys = redisTemplate?.keys(getRedisTagKey("*"))
                if (!tagKeys.isNullOrEmpty()) {
                    redisTemplate?.delete(tagKeys)
                }

                // 3. Publish Invalidation Message - Not implemented for EVICT_ALL
            } catch (e: Exception) {
                logger.error("Error clearing Redis cache", e)
            }
        }

        if (edgeCacheService != null) {
            scope.launch {
                try {
                    edgeCacheService.purgeAll().collect {}
                } catch (e: Exception) {
                    logger.error("Error purging all from edge cache", e)
                }
            }
        }
    }

    override fun evictByTags(vararg tags: String) {
        evictions?.increment()

        tags.forEach { tag ->
            // 1. Local Eviction
            val keysToEvict = localTagIndex[tag]?.toSet() ?: emptySet()
            evict(keysToEvict)
        }
    }

    override fun evictLocal(key: String): Any? {
        val entry = cache.remove(key)
        entry?.tags?.forEach { tag ->
            localTagIndex[tag]?.remove(key)
            if (localTagIndex[tag]?.isEmpty() == true) {
                localTagIndex.remove(tag)
            }
        }
        return entry
    }

    override fun evictLocalByTags(vararg tags: String) {
        tags.forEach { tag ->
            localTagIndex.remove(tag)?.forEach { key ->
                cache.remove(key)
            }
        }
    }

    override fun evictLocalAll() {
        cache.clear()
        localTagIndex.clear()
    }

    override fun size(): Long = cache.size.toLong()

    override fun keys(): Set<String> = cache.keys.toSet()

    private fun getRedisKey(key: String): String = properties.redis.keyPrefix + "data:" + key

    private fun getRedisTagKey(tag: String): String = properties.redis.keyPrefix + "tag:" + tag
}
