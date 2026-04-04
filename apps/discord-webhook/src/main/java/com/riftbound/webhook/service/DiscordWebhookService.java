package com.riftbound.webhook.service;

import com.riftbound.webhook.model.DiscordWebhookEvent;
import com.riftbound.webhook.security.DiscordWebhookSecurity;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

@Service
public class DiscordWebhookService {
    
    private static final Logger logger = LoggerFactory.getLogger(DiscordWebhookService.class);
    
    @Autowired
    private DiscordWebhookSecurity discordWebhookSecurity;
    
    @Autowired
    private UserValidationService userValidationService;
    
    @Autowired
    private CacheService cacheService;
    
    @Autowired
    private ContentSubmissionService contentSubmissionService;
    
    /**
     * Validates the Discord webhook signature using the security component
     */
    public boolean validateWebhookSignature(String signature, String timestamp, DiscordWebhookEvent event) {
        return discordWebhookSecurity.validateWebhookRequest(signature, timestamp, event);
    }
    
    /**
     * Validates the Discord webhook signature using the security component (string body version)
     */
    public boolean validateWebhookSignature(String signature, String timestamp, String body) {
        return discordWebhookSecurity.validateWebhookRequest(signature, timestamp, body);
    }
    
    /**
     * Processes the Discord webhook event
     */
    public void processWebhookEvent(DiscordWebhookEvent event) {
        String eventId = String.valueOf(event.getId());
        
        // Check if event has already been processed (duplicate detection)
        if (cacheService.isEventProcessed(eventId)) {
            logger.info("Duplicate event detected: {}, skipping processing", eventId);
            return;
        }
        
        logger.info("Processing webhook event: {} from channel: {}", 
                   eventId, event.getChannelId());
        
        // Update cache statistics
        cacheService.incrementEventCount(event.getChannelId());
        cacheService.updateLastProcessedTime(event.getChannelId());
        
        // Check if we should bypass cache for high-frequency channels
        if (cacheService.shouldBypassCache(event.getChannelId())) {
            logger.warn("High-frequency channel detected: {}, consider implementing rate limiting", 
                       event.getChannelId());
        }
        
        // Handle different types of events
        if ("MESSAGE_CREATE".equals(event.getType())) {
            handleMessageCreate(event);
        } else if ("MESSAGE_UPDATE".equals(event.getType())) {
            handleMessageUpdate(event);
        } else if ("MESSAGE_DELETE".equals(event.getType())) {
            handleMessageDelete(event);
        } else {
            logger.info("Unhandled event type: {}", event.getType());
        }
        
        // Mark event as processed
        cacheService.markEventProcessed(eventId);
        
        // TODO: Store or forward the event to the content curation system
        logger.debug("Event content: {}", event.getContent());
    }
    
    private void handleMessageCreate(DiscordWebhookEvent event) {
        logger.info("Processing message create event from user: {}", 
                   event.getAuthor() != null ? event.getAuthor().getUsername() : "unknown");
        
        // Validate and process the user
        if (event.getAuthor() != null) {
            var validationResult = userValidationService.validateAndConvertFromDiscord(event.getAuthor());
            if (!validationResult.isValid()) {
                logger.warn("User validation failed: {}", validationResult.getErrorString());
                // Optionally, we could still process the message but mark it as from an invalid user
            } else {
                logger.debug("User validation successful for: {}", event.getAuthor().getUsername());
            }
        }
        
        // Check if this is a content submission and process it
        var submissionResult = contentSubmissionService.processContentSubmission(event);
        if (submissionResult.isContent()) {
            logger.info("Content submission processed: {} from channel: {}", 
                       submissionResult.getSubmission().getId(), event.getChannelId());
            // TODO: Integrate with the content curation system
        }
    }
    
    private void handleMessageUpdate(DiscordWebhookEvent event) {
        logger.info("Processing message update event for message: {}", event.getId());
        // TODO: Handle message updates
    }
    
    private void handleMessageDelete(DiscordWebhookEvent event) {
        logger.info("Processing message delete event for message: {}", event.getId());
        // TODO: Handle message deletions
    }
    
    /**
     * Determines if the event represents a content submission
     */
    private boolean isContentSubmission(DiscordWebhookEvent event) {
        return contentSubmissionService.isContentSubmission(event);
    }
    
    /**
     * Basic HMAC-SHA256 calculation (placeholder for Ed25519)
     */
    private String calculateHmac(String content) {
        // This method is no longer needed as we're using DiscordWebhookSecurity
        // Keeping it as a placeholder for potential future use
        logger.warn("calculateHmac called - should use DiscordWebhookSecurity instead");
        return "";
    }
}