package com.riftbound.analytics.repository

import com.riftbound.analytics.model.AnalyticsEvent
import org.springframework.data.jpa.repository.JpaRepository
import org.springframework.data.jpa.repository.Query
import org.springframework.data.repository.query.Param
import org.springframework.stereotype.Repository
import java.time.Instant
import java.util.*

/**
 * Spring Data JPA repository for AnalyticsEvent entities
 */
@Repository
interface AnalyticsEventRepository : JpaRepository<AnalyticsEvent, Long> {
    
    /**
     * Find events by user ID
     */
    fun findByUserId(userId: String): List<AnalyticsEvent>
    
    /**
     * Find events by session ID
     */
    fun findBySessionId(sessionId: String): List<AnalyticsEvent>
    
    /**
     * Find events by event name
     */
    fun findByEventName(eventName: AnalyticsEvent.EventName): List<AnalyticsEvent>
    
    /**
     * Find events by category
     */
    fun findByCategory(category: AnalyticsEvent.EventCategory): List<AnalyticsEvent>
    
    /**
     * Find unprocessed events
     */
    @Query("SELECT e FROM AnalyticsEvent e WHERE e.processed = false")
    fun findUnprocessedEvents(): List<AnalyticsEvent>
    
    /**
     * Find events not sent to PostHog
     */
    @Query("SELECT e FROM AnalyticsEvent e WHERE e.sentToPostHog = false")
    fun findEventsNotSentToPostHog(): List<AnalyticsEvent>
    
    /**
     * Find events not sent to GA4
     */
    @Query("SELECT e FROM AnalyticsEvent e WHERE e.sentToGA4 = false")
    fun findEventsNotSentToGA4(): List<AnalyticsEvent>
    
    /**
     * Find events within time range
     */
    @Query("SELECT e FROM AnalyticsEvent e WHERE e.timestamp BETWEEN :start AND :end")
    fun findByTimestampBetween(
        @Param("start") start: Instant, 
        @Param("end") end: Instant
    ): List<AnalyticsEvent>
    
    /**
     * Count events by event name within date range
     */
    @Query("SELECT COUNT(e) FROM AnalyticsEvent e WHERE e.eventName = :eventName AND e.timestamp BETWEEN :start AND :end")
    fun countByEventNameAndTimestampBetween(
        @Param("eventName") eventName: AnalyticsEvent.EventName,
        @Param("start") start: Instant,
        @Param("end") end: Instant
    ): Long
    
    /**
     * Get funnel events for conversion analysis
     * Returns events in order: PAGE_VIEW -> ONBOARDING_STARTED -> SIGNUP_COMPLETED
     */
    @Query("""
        SELECT e FROM AnalyticsEvent e 
        WHERE e.userId = :userId 
        AND e.eventName IN ('PAGE_VIEW', 'ONBOARDING_STARTED', 'SIGNUP_COMPLETED')
        ORDER BY e.timestamp ASC
    """)
    fun findFunnelEventsByUser(@Param("userId") userId: String): List<AnalyticsEvent>
    
    /**
     * Get engagement metrics for a user
     * CONTENT_CLICK, CONTENT_VOTE, CONTENT_SAVE, CREATOR_FOLLOW
     */
    @Query("""
        SELECT e FROM AnalyticsEvent e 
        WHERE e.userId = :userId 
        AND e.category = 'ENGAGEMENT'
        ORDER BY e.timestamp DESC
    """)
    fun findEngagementEventsByUser(@Param("userId") userId: String): List<AnalyticsEvent>
    
    /**
     * Get retention events
     * DIGEST_OPT_IN, DIGEST_CLICK
     */
    @Query("""
        SELECT e FROM AnalyticsEvent e 
        WHERE e.userId = :userId 
        AND e.category = 'RETENTION'
        ORDER BY e.timestamp DESC
    """)
    fun findRetentionEventsByUser(@Param("userId") userId: String): List<AnalyticsEvent>
    
    /**
     * Mark events as processed
     */
    @Query("UPDATE AnalyticsEvent e SET e.processed = true WHERE e.id IN :eventIds")
    fun markAsProcessed(@Param("eventIds") eventIds: List<Long>)
    
    /**
     * Mark events as sent to PostHog
     */
    @Query("UPDATE AnalyticsEvent e SET e.sentToPostHog = true WHERE e.id IN :eventIds")
    fun markAsSentToPostHog(@Param("eventIds") eventIds: List<Long>)
    
    /**
     * Mark events as sent to GA4
     */
    @Query("UPDATE AnalyticsEvent e SET e.sentToGA4 = true WHERE e.id IN :eventIds")
    fun markAsSentToGA4(@Param("eventIds") eventIds: List<Long>)
    
    /**
     * Get conversion funnel metrics
     */
    @Query("""
        SELECT 
            e.eventName,
            COUNT(e) as eventCount,
            COUNT(DISTINCT e.userId) as uniqueUsers
        FROM AnalyticsEvent e 
        WHERE e.timestamp BETWEEN :start AND :end
        AND e.eventName IN ('PAGE_VIEW', 'ONBOARDING_STARTED', 'SIGNUP_COMPLETED')
        GROUP BY e.eventName
        ORDER BY 
            CASE e.eventName
                WHEN 'PAGE_VIEW' THEN 1
                WHEN 'ONBOARDING_STARTED' THEN 2
                WHEN 'SIGNUP_COMPLETED' THEN 3
            END
    """)
    fun getConversionFunnelMetrics(
        @Param("start") start: Instant,
        @Param("end") end: Instant
    ): List<Object[]>
    
    /**
     * Get engagement metrics
     */
    @Query("""
        SELECT 
            e.eventName,
            COUNT(e) as eventCount,
            COUNT(DISTINCT e.userId) as uniqueUsers
        FROM AnalyticsEvent e 
        WHERE e.timestamp BETWEEN :start AND :end
        AND e.category = 'ENGAGEMENT'
        GROUP BY e.eventName
    """)
    fun getEngagementMetrics(
        @Param("start") start: Instant,
        @Param("end") end: Instant
    ): List<Object[]>
    
    /**
     * Get retention metrics
     */
    @Query("""
        SELECT 
            e.eventName,
            COUNT(e) as eventCount,
            COUNT(DISTINCT e.userId) as uniqueUsers
        FROM AnalyticsEvent e 
        WHERE e.timestamp BETWEEN :start AND :end
        AND e.category = 'RETENTION'
        GROUP BY e.eventName
    """)
    fun getRetentionMetrics(
        @Param("start") start: Instant,
        @Param("end") end: Instant
    ): List<Object[]>
}