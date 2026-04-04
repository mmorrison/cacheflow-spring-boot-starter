package com.riftbound.webhook.service

import com.riftbound.webhook.model.DiscordWebhookEvent
import org.slf4j.LoggerFactory
import org.springframework.stereotype.Service

@Service
class DiscordWebhookService(
    private val discordWebhookSecurity: DiscordWebhookSecurity,
    private val userValidationService: UserValidationService,
    private val cacheService: CacheService,
    private val contentSubmissionService: ContentSubmissionService
) {
    
    private val logger = LoggerFactory.getLogger(DiscordWebhookService::class.java)
    
    /**
     * Validates the Discord webhook signature using the security component
     */
    fun validateWebhookSignature(signature: String?, timestamp: String?, event: DiscordWebhookEvent?): Boolean {
        return discordWebhookSecurity.validateWebhookRequest(signature, timestamp, event)
    }
    
    /**
     * Validates the Discord webhook signature using the security component (string body version)
     */
    fun validateWebhookSignature(signature: String?, timestamp: String?, body: String?): Boolean {
        return discordWebhookSecurity.validateWebhookRequest(signature, timestamp, body)
    }
    
    /**
     * Processes the Discord webhook event
     */
    fun processWebhookEvent(event: DiscordWebhookEvent?) {
        if (event == null) {
            logger.warn("Null event received, skipping processing")
            return
        }
        
        val eventId = event.id?.toString() ?: "unknown"
        
        // Check if event has already been processed (duplicate detection)
        if (cacheService.isEventProcessed(eventId)) {
            logger.info("Duplicate event detected: {}, skipping processing", eventId)
            return
        }
        
        logger.info("Processing webhook event: {} from channel: {}", 
                   eventId, event.channelId)
        
        // Update cache statistics
        event.channelId?.let { channelId ->
            cacheService.incrementEventCount(channelId)
            cacheService.updateLastProcessedTime(channelId)
            
            // Check if we should bypass cache for high-frequency channels
            if (cacheService.shouldBypassCache(channelId)) {
                logger.warn("High-frequency channel detected: {}, consider implementing rate limiting", 
                           channelId)
            }
        }
        
        // Handle different types of events
        when (event.type) {
            "MESSAGE_CREATE" -> handleMessageCreate(event)
            "MESSAGE_UPDATE" -> handleMessageUpdate(event)
            "MESSAGE_DELETE" -> handleMessageDelete(event)
            else -> logger.info("Unhandled event type: {}", event.type)
        }
        
        // Mark event as processed
        cacheService.markEventProcessed(eventId)
        
        // TODO: Store or forward the event to the content curation system
        logger.debug("Event content: {}", event.content)
    }
    
    private fun handleMessageCreate(event: DiscordWebhookEvent) {
        logger.info("Processing message create event from user: {}", 
                   event.author?.username ?: "unknown")
        
        // Validate and process the user
        event.author?.let { author ->
            val validationResult = userValidationService.validateAndConvertFromDiscord(author)
            if (!validationResult.isValid()) {
                logger.warn("User validation failed: {}", validationResult.getErrorString())
                // Optionally, we could still process the message but mark it as from an invalid user
            } else {
                logger.debug("User validation successful for: {}", author.username)
            }
        }
        
        // Check if this is a content submission and process it
        val submissionResult = contentSubmissionService.processContentSubmission(event)
        if (submissionResult.isContent) {
            logger.info("Content submission processed: {} from channel: {}", 
                       submissionResult.submission?.id, event.channelId)
            // TODO: Integrate with the content curation system
        }
    }
    
    private fun handleMessageUpdate(event: DiscordWebhookEvent) {
        logger.info("Processing message update event for message: {}", event.id)
        // TODO: Handle message updates
    }
    
    private fun handleMessageDelete(event: DiscordWebhookEvent) {
        logger.info("Processing message delete event for message: {}", event.id)
        // TODO: Handle message deletions
    }
    
    /**
     * Determines if the event represents a content submission
     */
    private fun isContentSubmission(event: DiscordWebhookEvent): Boolean {
        return contentSubmissionService.isContentSubmission(event)
    }
}