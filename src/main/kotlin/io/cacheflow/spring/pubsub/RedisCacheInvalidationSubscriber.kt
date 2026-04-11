package io.cacheflow.spring.pubsub

import com.fasterxml.jackson.databind.ObjectMapper
import io.cacheflow.spring.service.CacheFlow
import org.slf4j.LoggerFactory
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.context.annotation.Lazy
import org.springframework.data.redis.connection.Message
import org.springframework.data.redis.connection.MessageListener
import org.springframework.stereotype.Component
import java.util.UUID

@Component
class RedisCacheInvalidationSubscriber(
    private val objectMapper: ObjectMapper
) : MessageListener {

    private val logger = LoggerFactory.getLogger(RedisCacheInvalidationSubscriber::class.java)
    private val instanceId = UUID.randomUUID().toString()

    @Lazy
    @Autowired
    private lateinit var cacheFlow: CacheFlow

    override fun onMessage(message: Message, pattern: ByteArray?) {
        try {
            val jsonMessage = message.toString()
            val invalidationMessage = objectMapper.readValue(jsonMessage, CacheInvalidationMessage::class.java)

            if (invalidationMessage.origin == instanceId) {
                logger.debug("Skipping self-originated invalidation message")
                return
            }

            logger.info("Received invalidation message: {}", invalidationMessage)

            when (invalidationMessage.type) {
                CacheInvalidationMessage.InvalidationType.EVICT -> {
                    cacheFlow.evict(invalidationMessage.keys, localOnly = true)
                }
            }
        } catch (e: Exception) {
            logger.error("Error processing cache invalidation message", e)
        }
    }

    fun getInstanceId(): String = instanceId
}
