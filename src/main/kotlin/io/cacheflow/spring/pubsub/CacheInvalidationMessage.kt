package io.cacheflow.spring.pubsub

import java.io.Serializable

data class CacheInvalidationMessage(
    val type: InvalidationType,
    val keys: List<String>,
    val origin: String
) : Serializable {
    enum class InvalidationType {
        EVICT, EVICT_ALL
    }
}
