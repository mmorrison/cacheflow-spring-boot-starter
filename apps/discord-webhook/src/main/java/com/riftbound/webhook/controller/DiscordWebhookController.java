package com.riftbound.webhook.controller;

import com.riftbound.webhook.model.DiscordWebhookEvent;
import com.riftbound.webhook.service.DiscordWebhookService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/webhooks")
public class DiscordWebhookController {
    
    private static final Logger logger = LoggerFactory.getLogger(DiscordWebhookController.class);
    
    @Autowired
    private DiscordWebhookService discordWebhookService;
    
    @PostMapping("/discord")
    public ResponseEntity<String> handleDiscordWebhook(
            @RequestBody DiscordWebhookEvent webhookEvent,
            @RequestHeader("X-Signature-Ed25519") String signature,
            @RequestHeader("X-Signature-Timestamp") String timestamp) {
        
        logger.info("Received Discord webhook event: {}", webhookEvent.getId());
        
        try {
            // Validate the webhook signature
            if (!discordWebhookService.validateWebhookSignature(signature, timestamp, webhookEvent)) {
                logger.warn("Invalid webhook signature received");
                return ResponseEntity.badRequest().body("Invalid signature");
            }
            
            // Process the webhook event
            discordWebhookService.processWebhookEvent(webhookEvent);
            
            return ResponseEntity.ok("Webhook received and processed successfully");
            
        } catch (Exception e) {
            logger.error("Error processing Discord webhook event: {}", e.getMessage(), e);
            return ResponseEntity.internalServerError().body("Error processing webhook");
        }
    }
    
    @GetMapping("/health")
    public ResponseEntity<String> health() {
        return ResponseEntity.ok("Discord webhook integration is running");
    }
}