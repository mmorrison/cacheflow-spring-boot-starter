package com.riftbound.webhook.service

import io.cacheflow.spring.annotation.CacheFlow
import io.cacheflow.spring.annotation.CacheFlowEvict
import org.springframework.stereotype.Service

@Service
class CacheService {
    
    private val processedEvents = mutableSetOf<String>()
    private val channelStats = mutableMapOf<String, ChannelStatistics>()
    
    data class ChannelStatistics(
        var eventCount: Int = 0,
        var lastProcessedTime: Long = 0
    )
    
    /**
     * Check if event has been processed using CacheFlow with dependency tracking
     * Dependencies: ["event-processing", "discord-events"]
     * Tags: ["processed-events", "discord"]
     */
    @CacheFlow(
        key = "'processed-event:' + #eventId",
        dependsOn = ["event-processing", "discord-events"],
        tags = ["processed-events", "discord"],
        ttl = 3600L, // 1 hour TTL
        versioned = true
    )
    fun isEventProcessed(eventId: String): Boolean {
        return processedEvents.contains(eventId)
    }
    
    /**
     * Mark event as processed with automatic dependency invalidation
     * This will invalidate any caches that depend on "event-processing" or "discord-events"
     */
    @CacheFlowEvict(
        patterns = ["'processed-event:' + #eventId"],
        tags = ["processed-events"],
        dependsOn = ["event-processing", "discord-events"]
    )
    fun markEventProcessed(eventId: String): Boolean {
        processedEvents.add(eventId)
        return true
    }
    
    /**
     * Increment event count with Russian Doll caching
     * Dependencies: ["channel-stats", "discord-channel-activity"]
     * Tags: ["channel-metrics", "discord"]
     */
    @CacheFlow(
        key = "'channel-stats:' + #channelId",
        dependsOn = ["channel-stats", "discord-channel-activity"],
        tags = ["channel-metrics", "discord"],
        ttl = 1800L, // 30 minutes TTL
        versioned = true
    )
    fun incrementEventCount(channelId: String) {
        val stats = channelStats.getOrPut(channelId) { ChannelStatistics() }
        stats.eventCount++
    }
    
    /**
     * Update last processed time with automatic cache invalidation for dependent caches
     */
    @CacheFlow(
        key = "'channel-last-processed:' + #channelId",
        dependsOn = ["channel-stats", "discord-channel-activity"],
        tags = ["channel-timing", "discord"],
        ttl = 900L, // 15 minutes TTL
        versioned = true
    )
    fun updateLastProcessedTime(channelId: String) {
        val stats = channelStats.getOrPut(channelId) { ChannelStatistics() }
        stats.lastProcessedTime = System.currentTimeMillis()
    }
    
    /**
     * Check if cache should be bypassed for high-frequency channels
     * Uses fragment caching with multiple dependencies
     */
    @CacheFlow(
        key = "'channel-bypass:' + #channelId",
        dependsOn = ["channel-stats", "discord-channel-activity", "high-frequency-channels"],
        tags = ["channel-control", "rate-limiting"],
        ttl = 300L, // 5 minutes TTL for rate limiting decisions
        versioned = true
    )
    fun shouldBypassCache(channelId: String): Boolean {
        val stats = channelStats[channelId]
        return stats?.eventCount ?: 0 > 100 // Bypass cache for high-frequency channels
    }
    
    /**
     * Get comprehensive channel statistics with fragment composition
     * This demonstrates Russian Doll caching by composing multiple cached fragments
     */
    @CacheFlow(
        key = "'channel-comprehensive-stats:' + #channelId",
        dependsOn = ["channel-stats", "discord-channel-activity", "channel-metrics"],
        tags = ["channel-analytics", "discord"],
        ttl = 600L, // 10 minutes TTL for analytics
        versioned = true
    )
    fun getChannelStatistics(channelId: String): ChannelStatistics? {
        return channelStats[channelId]
    }
    
    /**
     * Clear all processed events with group-based eviction
     * This will evict all caches tagged with "processed-events"
     */
    @CacheFlowEvict(
        tags = ["processed-events"],
        dependsOn = ["event-processing", "discord-events"]
    )
    fun clearProcessedEvents() {
        processedEvents.clear()
        // Also clear the channel stats since they're related
        channelStats.clear()
    }
    
    /**
     * Clear cache for specific channel with targeted eviction
     * Evicts all caches related to the specific channel
     */
    @CacheFlowEvict(
        patterns = [
            "'channel-stats:' + #channelId",
            "'channel-last-processed:' + #channelId", 
            "'channel-bypass:' + #channelId",
            "'channel-comprehensive-stats:' + #channelId"
        ],
        tags = ["channel-metrics", "channel-timing", "channel-control", "channel-analytics"],
        dependsOn = ["channel-stats", "discord-channel-activity"]
    )
    fun clearChannelCache(channelId: String) {
        channelStats.remove(channelId)
    }
    
    /**
     * Get global cache statistics for monitoring
     */
    fun getCacheStatistics(): Map<String, Int> {
        return mapOf(
            "processedEventsCount" to processedEvents.size,
            "activeChannelsCount" to channelStats.size,
            "totalEventsProcessed" to channelStats.values.sumOf { it.eventCount }
        )
    }
}