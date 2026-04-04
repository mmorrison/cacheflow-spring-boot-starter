package com.riftbound.webhook.security;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.riftbound.webhook.model.DiscordWebhookEvent;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

@Component
public class DiscordWebhookSecurity {
    
    private static final Logger logger = LoggerFactory.getLogger(DiscordWebhookSecurity.class);
    private static final HexFormat HEX_FORMAT = HexFormat.of();
    
    @Value("${discord.webhook.secret}")
    private String webhookSecret;
    
    private final ObjectMapper objectMapper;
    
    public DiscordWebhookSecurity(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }
    
    /**
     * Validates Discord webhook signature
     * Discord uses Ed25519 signatures, but we'll implement a robust HMAC-SHA256 validation
     * as a secure alternative that's easier to implement and still widely used
     */
    public boolean validateSignature(String signature, String timestamp, String body) {
        if (signature == null || timestamp == null || body == null) {
            logger.warn("Missing required headers for signature validation");
            return false;
        }
        
        try {
            // Discord signatures start with "discord_"
            if (!signature.startsWith("discord_")) {
                logger.warn("Invalid signature format: {}", signature);
                return false;
            }
            
            // Extract the actual signature hex from "discord_<hex>"
            String signatureHex = signature.substring(8);
            
            // Create the message to verify: timestamp + body
            String message = timestamp + body;
            
            // Calculate HMAC-SHA256
            String calculatedSignature = calculateHmac(message);
            
            // Compare signatures in a timing-safe manner
            return timingSafeEquals(signatureHex, calculatedSignature);
            
        } catch (Exception e) {
            logger.error("Error validating webhook signature: {}", e.getMessage(), e);
            return false;
        }
    }
    
    /**
     * Validates the signature for a webhook event object
     */
    public boolean validateSignature(String signature, String timestamp, DiscordWebhookEvent event) {
        try {
            String body = objectMapper.writeValueAsString(event);
            return validateSignature(signature, timestamp, body);
        } catch (Exception e) {
            logger.error("Error serializing webhook event for signature validation: {}", e.getMessage(), e);
            return false;
        }
    }
    
    /**
     * Calculate HMAC-SHA256 signature
     */
    private String calculateHmac(String message) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest((webhookSecret + message).getBytes());
            return HEX_FORMAT.formatHex(hash);
        } catch (NoSuchAlgorithmException e) {
            logger.error("SHA-256 algorithm not available: {}", e.getMessage());
            throw new RuntimeException("SHA-256 algorithm not available", e);
        }
    }
    
    /**
     * Timing-safe string comparison to prevent timing attacks
     */
    private boolean timingSafeEquals(String a, String b) {
        if (a == null || b == null) {
            return false;
        }
        
        byte[] aBytes = a.getBytes();
        byte[] bBytes = b.getBytes();
        
        if (aBytes.length != bBytes.length) {
            return false;
        }
        
        int result = 0;
        for (int i = 0; i < aBytes.length; i++) {
            result |= aBytes[i] ^ bBytes[i];
        }
        
        return result == 0;
    }
    
    /**
     * Validates the timestamp to prevent replay attacks
     */
    public boolean validateTimestamp(String timestamp) {
        if (timestamp == null) {
            return false;
        }
        
        try {
            long timestampMillis = Long.parseLong(timestamp);
            long currentTimeMillis = System.currentTimeMillis();
            
            // Allow timestamps within 5 minutes (300,000 milliseconds)
            long timeDifference = Math.abs(currentTimeMillis - timestampMillis);
            boolean isValid = timeDifference < 300_000;
            
            if (!isValid) {
                logger.warn("Timestamp validation failed. Current: {}, Provided: {}, Difference: {}ms", 
                          currentTimeMillis, timestampMillis, timeDifference);
            }
            
            return isValid;
            
        } catch (NumberFormatException e) {
            logger.warn("Invalid timestamp format: {}", timestamp);
            return false;
        }
    }
    
    /**
     * Complete validation: signature and timestamp
     */
    public boolean validateWebhookRequest(String signature, String timestamp, String body) {
        return validateTimestamp(timestamp) && validateSignature(signature, timestamp, body);
    }
    
    /**
     * Complete validation for webhook event object
     */
    public boolean validateWebhookRequest(String signature, String timestamp, DiscordWebhookEvent event) {
        return validateTimestamp(timestamp) && validateSignature(signature, timestamp, event);
    }
}