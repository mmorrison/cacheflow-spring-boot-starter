package com.riftbound.analytics

import org.springframework.boot.SpringApplication
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.context.properties.ConfigurationPropertiesScan
import org.springframework.boot.actuate.web.exchanges.HttpExchangeRepository
import org.springframework.boot.actuate.web.exchanges.InMemoryHttpExchangeRepository
import org.springframework.context.annotation.Bean
import org.springframework.data.jpa.repository.config.EnableJpaRepositories

/**
 * Spring Boot application for conversion tracking and analytics integration.
 * Implements PostHog and GA4 event tracking as specified in STA-8 tracking plan.
 */
@SpringBootApplication
@ConfigurationPropertiesScan("com.riftbound.analytics.config")
@EnableJpaRepositories("com.riftbound.analytics.repository")
class AnalyticsApplication {

    @Bean
    fun httpExchangeRepository(): HttpExchangeRepository = InMemoryHttpExchangeRepository()
}

fun main(args: Array<String>) {
    SpringApplication.run(AnalyticsApplication::class.java, *args)
}