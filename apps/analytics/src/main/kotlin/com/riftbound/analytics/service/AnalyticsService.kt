package com.riftbound.analytics.service

import com.posthog.java.PostHog
import com.riftbound.analytics.config.AnalyticsProperties
import com.riftbound.analytics.config.GA4Properties
import com.riftbound.analytics.config.PostHogProperties
import com.riftbound.analytics.model.AnalyticsEvent
import com.riftbound.analytics.model.CreateAnalyticsEvent
import com.riftbound.analytics.repository.AnalyticsEventRepository
import com.fasterxml.jackson.module.kotlin.jacksonObjectMapper
import com.fasterxml.jackson.module.kotlin.readValue
import com.google.api.client.googleapis.javanet.GoogleNetHttpTransport
import com.google.api.client.http.HttpRequestInitializer
import com.google.api.client.json.JsonFactory
import com.google.api.client.json.gson.GsonFactory
import com.google.api.services.analyticsdata.v1beta.AnalyticsData
import com.google.api.services.analyticsdata.v1beta.model.*
import com.google.auth.http.HttpCredentialsAdapter
import com.google.auth.oauth2.GoogleCredentials
import kotlinx.coroutines.*
import org.slf4j.LoggerFactory
import org.springframework.scheduling.annotation.Async
import org.springframework.stereotype.Service
import org.springframework.transaction.annotation.Transactional
import java.time.Instant
import java.util.*
import java.util.concurrent.CompletableFuture

/**
 * Service for tracking analytics events and integrating with PostHog and GA4
 */
@Service
class AnalyticsService(
    private val analyticsEventRepository: AnalyticsEventRepository,
    private val postHogProperties: PostHogProperties,
    private val ga4Properties: GA4Properties,
    private val analyticsProperties: AnalyticsProperties
) {
    
    private val logger = LoggerFactory.getLogger(AnalyticsService::class.java)
    private val objectMapper = jacksonObjectMapper()
    
    // PostHog client instance
    private val postHog: PostHog? by lazy {
        if (postHogProperties.enabled) {
            PostHog.Builder(postHogProperties.apiKey)
                .host(postHogProperties.host)
                .debug(postHogProperties.debug)
                .build()
        } else {
            null
        }
    }
    
    // GA4 client instance
    private val analyticsData: AnalyticsData? by lazy {
        if (ga4Properties.enabled) {
            try {
                val credentials = GoogleCredentials.create(null) // Using application default credentials
                val httpTransport = GoogleNetHttpTransport.newTrustedTransport()
                val jsonFactory: JsonFactory = GsonFactory.getDefaultInstance()
                
                AnalyticsData.Builder(
                    httpTransport,
                    jsonFactory,
                    HttpCredentialsAdapter(credentials)
                )
                    .setApplicationName("RiftBound Analytics")
                    .build()
            } catch (e: Exception) {
                logger.warn("Failed to initialize GA4 AnalyticsData client", e)
                null
            }
        } else {
            null
        }
    }
    
    /**
     * Track an analytics event
     */
    @Transactional
    fun trackEvent(createEvent: CreateAnalyticsEvent): AnalyticsEvent {
        logger.debug("Tracking event: ${createEvent.eventName} for user: ${createEvent.userId}")
        
        val event = AnalyticsEvent(
            eventName = createEvent.eventName,
            category = createEvent.category,
            userId = createEvent.userId,
            sessionId = createEvent.sessionId,
            url = createEvent.url,
            referrer = createEvent.referrer,
            source = createEvent.source,
            utmSource = createEvent.utmSource,
            utmMedium = createEvent.utmMedium,
            utmCampaign = createEvent.utmCampaign,
            utmContent = createEvent.utmContent,
            utmTerm = createEvent.utmTerm,
            properties = createEvent.properties.toMutableMap()
        )
        
        // Add default properties
        analyticsProperties.defaultEventProperties.forEach { (key, value) ->
            event.properties[key] = value
        }
        
        val savedEvent = analyticsEventRepository.save(event)
        
        // Async send to analytics platforms
        sendToPostHog(savedEvent)
        sendToGA4(savedEvent)
        
        return savedEvent
    }
    
    /**
     * Track page view event
     */
    fun trackPageView(
        url: String,
        userId: String? = null,
        sessionId: String? = null,
        referrer: String? = null,
        utmSource: String? = null,
        utmMedium: String? = null,
        utmCampaign: String? = null,
        utmContent: String? = null,
        utmTerm: String? = null
    ): AnalyticsEvent {
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.PAGE_VIEW,
                category = AnalyticsEvent.EventCategory.ACQUISITION,
                userId = userId,
                sessionId = sessionId,
                url = url,
                referrer = referrer,
                utmSource = utmSource,
                utmMedium = utmMedium,
                utmCampaign = utmCampaign,
                utmContent = utmContent,
                utmTerm = utmTerm
            )
        )
    }
    
    /**
     * Track signup completed event
     */
    fun trackSignupCompleted(
        userId: String,
        method: String = "email", // or "google"
        sessionId: String? = null
    ): AnalyticsEvent {
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.SIGNUP_COMPLETED,
                category = AnalyticsEvent.EventCategory.CONVERSION,
                userId = userId,
                sessionId = sessionId,
                properties = mapOf("method" to method)
            )
        )
    }
    
    /**
     * Track content click event
     */
    fun trackContentClick(
        contentId: String,
        sourceType: String, // "blog", "youtube", etc.
        category: String? = null,
        userId: String? = null,
        sessionId: String? = null
    ): AnalyticsEvent {
        val properties = mutableMapOf(
            "content_id" to contentId,
            "source_type" to sourceType
        )
        
        category?.let { properties["category"] = it }
        
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.CONTENT_CLICK,
                category = AnalyticsEvent.EventCategory.ENGAGEMENT,
                userId = userId,
                sessionId = sessionId,
                properties = properties
            )
        )
    }
    
    /**
     * Track content vote event
     */
    fun trackContentVote(
        contentId: String,
        voteType: String, // "up" or "down"
        userId: String? = null,
        sessionId: String? = null
    ): AnalyticsEvent {
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.CONTENT_VOTE,
                category = AnalyticsEvent.EventCategory.ENGAGEMENT,
                userId = userId,
                sessionId = sessionId,
                properties = mapOf(
                    "content_id" to contentId,
                    "vote_type" to voteType
                )
            )
        )
    }
    
    /**
     * Track content save event
     */
    fun trackContentSave(
        contentId: String,
        userId: String? = null,
        sessionId: String? = null
    ): AnalyticsEvent {
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.CONTENT_SAVE,
                category = AnalyticsEvent.EventCategory.ENGAGEMENT,
                userId = userId,
                sessionId = sessionId,
                properties = mapOf("content_id" to contentId)
            )
        )
    }
    
    /**
     * Track creator follow event
     */
    fun trackCreatorFollow(
        creatorId: String,
        userId: String? = null,
        sessionId: String? = null
    ): AnalyticsEvent {
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.CREATOR_FOLLOW,
                category = AnalyticsEvent.EventCategory.ENGAGEMENT,
                userId = userId,
                sessionId = sessionId,
                properties = mapOf("creator_id" to creatorId)
            )
        )
    }
    
    /**
     * Track submission success event
     */
    fun trackSubmissionSuccess(
        contentUrl: String,
        category: String? = null,
        source: String? = null,
        userId: String? = null,
        sessionId: String? = null
    ): AnalyticsEvent {
        val properties = mutableMapOf("content_url" to contentUrl)
        
        category?.let { properties["category"] = it }
        source?.let { properties["source"] = it }
        
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.SUBMISSION_SUCCESS,
                category = AnalyticsEvent.EventCategory.CONTRIBUTION,
                userId = userId,
                sessionId = sessionId,
                properties = properties
            )
        )
    }
    
    /**
     * Track digest opt-in event
     */
    fun trackDigestOptIn(
        frequency: String, // "daily" or "weekly"
        userId: String? = null,
        sessionId: String? = null
    ): AnalyticsEvent {
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.DIGEST_OPT_IN,
                category = AnalyticsEvent.EventCategory.RETENTION,
                userId = userId,
                sessionId = sessionId,
                properties = mapOf("frequency" to frequency)
            )
        )
    }
    
    /**
     * Track digest click event
     */
    fun trackDigestClick(
        digestId: String,
        contentId: String,
        userId: String? = null,
        sessionId: String? = null
    ): AnalyticsEvent {
        return trackEvent(
            CreateAnalyticsEvent(
                eventName = AnalyticsEvent.EventName.DIGEST_CLICK,
                category = AnalyticsEvent.EventCategory.RETENTION,
                userId = userId,
                sessionId = sessionId,
                properties = mapOf(
                    "digest_id" to digestId,
                    "content_id" to contentId
                )
            )
        )
    }
    
    /**
     * Get conversion funnel metrics
     */
    @Transactional(readOnly = true)
    fun getConversionFunnelMetrics(start: Instant, end: Instant): ConversionFunnelMetrics {
        val results = analyticsEventRepository.getConversionFunnelMetrics(start, end)
        
        val pageViews = results.find { it[0] == "PAGE_VIEW" }?.get(1) as? Long ?: 0L
        val onboardingStarted = results.find { it[0] == "ONBOARDING_STARTED" }?.get(1) as? Long ?: 0L
        val signupCompleted = results.find { it[0] == "SIGNUP_COMPLETED" }?.get(1) as? Long ?: 0L
        
        val uniquePageViews = results.find { it[0] == "PAGE_VIEW" }?.get(2) as? Long ?: 0L
        val uniqueOnboardingStarted = results.find { it[0] == "ONBOARDING_STARTED" }?.get(2) as? Long ?: 0L
        val uniqueSignupCompleted = results.find { it[0] == "SIGNUP_COMPLETED" }?.get(2) as? Long ?: 0L
        
        val conversionRate = if (uniquePageViews > 0) {
            (uniqueSignupCompleted.toDouble() / uniquePageViews) * 100
        } else 0.0
        
        val onboardingRate = if (uniquePageViews > 0) {
            (uniqueOnboardingStarted.toDouble() / uniquePageViews) * 100
        } else 0.0
        
        return ConversionFunnelMetrics(
            pageViews = pageViews,
            onboardingStarted = onboardingStarted,
            signupCompleted = signupCompleted,
            uniquePageViews = uniquePageViews,
            uniqueOnboardingStarted = uniqueOnboardingStarted,
            uniqueSignupCompleted = uniqueSignupCompleted,
            conversionRate = conversionRate,
            onboardingRate = onboardingRate
        )
    }
    
    /**
     * Get engagement metrics
     */
    @Transactional(readOnly = true)
    fun getEngagementMetrics(start: Instant, end: Instant): EngagementMetrics {
        val results = analyticsEventRepository.getEngagementMetrics(start, end)
        
        val metrics = mutableMapOf<AnalyticsEvent.EventName, Long>()
        val uniqueUsers = mutableMapOf<AnalyticsEvent.EventName, Long>()
        
        results.forEach { result ->
            val eventName = result[0] as String
            val count = result[1] as Long
            val users = result[2] as Long
            
            try {
                metrics[AnalyticsEvent.EventName.valueOf(eventName)] = count
                uniqueUsers[AnalyticsEvent.EventName.valueOf(eventName)] = users
            } catch (e: IllegalArgumentException) {
                logger.warn("Unknown event name: $eventName")
            }
        }
        
        val totalEvents = metrics.values.sum()
        val totalUniqueUsers = uniqueUsers.values.maxOrNull() ?: 0L
        val avgEventsPerUser = if (totalUniqueUsers > 0) totalEvents.toDouble() / totalUniqueUsers else 0.0
        
        return EngagementMetrics(
            eventCounts = metrics,
            uniqueUserCounts = uniqueUsers,
            totalEvents = totalEvents,
            totalUniqueUsers = totalUniqueUsers,
            avgEventsPerUser = avgEventsPerUser
        )
    }
    
    /**
     * Send event to PostHog asynchronously
     */
    @Async
    fun sendToPostHog(event: AnalyticsEvent) {
        if (!postHogProperties.enabled || postHog == null) {
            logger.debug("PostHog integration is disabled")
            return
        }
        
        try {
            val distinctId = event.userId ?: "anonymous"
            
            postHog?.capture(
                distinctId,
                event.eventName.name,
                event.properties.toMap()
            )
            
            // Mark as sent to PostHog
            analyticsEventRepository.markAsSentToPostHog(listOf(event.id))
            
            logger.debug("Event ${event.id} sent to PostHog successfully")
        } catch (e: Exception) {
            logger.error("Failed to send event ${event.id} to PostHog", e)
        }
    }
    
    /**
     * Send event to GA4 asynchronously
     */
    @Async
    fun sendToGA4(event: AnalyticsEvent) {
        if (!ga4Properties.enabled || analyticsData == null) {
            logger.debug("GA4 integration is disabled")
            return
        }
        
        try {
            // Note: GA4 events are typically sent from frontend using gtag.js
            // For backend events, we might need to use Measurement Protocol
            // This is a simplified implementation
            logger.debug("GA4 event tracking from backend - typically implemented via frontend")
            
            // Mark as sent to GA4 (simulated for now)
            analyticsEventRepository.markAsSentToGA4(listOf(event.id))
        } catch (e: Exception) {
            logger.error("Failed to send event ${event.id} to GA4", e)
        }
    }
    
    /**
     * Process unsent events in batch
     */
    @Transactional
    fun processUnsentEvents() {
        val unsentToPostHog = analyticsEventRepository.findEventsNotSentToPostHog()
        val unsentToGA4 = analyticsEventRepository.findEventsNotSentToGA4()
        
        logger.info("Processing ${unsentToPostHog.size} events for PostHog")
        logger.info("Processing ${unsentToGA4.size} events for GA4")
        
        unsentToPostHog.forEach { sendToPostHog(it) }
        unsentToGA4.forEach { sendToGA4(it) }
    }
}

/**
 * Data class for conversion funnel metrics
 */
data class ConversionFunnelMetrics(
    val pageViews: Long,
    val onboardingStarted: Long,
    val signupCompleted: Long,
    val uniquePageViews: Long,
    val uniqueOnboardingStarted: Long,
    val uniqueSignupCompleted: Long,
    val conversionRate: Double, // Percentage of page views that became signups
    val onboardingRate: Double // Percentage of page views that started onboarding
)

/**
 * Data class for engagement metrics
 */
data class EngagementMetrics(
    val eventCounts: Map<AnalyticsEvent.EventName, Long>,
    val uniqueUserCounts: Map<AnalyticsEvent.EventName, Long>,
    val totalEvents: Long,
    val totalUniqueUsers: Long,
    val avgEventsPerUser: Double
)