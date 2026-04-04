package com.riftbound.webhook.controller

import com.riftbound.webhook.model.DiscordWebhookEvent
import com.riftbound.webhook.service.DiscordWebhookService
import org.slf4j.LoggerFactory
import org.springframework.http.ResponseEntity
import org.springframework.web.bind.annotation.*

@RestController
@RequestMapping("/api/webhooks")
class DiscordWebhookController(
    private val discordWebhookService: DiscordWebhookService
) {
    
    private val logger = LoggerFactory.getLogger(DiscordWebhookController::class.java)
    
    @PostMapping("/discord")
    fun handleDiscordWebhook(
        @RequestBody webhookEvent: DiscordWebhookEvent,
        @RequestHeader("X-Signature-Ed25519") signature: String,
        @RequestHeader("X-Signature-Timestamp") timestamp: String
    ): ResponseEntity<String> {
        
        logger.info("Received Discord webhook event: {}", webhookEvent.id)
        
        return try {
            // Validate the webhook signature
            if (!discordWebhookService.validateWebhookSignature(signature, timestamp, webhookEvent)) {
                logger.warn("Invalid webhook signature received")
                ResponseEntity.badRequest().body("Invalid signature")
            } else {
                // Process the webhook event
                discordWebhookService.processWebhookEvent(webhookEvent)
                ResponseEntity.ok("Webhook received and processed successfully")
            }
            
        } catch (e: Exception) {
            logger.error("Error processing Discord webhook event: {}", e.message, e)
            ResponseEntity.internalServerError().body("Error processing webhook")
        }
    }
    
    @GetMapping("/health")
    fun health(): ResponseEntity<String> {
        return ResponseEntity.ok("Discord webhook integration is running")
    }
}