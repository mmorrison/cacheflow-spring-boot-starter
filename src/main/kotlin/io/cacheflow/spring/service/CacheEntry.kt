package io.cacheflow.spring.service

import java.io.Serializable

/**
 * Represents an entry in the cache with its value, expiration time, and associated tags.
 */
data class CacheEntry(
    val value: Any,
    val expiresAt: Long,
    val tags: Set<String> = emptySet(),
) : Serializable
