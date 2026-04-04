package com.riftbound.webhook.service

import com.riftbound.webhook.model.DiscordWebhookEvent
import io.cacheflow.spring.annotation.CacheFlow
import io.cacheflow.spring.annotation.CacheFlowEvict
import org.springframework.stereotype.Service
import java.security.MessageDigest

@Service
class ContentSubmissionService {
    
    data class SubmissionResult(
        val isContent: Boolean = false,
        val submission: ContentSubmission? = null
    )
    
    data class ContentSubmission(
        val id: String,
        val content: String,
        val authorId: String,
        val channelId: String,
        val timestamp: String
    )
    
    /**
     * Processes a content submission from a Discord webhook event
     * Uses Russian Doll caching with dependencies on event processing and content analysis
     */
    @CacheFlow(
        key = "'content-submission:' + #event.id",
        dependsOn = ["content-submission", "content-analysis", "event-processing"],
        tags = ["content-submission", "discord-content"],
        ttl = 1800L, // 30 minutes for content submissions
        versioned = true
    )
    fun processContentSubmission(event: DiscordWebhookEvent): SubmissionResult {
        if (!isContentSubmission(event)) {
            return SubmissionResult(isContent = false)
        }
        
        val submission = ContentSubmission(
            id = event.id?.toString() ?: "unknown",
            content = event.content ?: "",
            authorId = event.author?.id ?: "unknown",
            channelId = event.channelId ?: "unknown",
            timestamp = event.timestamp ?: System.currentTimeMillis().toString()
        )
        
        return SubmissionResult(isContent = true, submission = submission)
    }
    
    /**
     * Determines if the event represents a content submission
     * Cached to avoid repeated content analysis for similar events
     */
    @CacheFlow(
        key = "'content-detection:' + generateContentHash(#event?.content)",
        dependsOn = ["content-analysis", "content-detection"],
        tags = ["content-detection", "content-analysis"],
        ttl = 900L, // 15 minutes for content detection results
        versioned = false
    )
    fun isContentSubmission(event: DiscordWebhookEvent?): Boolean {
        if (event == null) return false
        
        // Basic content detection - check if message has substantial content
        val content = event.content
        if (content.isNullOrBlank()) return false
        
        // Check if content meets minimum length requirements
        if (content.length < 10) return false
        
        // Check if content contains meaningful text (not just commands or spam)
        val meaningfulContent = !content.startsWith("!") && 
                              !content.startsWith("/") && 
                              !content.lowercase().contains("http") &&
                              content.split(" ").size > 3
        
        return meaningfulContent
    }
    
    /**
     * Analyzes content quality and returns a quality score
     * Cached to avoid repeated quality analysis
     */
    @CacheFlow(
        key = "'content-quality:' + generateContentHash(#content)",
        dependsOn = ["content-analysis", "content-quality"],
        tags = ["content-quality", "content-analysis"],
        ttl = 3600L, // 1 hour for quality analysis results
        versioned = false
    )
    fun analyzeContentQuality(content: String?): ContentQuality {
        if (content.isNullOrBlank()) {
            return ContentQuality(0.0, "Empty content")
        }
        
        var score = 0.0
        val feedback = mutableListOf<String>()
        
        // Length scoring
        when {
            content.length < 20 -> {
                score += 10.0
                feedback.add("Content is too short")
            }
            content.length < 50 -> {
                score += 30.0
                feedback.add("Content is short")
            }
            content.length < 100 -> {
                score += 60.0
                feedback.add("Content length is adequate")
            }
            else -> {
                score += 90.0
                feedback.add("Content length is good")
            }
        }
        
        // Word count scoring
        val wordCount = content.split("\\s+".toRegex()).size
        when {
            wordCount < 5 -> {
                score += 10.0
                feedback.add("Too few words")
            }
            wordCount < 10 -> {
                score += 30.0
                feedback.add("Few words")
            }
            wordCount < 20 -> {
                score += 60.0
                feedback.add("Adequate word count")
            }
            else -> {
                score += 90.0
                feedback.add("Good word count")
            }
        }
        
        // Character diversity scoring
        val uniqueChars = content.toSet().size
        val diversityRatio = uniqueChars.toDouble() / content.length
        if (diversityRatio > 0.6) {
            score += 80.0
            feedback.add("Good character diversity")
        } else if (diversityRatio > 0.4) {
            score += 60.0
            feedback.add("Moderate character diversity")
        } else {
            score += 30.0
            feedback.add("Low character diversity")
        }
        
        // Normalize score to 0-100 range
        score = (score / 4).coerceIn(0.0, 100.0)
        
        return ContentQuality(score, feedback.joinToString(", "))
    }
    
    /**
     * Checks for duplicate content using hash comparison
     * Cached to avoid repeated hash generation and comparison
     */
    @CacheFlow(
        key = "'duplicate-check:' + generateContentHash(#content)",
        dependsOn = ["content-analysis", "duplicate-detection"],
        tags = ["duplicate-check", "content-analysis"],
        ttl = 7200L, // 2 hours for duplicate detection (content rarely changes)
        versioned = false
    )
    fun isDuplicateContent(content: String?): Boolean {
        if (content.isNullOrBlank()) return false
        
        val hash = generateContentHash(content)
        
        // In a real implementation, this would check against a database of known content hashes
        // For now, we'll simulate by checking if the content hash starts with '0' (10% chance)
        return hash.startsWith("0")
    }
    
    /**
     * Generates a consistent hash for content comparison
     * This is a helper method used by various caching operations
     */
    private fun generateContentHash(content: String?): String {
        if (content.isNullOrBlank()) return "empty"
        
        val digest = MessageDigest.getInstance("SHA-256")
        val hash = digest.digest(content.toByteArray())
        return hash.joinToString("") { "%02x".format(it) }
    }
    
    /**
     * Evicts all content-related caches when content policies change
     */
    @CacheFlowEvict(
        tags = ["content-submission", "content-analysis", "content-quality", "duplicate-check"],
        dependsOn = ["content-analysis", "content-submission"]
    )
    fun evictContentCaches() {
        // All content-related caches will be evicted
    }
    
    /**
     * Evicts caches for specific content
     */
    @CacheFlowEvict(
        patterns = [
            "'content-submission:' + #contentId",
            "'content-detection:' + #contentHash",
            "'content-quality:' + #contentHash",
            "'duplicate-check:' + #contentHash"
        ],
        tags = ["content-submission", "content-analysis"],
        dependsOn = ["content-analysis", "content-submission"]
    )
    fun evictContentCache(contentId: String, contentHash: String) {
        // Specific content caches will be evicted
    }
    
    data class ContentQuality(
        val score: Double,
        val feedback: String
    )
}