package com.riftbound.analytics.config

import org.springframework.boot.context.properties.ConfigurationProperties
import org.springframework.validation.annotation.Validated
import jakarta.validation.constraints.NotBlank

/**
 * Configuration properties for PostHog integration
 */
@ConfigurationProperties(prefix = "analytics.posthog")
@Validated
data class PostHogProperties(
    @field:NotBlank
    val apiKey: String,
    
    val host: String = "https://app.posthog.com",
    
    val enabled: Boolean = true,
    
    val debug: Boolean = false,
    
    val batchSize: Int = 100,
    
    val flushInterval: Long = 10000 // 10 seconds
)

/**
 * Configuration properties for Google Analytics 4 integration
 */
@ConfigurationProperties(prefix = "analytics.ga4")
@Validated
data class GA4Properties(
    @field:NotBlank
    val measurementId: String,
    
    @field:NotBlank
    val apiSecret: String,
    
    val enabled: Boolean = true,
    
    val debug: Boolean = false,
    
    val batchSize: Int = 100,
    
    val flushInterval: Long = 10000 // 10 seconds
)

/**
 * Configuration properties for analytics in general
 */
@ConfigurationProperties(prefix = "analytics")
@Validated
data class AnalyticsProperties(
    val enabled: Boolean = true,
    
    val userIdCookieName: String = "riftbound_user_id",
    
    val sessionIdCookieName: String = "riftbound_session_id",
    
    val sessionTimeoutMinutes: Int = 30,
    
    val defaultEventProperties: Map<String, String> = emptyMap()
)