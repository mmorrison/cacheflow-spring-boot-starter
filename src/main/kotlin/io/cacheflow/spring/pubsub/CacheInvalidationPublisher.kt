package io.cacheflow.spring.pubsub

interface CacheInvalidationPublisher {
    fun publish(message: CacheInvalidationMessage)
}
