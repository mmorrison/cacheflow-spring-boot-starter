package com.riftbound.analytics

import com.riftbound.analytics.model.AnalyticsEvent
import com.riftbound.analytics.model.EventCategory
import com.riftbound.analytics.model.EventName
import com.riftbound.analytics.repository.AnalyticsEventRepository
import com.riftbound.analytics.service.AnalyticsService
import org.junit.jupiter.api.Assertions.*
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.test.context.ActiveProfiles
import org.springframework.transaction.annotation.Transactional
import java.time.Instant
import java.time.temporal.ChronoUnit

@SpringBootTest
@ActiveProfiles("test")
@Transactional
class AnalyticsIntegrationTest {

    @Autowired
    lateinit var analyticsService: AnalyticsService

    @Autowired
    lateinit var analyticsEventRepository: AnalyticsEventRepository

    @BeforeEach
    fun setup() {
        analyticsEventRepository.deleteAll()
    }

    @Test
    fun `should track page view event`() {
        val url = "https://riftbound.com/landing"
        val userId = "user-123"
        
        val event = analyticsService.trackPageView(
            url = url,
            userId = userId,
            utmSource = "twitter",
            utmMedium = "social"
        )

        assertNotNull(event.id)
        assertEquals(EventName.PAGE_VIEW, event.eventName)
        assertEquals(EventCategory.ACQUISITION, event.category)
        assertEquals(url, event.url)
        assertEquals(userId, event.userId)
        assertEquals("twitter", event.utmSource)
        assertEquals("social", event.utmMedium)
        
        val savedEvent = analyticsEventRepository.findById(event.id).orElseThrow()
        assertEquals(EventName.PAGE_VIEW, savedEvent.eventName)
    }

    @Test
    fun `should calculate conversion funnel metrics correctly`() {
        val now = Instant.now()
        val start = now.minus(1, ChronoUnit.HOURS)
        val end = now.plus(1, ChronoUnit.HOURS)

        // 1. Five Page Views from 3 unique users
        analyticsService.trackPageView("url1", "user1")
        analyticsService.trackPageView("url2", "user1")
        analyticsService.trackPageView("url1", "user2")
        analyticsService.trackPageView("url1", "user3")
        analyticsService.trackPageView("url3", "user3")

        // 2. Two Onboarding Started from 2 unique users
        analyticsService.trackEvent(
            com.riftbound.analytics.model.CreateAnalyticsEvent(
                EventName.ONBOARDING_STARTED,
                EventCategory.CONVERSION,
                userId = "user1"
            )
        )
        analyticsService.trackEvent(
            com.riftbound.analytics.model.CreateAnalyticsEvent(
                EventName.ONBOARDING_STARTED,
                EventCategory.CONVERSION,
                userId = "user2"
            )
        )

        // 3. One Signup Completed
        analyticsService.trackSignupCompleted("user1")

        val metrics = analyticsService.getConversionFunnelMetrics(start, end)

        assertEquals(5, metrics.pageViews)
        assertEquals(3, metrics.uniquePageViews)
        
        assertEquals(2, metrics.onboardingStarted)
        assertEquals(2, metrics.uniqueOnboardingStarted)
        
        assertEquals(1, metrics.signupCompleted)
        assertEquals(1, metrics.uniqueSignupCompleted)
        
        // Onboarding Rate: 2/3 = 66.67%
        assertEquals(66.66, metrics.onboardingRate, 0.1)
        
        // Conversion Rate: 1/3 = 33.33%
        assertEquals(33.33, metrics.conversionRate, 0.1)
    }

    @Test
    fun `should track engagement events and calculate metrics`() {
        val now = Instant.now()
        val start = now.minus(1, ChronoUnit.HOURS)
        val end = now.plus(1, ChronoUnit.HOURS)

        analyticsService.trackContentClick("content-1", "blog", userId = "user1")
        analyticsService.trackContentVote("content-1", "up", userId = "user1")
        analyticsService.trackContentVote("content-2", "down", userId = "user2")
        analyticsService.trackContentSave("content-1", userId = "user3")
        analyticsService.trackCreatorFollow("creator-1", userId = "user1")

        val metrics = analyticsService.getEngagementMetrics(start, end)

        assertEquals(5, metrics.totalEvents)
        assertTrue(metrics.eventCounts.containsKey(EventName.CONTENT_CLICK))
        assertTrue(metrics.eventCounts.containsKey(EventName.CONTENT_VOTE))
        assertTrue(metrics.eventCounts.containsKey(EventName.CONTENT_SAVE))
        assertTrue(metrics.eventCounts.containsKey(EventName.CREATOR_FOLLOW))
        
        assertEquals(1, metrics.eventCounts[EventName.CONTENT_CLICK])
        assertEquals(2, metrics.eventCounts[EventName.CONTENT_VOTE])
        assertEquals(1, metrics.eventCounts[EventName.CONTENT_SAVE])
        assertEquals(1, metrics.eventCounts[EventName.CREATOR_FOLLOW])
        
        // Unique users across all engagement events: user1, user2, user3 (Max 3)
        // Note: The logic in AnalyticsService uses max of unique users per event
        assertEquals(1, metrics.uniqueUserCounts[EventName.CONTENT_CLICK])
        assertEquals(2, metrics.uniqueUserCounts[EventName.CONTENT_VOTE])
        
        assertEquals(2, metrics.totalUniqueUsers) // Max of unique users per event: CONTENT_VOTE has 2
    }
    
    @Test
    fun `should track retention events`() {
        val event1 = analyticsService.trackDigestOptIn("weekly", userId = "user1")
        val event2 = analyticsService.trackDigestClick("digest-1", "content-1", userId = "user1")
        
        assertEquals(EventName.DIGEST_OPT_IN, event1.eventName)
        assertEquals(EventCategory.RETENTION, event1.category)
        assertEquals("weekly", event1.properties["frequency"])
        
        assertEquals(EventName.DIGEST_CLICK, event2.eventName)
        assertEquals(EventCategory.RETENTION, event2.category)
        assertEquals("digest-1", event2.properties["digest_id"])
    }
}
