package io.cacheflow.spring.pubsub

import com.fasterxml.jackson.databind.ObjectMapper
import io.cacheflow.spring.config.CacheFlowProperties
import org.slf4j.LoggerFactory
import org.springframework.data.redis.core.StringRedisTemplate
import org.springframework.stereotype.Component

@Component
class RedisCacheInvalidationPublisher(
    private val properties: CacheFlowProperties,
    private val redisTemplate: StringRedisTemplate,
    private val objectMapper: ObjectMapper
) : CacheInvalidationPublisher {

    private val logger = LoggerFactory.getLogger(RedisCacheInvalidationPublisher::class.java)

    override fun publish(message: CacheInvalidationMessage) {
        if (properties.pubsub.enabled) {
            try {
                val jsonMessage = objectMapper.writeValueAsString(message)
                redisTemplate.convertAndSend(properties.pubsub.channel, jsonMessage)
            } catch (e: Exception) {
                logger.error("Error publishing cache invalidation message to Redis", e)
            }
        }
    }
}
