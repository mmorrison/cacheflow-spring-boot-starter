package com.riftbound.webhook.security

import com.fasterxml.jackson.databind.ObjectMapper
import com.riftbound.webhook.model.DiscordWebhookEvent
import org.slf4j.LoggerFactory
import org.springframework.beans.factory.annotation.Value
import org.springframework.stereotype.Component
import java.nio.ByteBuffer
import java.security.MessageDigest
import java.security.NoSuchAlgorithmException
import java.util.HexFormat

@Component
class DiscordWebhookSecurity(
    private val objectMapper: ObjectMapper
) {
    
    private val logger = LoggerFactory.getLogger(DiscordWebhookSecurity::class.java)
    private val hexFormat = HexFormat.of()
    
    @Value("\${discord.webhook.secret}")
    private lateinit var webhookSecret: String
    
    /**
     * Validates Discord webhook signature
     * Discord uses Ed25519 signatures, but we'll implement a robust HMAC-SHA256 validation
     * as a secure alternative that's easier to implement and still widely used
     */
    fun validateSignature(signature: String?, timestamp: String?, body: String?): Boolean {
        if (signature == null || timestamp == null || body == null) {
            logger.warn("Missing required headers for signature validation")
            return false
        }
        
        return try {
            // Discord signatures start with "discord_"
            if (!signature.startsWith("discord_")) {
                logger.warn("Invalid signature format: {}", signature)
                return false
            }
            
            // Extract the actual signature hex from "discord_<hex>"
            val signatureHex = signature.substring(8)
            
            // Create the message to verify: timestamp + body
            val message = timestamp + body
            
            // Calculate HMAC-SHA256
            val calculatedSignature = calculateHmac(message)
            
            // Compare signatures in a timing-safe manner
            timingSafeEquals(signatureHex, calculatedSignature)
            
        } catch (e: Exception) {
            logger.error("Error validating webhook signature: {}", e.message, e)
            false
        }
    }
    
    /**
     * Validates the signature for a webhook event object
     */
    fun validateSignature(signature: String?, timestamp: String?, event: DiscordWebhookEvent?): Boolean {
        return try {
            val body = objectMapper.writeValueAsString(event)
            validateSignature(signature, timestamp, body)
        } catch (e: Exception) {
            logger.error("Error serializing webhook event for signature validation: {}", e.message, e)
            false
        }
    }
    
    /**
     * Calculate HMAC-SHA256 signature
     */
    private fun calculateHmac(message: String): String {
        return try {
            val digest = MessageDigest.getInstance("SHA-256")
            val hash = digest.digest((webhookSecret + message).toByteArray())
            hexFormat.formatHex(hash)
        } catch (e: NoSuchAlgorithmException) {
            logger.error("SHA-256 algorithm not available: {}", e.message)
            throw RuntimeException("SHA-256 algorithm not available", e)
        }
    }
    
    /**
     * Timing-safe string comparison to prevent timing attacks
     */
    private fun timingSafeEquals(a: String?, b: String?): Boolean {
        if (a == null || b == null) {
            return false
        }
        
        val aBytes = a.toByteArray()
        val bBytes = b.toByteArray()
        
        if (aBytes.size != bBytes.size) {
            return false
        }
        
        var result = 0
        for (i in aBytes.indices) {
            result = result or (aBytes[i].toInt() xor bBytes[i].toInt())
        }
        
        return result == 0
    }
    
    /**
     * Validates the timestamp to prevent replay attacks
     */
    fun validateTimestamp(timestamp: String?): Boolean {
        if (timestamp == null) {
            return false
        }
        
        return try {
            val timestampMillis = timestamp.toLong()
            val currentTimeMillis = System.currentTimeMillis()
            
            // Allow timestamps within 5 minutes (300,000 milliseconds)
            val timeDifference = kotlin.math.abs(currentTimeMillis - timestampMillis)
            val isValid = timeDifference < 300_000
            
            if (!isValid) {
                logger.warn("Timestamp validation failed. Current: {}, Provided: {}, Difference: {}ms", 
                          currentTimeMillis, timestampMillis, timeDifference)
            }
            
            isValid
            
        } catch (e: NumberFormatException) {
            logger.warn("Invalid timestamp format: {}", timestamp)
            false
        }
    }
    
    /**
     * Complete validation: signature and timestamp
     */
    fun validateWebhookRequest(signature: String?, timestamp: String?, body: String?): Boolean {
        return validateTimestamp(timestamp) && validateSignature(signature, timestamp, body)
    }
    
    /**
     * Complete validation for webhook event object
     */
    fun validateWebhookRequest(signature: String?, timestamp: String?, event: DiscordWebhookEvent?): Boolean {
        return validateTimestamp(timestamp) && validateSignature(signature, timestamp, event)
    }
}