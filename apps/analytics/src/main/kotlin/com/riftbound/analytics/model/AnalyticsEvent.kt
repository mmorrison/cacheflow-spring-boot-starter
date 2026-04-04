package com.riftbound.analytics.model

import java.time.Instant
import jakarta.persistence.*
import org.springframework.data.annotation.CreatedDate
import org.springframework.data.jpa.domain.support.AuditingEntityListener

/**
 * Core analytics event entity representing tracked user actions
 */
@Entity
@Table(name = "analytics_events")
@EntityListeners(AuditingEntityListener::class)
data class AnalyticsEvent(
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    val id: Long = 0,
    
    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    val eventName: EventName,
    
    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    val category: EventCategory,
    
    @Column(length = 255)
    val userId: String? = null,
    
    @Column(length = 255)
    val sessionId: String? = null,
    
    @Column(length = 2048)
    val url: String? = null,
    
    @Column(length = 1024)
    val referrer: String? = null,
    
    @Enumerated(EnumType.STRING)
    val source: EventSource? = null,
    
    @Column(length = 1000)
    val utmSource: String? = null,
    
    @Column(length = 1000)
    val utmMedium: String? = null,
    
    @Column(length = 1000)
    val utmCampaign: String? = null,
    
    @Column(length = 1000)
    val utmContent: String? = null,
    
    @Column(length = 1000)
    val utmTerm: String? = null,
    
    @ElementCollection
    @CollectionTable(name = "analytics_event_properties", joinColumns = [JoinColumn(name = "event_id")])
    val properties: Map<String, String> = mutableMapOf(),
    
    @Column(nullable = false)
    val timestamp: Instant = Instant.now(),
    
    @Column(nullable = false)
    val processed: Boolean = false,
    
    @Column(nullable = false)
    val sentToPostHog: Boolean = false,
    
    @Column(nullable = false)
    val sentToGA4: Boolean = false,
    
    @CreatedDate
    val createdAt: Instant = Instant.now()
) {
    override fun equals(other: Any?): Boolean {
        if (this === other) return true
        if (other !is AnalyticsEvent) return false
        return id == other.id
    }
    
    override fun hashCode(): Int {
        return id.hashCode()
    }
}

/**
 * Event names as specified in STA-8 tracking plan
 */
enum class EventName {
    PAGE_VIEW,
    ONBOARDING_STARTED,
    SIGNUP_COMPLETED,
    CONTENT_CLICK,
    CONTENT_VOTE,
    CONTENT_SAVE,
    CREATOR_FOLLOW,
    SUBMISSION_INITIATED,
    SUBMISSION_SUCCESS,
    DIGEST_OPT_IN,
    DIGEST_CLICK
}

/**
 * Event categories for grouping and analysis
 */
enum class EventCategory {
    ACQUISITION,
    CONVERSION,
    ENGAGEMENT,
    CONTRIBUTION,
    RETENTION
}

/**
 * Event sources for tracking origin
 */
enum class EventSource {
    WEB,
    API,
    WEBHOOK,
    EMAIL,
    MOBILE
}

/**
 * Data class for creating new analytics events
 */
data class CreateAnalyticsEvent(
    val eventName: EventName,
    val category: EventCategory,
    val userId: String? = null,
    val sessionId: String? = null,
    val url: String? = null,
    val referrer: String? = null,
    val source: EventSource = EventSource.WEB,
    val utmSource: String? = null,
    val utmMedium: String? = null,
    val utmCampaign: String? = null,
    val utmContent: String? = null,
    val utmTerm: String? = null,
    val properties: Map<String, String> = emptyMap()
)