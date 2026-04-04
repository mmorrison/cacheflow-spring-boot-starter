package com.riftbound.analytics.controller

import com.riftbound.analytics.model.CreateAnalyticsEvent
import com.riftbound.analytics.service.AnalyticsService
import com.riftbound.analytics.service.ConversionFunnelMetrics
import com.riftbound.analytics.service.EngagementMetrics
import jakarta.validation.Valid
import org.slf4j.LoggerFactory
import org.springframework.format.annotation.DateTimeFormat
import org.springframework.http.ResponseEntity
import org.springframework.web.bind.annotation.*
import java.time.Instant
import java.util.*

/**
 * REST controller for analytics event tracking and metrics
 */
@RestController
@RequestMapping("/api/analytics")
class AnalyticsController(
    private val analyticsService: AnalyticsService
) {
    
    private val logger = LoggerFactory.getLogger(AnalyticsController::class.java)
    
    /**
     * Track a generic analytics event
     */
    @PostMapping("/events")
    fun trackEvent(@Valid @RequestBody createEvent: CreateAnalyticsEvent): ResponseEntity<AnalyticsEventResponse> {
        logger.info("Received event: ${createEvent.eventName}")
        
        val event = analyticsService.trackEvent(createEvent)
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track page view event
     */
    @PostMapping("/events/page-view")
    fun trackPageView(@RequestBody request: PageViewRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackPageView(
            url = request.url,
            userId = request.userId,
            sessionId = request.sessionId,
            referrer = request.referrer,
            utmSource = request.utmSource,
            utmMedium = request.utmMedium,
            utmCampaign = request.utmCampaign,
            utmContent = request.utmContent,
            utmTerm = request.utmTerm
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track signup completed event
     */
    @PostMapping("/events/signup-completed")
    fun trackSignupCompleted(@RequestBody request: SignupCompletedRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackSignupCompleted(
            userId = request.userId,
            method = request.method,
            sessionId = request.sessionId
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track content click event
     */
    @PostMapping("/events/content-click")
    fun trackContentClick(@RequestBody request: ContentClickRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackContentClick(
            contentId = request.contentId,
            sourceType = request.sourceType,
            category = request.category,
            userId = request.userId,
            sessionId = request.sessionId
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track content vote event
     */
    @PostMapping("/events/content-vote")
    fun trackContentVote(@RequestBody request: ContentVoteRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackContentVote(
            contentId = request.contentId,
            voteType = request.voteType,
            userId = request.userId,
            sessionId = request.sessionId
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track content save event
     */
    @PostMapping("/events/content-save")
    fun trackContentSave(@RequestBody request: ContentSaveRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackContentSave(
            contentId = request.contentId,
            userId = request.userId,
            sessionId = request.sessionId
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track creator follow event
     */
    @PostMapping("/events/creator-follow")
    fun trackCreatorFollow(@RequestBody request: CreatorFollowRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackCreatorFollow(
            creatorId = request.creatorId,
            userId = request.userId,
            sessionId = request.sessionId
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track submission success event
     */
    @PostMapping("/events/submission-success")
    fun trackSubmissionSuccess(@RequestBody request: SubmissionSuccessRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackSubmissionSuccess(
            contentUrl = request.contentUrl,
            category = request.category,
            source = request.source,
            userId = request.userId,
            sessionId = request.sessionId
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track digest opt-in event
     */
    @PostMapping("/events/digest-opt-in")
    fun trackDigestOptIn(@RequestBody request: DigestOptInRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackDigestOptIn(
            frequency = request.frequency,
            userId = request.userId,
            sessionId = request.sessionId
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Track digest click event
     */
    @PostMapping("/events/digest-click")
    fun trackDigestClick(@RequestBody request: DigestClickRequest): ResponseEntity<AnalyticsEventResponse> {
        val event = analyticsService.trackDigestClick(
            digestId = request.digestId,
            contentId = request.contentId,
            userId = request.userId,
            sessionId = request.sessionId
        )
        
        return ResponseEntity.ok(AnalyticsEventResponse(
            eventId = event.id,
            eventName = event.eventName.name,
            category = event.category.name,
            userId = event.userId,
            timestamp = event.timestamp
        ))
    }
    
    /**
     * Get conversion funnel metrics
     */
    @GetMapping("/metrics/conversion-funnel")
    fun getConversionFunnelMetrics(
        @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) start: Instant,
        @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) end: Instant
    ): ResponseEntity<ConversionFunnelMetrics> {
        val metrics = analyticsService.getConversionFunnelMetrics(start, end)
        return ResponseEntity.ok(metrics)
    }
    
    /**
     * Get engagement metrics
     */
    @GetMapping("/metrics/engagement")
    fun getEngagementMetrics(
        @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) start: Instant,
        @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) end: Instant
    ): ResponseEntity<EngagementMetrics> {
        val metrics = analyticsService.getEngagementMetrics(start, end)
        return ResponseEntity.ok(metrics)
    }
    
    /**
     * Health check endpoint
     */
    @GetMapping("/health")
    fun health(): ResponseEntity<HealthResponse> {
        return ResponseEntity.ok(HealthResponse(
            status = "healthy",
            timestamp = Instant.now()
        ))
    }
}

// Request and Response DTOs

data class AnalyticsEventResponse(
    val eventId: Long,
    val eventName: String,
    val category: String,
    val userId: String?,
    val timestamp: Instant
)

data class PageViewRequest(
    val url: String,
    val userId: String? = null,
    val sessionId: String? = null,
    val referrer: String? = null,
    val utmSource: String? = null,
    val utmMedium: String? = null,
    val utmCampaign: String? = null,
    val utmContent: String? = null,
    val utmTerm: String? = null
)

data class SignupCompletedRequest(
    val userId: String,
    val method: String = "email",
    val sessionId: String? = null
)

data class ContentClickRequest(
    val contentId: String,
    val sourceType: String,
    val category: String? = null,
    val userId: String? = null,
    val sessionId: String? = null
)

data class ContentVoteRequest(
    val contentId: String,
    val voteType: String, // "up" or "down"
    val userId: String? = null,
    val sessionId: String? = null
)

data class ContentSaveRequest(
    val contentId: String,
    val userId: String? = null,
    val sessionId: String? = null
)

data class CreatorFollowRequest(
    val creatorId: String,
    val userId: String? = null,
    val sessionId: String? = null
)

data class SubmissionSuccessRequest(
    val contentUrl: String,
    val category: String? = null,
    val source: String? = null,
    val userId: String? = null,
    val sessionId: String? = null
)

data class DigestOptInRequest(
    val frequency: String, // "daily" or "weekly"
    val userId: String? = null,
    val sessionId: String? = null
)

data class DigestClickRequest(
    val digestId: String,
    val contentId: String,
    val userId: String? = null,
    val sessionId: String? = null
)

data class HealthResponse(
    val status: String,
    val timestamp: Instant
)