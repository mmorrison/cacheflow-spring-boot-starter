package com.riftbound.analytics.controller

import com.fasterxml.jackson.databind.ObjectMapper
import com.riftbound.analytics.model.AnalyticsEvent
import com.riftbound.analytics.model.EventCategory
import com.riftbound.analytics.model.EventName
import com.riftbound.analytics.service.AnalyticsService
import com.riftbound.analytics.service.ConversionFunnelMetrics
import com.riftbound.analytics.service.EngagementMetrics
import org.junit.jupiter.api.Test
import org.mockito.kotlin.any
import org.mockito.kotlin.whenever
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest
import org.springframework.boot.test.mock.mockito.MockBean
import org.springframework.http.MediaType
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post
import org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath
import org.springframework.test.web.servlet.result.MockMvcResultMatchers.status
import java.time.Instant

@WebMvcTest(AnalyticsController::class)
class AnalyticsControllerTest {

    @Autowired
    lateinit var mockMvc: MockMvc

    @MockBean
    lateinit var analyticsService: AnalyticsService

    @Autowired
    lateinit var objectMapper: ObjectMapper

    @Test
    fun `should track page view via API`() {
        val request = PageViewRequest(
            url = "https://riftbound.com",
            userId = "user1"
        )

        val mockEvent = AnalyticsEvent(
            id = 1L,
            eventName = EventName.PAGE_VIEW,
            category = EventCategory.ACQUISITION,
            userId = "user1",
            url = "https://riftbound.com",
            timestamp = Instant.now()
        )

        whenever(analyticsService.trackPageView(any(), any(), any(), any(), any(), any(), any(), any(), any()))
            .thenReturn(mockEvent)

        mockMvc.perform(post("/api/analytics/events/page-view")
            .contentType(MediaType.APPLICATION_JSON)
            .content(objectMapper.writeValueAsString(request)))
            .andExpect(status().isOk)
            .andExpect(jsonPath("$.eventId").value(1))
            .andExpect(jsonPath("$.eventName").value("PAGE_VIEW"))
            .andExpect(jsonPath("$.userId").value("user1"))
    }

    @Test
    fun `should track signup completed via API`() {
        val request = SignupCompletedRequest(
            userId = "user1",
            method = "google"
        )

        val mockEvent = AnalyticsEvent(
            id = 2L,
            eventName = EventName.SIGNUP_COMPLETED,
            category = EventCategory.CONVERSION,
            userId = "user1",
            timestamp = Instant.now()
        )

        whenever(analyticsService.trackSignupCompleted(any(), any(), any()))
            .thenReturn(mockEvent)

        mockMvc.perform(post("/api/analytics/events/signup-completed")
            .contentType(MediaType.APPLICATION_JSON)
            .content(objectMapper.writeValueAsString(request)))
            .andExpect(status().isOk)
            .andExpect(jsonPath("$.eventId").value(2))
            .andExpect(jsonPath("$.eventName").value("SIGNUP_COMPLETED"))
    }

    @Test
    fun `should get conversion funnel metrics`() {
        val metrics = ConversionFunnelMetrics(
            pageViews = 100,
            onboardingStarted = 50,
            signupCompleted = 10,
            uniquePageViews = 80,
            uniqueOnboardingStarted = 40,
            uniqueSignupCompleted = 8,
            conversionRate = 10.0,
            onboardingRate = 50.0
        )

        whenever(analyticsService.getConversionFunnelMetrics(any(), any()))
            .thenReturn(metrics)

        mockMvc.perform(get("/api/analytics/metrics/conversion-funnel")
            .param("start", "2024-04-05T00:00:00Z")
            .param("end", "2024-04-05T23:59:59Z"))
            .andExpect(status().isOk)
            .andExpect(jsonPath("$.pageViews").value(100))
            .andExpect(jsonPath("$.conversionRate").value(10.0))
    }

    @Test
    fun `should return healthy status`() {
        mockMvc.perform(get("/api/analytics/health"))
            .andExpect(status().isOk)
            .andExpect(jsonPath("$.status").value("healthy"))
    }
}
