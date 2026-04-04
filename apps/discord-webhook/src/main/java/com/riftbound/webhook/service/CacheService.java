package com.riftbound.webhook.service;

import com.riftbound.webhook.model.DiscordWebhookEvent;
import com.riftbound.webhook.model.User;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cache.annotation.CacheEvict;
import org.springframework.cache.annotation.CachePut;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

@Service
public class CacheService {
    
    private static final Logger logger = LoggerFactory.getLogger(CacheService.class);
    
    // In-memory counters for Russian Doll caching pattern
    private final ConcurrentHashMap<String, AtomicInteger> eventCounters = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, LocalDateTime> lastProcessed = new ConcurrentHashMap<>();
    
    /**
     * Cache user data by user ID
     */
    @Cacheable(value = "users", key = "#userId")
    public User getUser(String userId) {
        logger.debug("Cache miss for user: {}, fetching from source", userId);
        // This would typically fetch from a database
        // For now, we'll let the calling service handle the actual fetching
        return null;
    }
    
    /**
     * Update user cache
     */
    @CachePut(value = "users", key = "#user.id")
    public User updateUser(User user) {
        logger.debug("Updating user cache: {}", user.getUsername());
        return user;
    }
    
    /**
     * Cache webhook events by event ID to prevent duplicate processing
     */
    @Cacheable(value = "webhookEvents", key = "#eventId")
    public boolean isEventProcessed(String eventId) {
        logger.debug("Checking if event {} is processed", eventId);
        return false; // Default to not processed, will be cached when first processed
    }
    
    /**
     * Mark event as processed
     */
    @CachePut(value = "webhookEvents", key = "#eventId")
    public boolean markEventProcessed(String eventId) {
        logger.debug("Marking event {} as processed", eventId);
        return true;
    }
    
    /**
     * Cache content submissions with Russian Doll pattern
     */
    @Cacheable(value = "contentSubmissions", key = "#submissionId")
    public Object getContentSubmission(String submissionId) {
        logger.debug("Cache miss for content submission: {}", submissionId);
        return null;
    }
    
    /**
     * Update content submission cache
     */
    @CachePut(value = "contentSubmissions", key = "#submissionId")
    public Object updateContentSubmission(String submissionId, Object submission) {
        logger.debug("Updating content submission cache: {}", submissionId);
        return submission;
    }
    
    /**
     * Get event count for a specific channel (Russian Doll pattern)
     */
    public int getEventCount(String channelId) {
        return eventCounters.computeIfAbsent(channelId, k -> new AtomicInteger(0)).get();
    }
    
    /**
     * Increment event count for a channel
     */
    public int incrementEventCount(String channelId) {
        int count = eventCounters.computeIfAbsent(channelId, k -> new AtomicInteger(0))
                               .incrementAndGet();
        logger.debug("Event count for channel {}: {}", channelId, count);
        return count;
    }
    
    /**
     * Get last processed time for a channel
     */
    public LocalDateTime getLastProcessedTime(String channelId) {
        return lastProcessed.get(channelId);
    }
    
    /**
     * Update last processed time for a channel
     */
    public void updateLastProcessedTime(String channelId) {
        LocalDateTime now = LocalDateTime.now();
        lastProcessed.put(channelId, now);
        logger.debug("Updated last processed time for channel {}: {}", channelId, now);
    }
    
    /**
     * Clear specific cache entries
     */
    @CacheEvict(value = "users", key = "#userId")
    public void evictUser(String userId) {
        logger.debug("Evicting user from cache: {}", userId);
    }
    
    /**
     * Clear all webhook event cache (use with caution)
     */
    @CacheEvict(value = "webhookEvents", allEntries = true)
    public void evictAllWebhookEvents() {
        logger.warn("Evicting all webhook events from cache");
    }
    
    /**
     * Clear specific content submission
     */
    @CacheEvict(value = "contentSubmissions", key = "#submissionId")
    public void evictContentSubmission(String submissionId) {
        logger.debug("Evicting content submission from cache: {}", submissionId);
    }
    
    /**
     * Check if caching should be bypassed (e.g., for high-frequency events)
     */
    public boolean shouldBypassCache(String channelId) {
        int count = getEventCount(channelId);
        // Bypass cache if we're getting too many events from the same channel
        // This prevents cache flooding for very active channels
        return count > 1000; // Threshold for cache bypass
    }
    
    /**
     * Get cache statistics
     */
    public String getCacheStats() {
        return String.format("Active channels: %d, Total events processed: %d, Last updates: %s",
                           eventCounters.size(),
                           eventCounters.values().stream().mapToInt(AtomicInteger::get).sum(),
                           lastProcessed.size());
    }
}