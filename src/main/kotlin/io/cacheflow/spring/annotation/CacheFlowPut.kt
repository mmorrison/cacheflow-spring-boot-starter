package io.cacheflow.spring.annotation

/**
 * Annotation to update an entry in the Russian Doll cache.
 * Always executes the method and updates the cache with the result.
 *
 * @param key The cache key expression (SpEL supported)
 * @param ttl Time to live for the cache entry in seconds
 * @param tags Array of tags for group-based eviction
 * @param condition Condition to determine if caching should be applied
 * @param unless Condition to determine if caching should be skipped
 */
@Target(
    AnnotationTarget.FUNCTION,
    AnnotationTarget.PROPERTY_GETTER,
    AnnotationTarget.PROPERTY_SETTER,
)
@Retention(AnnotationRetention.RUNTIME)
annotation class CacheFlowPut(
    /** The cache key expression (SpEL supported). */
    val key: String = "",
    /** Time to live for the cache entry in seconds. */
    val ttl: Long = -1,
    /** Array of tags for group-based eviction. */
    val tags: Array<String> = [],
    /** Configuration name for complex setups using CacheFlowConfigBuilder. */
    val config: String = "",
)
