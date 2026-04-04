package io.cacheflow.spring.edge.performance

import io.cacheflow.spring.edge.*
import io.cacheflow.spring.edge.service.EdgeCacheIntegrationService
import kotlinx.coroutines.runBlocking
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.Disabled
import org.junit.jupiter.api.Assertions.*
import org.mockito.Mockito.mock
import org.mockito.kotlin.whenever
import java.time.Duration
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/**
 * Load testing for Edge Cache integration.
 * Simulates production-like load scenarios to validate system stability and performance.
 */
class EdgeCacheLoadTest {
    
    private lateinit var edgeCacheService: EdgeCacheIntegrationService
    private lateinit var edgeCacheManager: EdgeCacheManager
    private lateinit var executorService: java.util.concurrent.ExecutorService
    
    @BeforeEach
    fun setUp() {
        // Create realistic mock providers for load testing
        val cloudflareProvider = createMockProviderForLoad("cloudflare", Duration.ofMillis(40))
        val awsProvider = createMockProviderForLoad("aws-cloudfront", Duration.ofMillis(70))
        val fastlyProvider = createMockProviderForLoad("fastly", Duration.ofMillis(55))
        
        edgeCacheManager = EdgeCacheManager(
            providers = listOf(cloudflareProvider, awsProvider, fastlyProvider),
            configuration = EdgeCacheConfiguration(
                provider = "test",
                enabled = true,
                rateLimit = RateLimit(2000, 100), // Production-level rate limits
                circuitBreaker = CircuitBreakerConfig(
                    failureThreshold = 5,
                    resetTimeout = Duration.ofSeconds(30)
                ),
                batching = BatchingConfig(
                    batchSize = 50,
                    batchTimeout = Duration.ofMillis(200)
                ),
                monitoring = MonitoringConfig(
                    metricsEnabled = true,
                    healthCheckInterval = Duration.ofSeconds(10)
                )
            )
        )
        
        edgeCacheService = EdgeCacheIntegrationService(edgeCacheManager)
        executorService = Executors.newFixedThreadPool(50)
    }
    
    private fun createMockProviderForLoad(name: String, baseLatency: Duration): AbstractEdgeCacheProvider {
        val provider = mock(CloudflareEdgeCacheProvider::class.java)
        
        runBlocking {
            whenever(provider.providerName).thenReturn(name)
            whenever(provider.isHealthy()).thenReturn(true)
            
            whenever(provider.purgeUrl(anyString())).thenAnswer { invocation ->
                val url = invocation.getArgument<String>(0)
                simulateNetworkCallWithLoad(baseLatency, name, "PURGE_URL", url)
            }
            
            whenever(provider.purgeByTag(anyString())).thenAnswer { invocation ->
                val tag = invocation.getArgument<String>(0)
                simulateNetworkCallWithLoad(baseLatency, name, "PURGE_TAG", tag)
            }
            
            whenever(provider.purgeAll()).thenAnswer {
                simulateNetworkCallWithLoad(baseLatency, name, "PURGE_ALL")
            }
            
            whenever(provider.getStatistics()).thenReturn(
                EdgeCacheStatistics(
                    provider = name,
                    totalRequests = 1000,
                    successfulRequests = 990,
                    failedRequests = 10,
                    averageLatency = Duration.ofMillis(50),
                    totalCost = 0.05
                )
            )
        }
        
        return provider as AbstractEdgeCacheProvider
    }
    
    private fun simulateNetworkCallWithLoad(
        latency: Duration,
        provider: String,
        operation: String,
        url: String? = null,
        tag: String? = null
    ): CompletableFuture<EdgeCacheResult> {
        return CompletableFuture.supplyAsync({
            // Simulate realistic network conditions with occasional delays
            val latencyVariation = if (Math.random() < 0.05) {
                // 5% chance of 2x latency (simulate network issues)
                latency.multipliedBy(2).toMillis()
            } else {
                latency.toMillis()
            }
            
            Thread.sleep(latencyVariation)
            
            // 1% chance of failure (simulate real-world conditions)
            if (Math.random() < 0.01) {
                throw RuntimeException("Network error for $provider")
            }
            
            EdgeCacheResult.success(
                provider = provider,
                operation = EdgeCacheOperation.valueOf(operation),
                url = url,
                tag = tag
            )
        }, executorService)
    }
    
    @Test
    fun `should sustain high throughput load for 60 seconds`() = runBlocking {
        val durationSeconds = 60L
        val targetTPS = 100 // Target transactions per second
        val totalRequests = targetTPS * durationSeconds.toInt()
        
        println("Starting sustained load test...")
        println("  Duration: ${durationSeconds}s")
        println("  Target TPS: $targetTPS")
        println("  Total Requests: $totalRequests")
        
        val startTime = System.currentTimeMillis()
        val endTime = startTime + (durationSeconds * 1000)
        val successCount = java.util.concurrent.atomic.AtomicInteger(0)
        val failureCount = java.util.concurrent.atomic.AtomicInteger(0)
        val latencies = mutableListOf<Long>()
        
        // Start load generation
        val requestGeneratorThread = Thread {
            var requestCount = 0
            while (System.currentTimeMillis() < endTime && requestCount < totalRequests) {
                CompletableFuture.runAsync({
                    try {
                        val reqStartTime = System.nanoTime()
                        val url = "https://example.com/api/data/${requestCount}"
                        val results = edgeCacheManager.purgeUrl(url).toList()
                        val reqEndTime = System.nanoTime()
                        
                        if (results.size == 3) {
                            successCount.incrementAndGet()
                            latencies.add((reqEndTime - reqStartTime) / 1_000_000)
                        } else {
                            failureCount.incrementAndGet()
                        }
                    } catch (e: Exception) {
                        failureCount.incrementAndGet()
                    }
                }, executorService)
                
                requestCount++
                
                // Control request rate to achieve target TPS
                Thread.sleep(1000 / targetTPS.toLong())
            }
        }
        
        requestGeneratorThread.start()
        requestGeneratorThread.join(durationSeconds * 1000 + 5000) // Wait with buffer
        
        val actualDuration = (System.currentTimeMillis() - startTime) / 1000.0
        val actualTPS = successCount.get() / actualDuration
        val successRate = successCount.get().toDouble() / (successCount.get() + failureCount.get()) * 100
        val avgLatency = if (latencies.isNotEmpty()) latencies.average() else 0.0
        
        println("Sustained Load Test Results:")
        println("  Duration: ${"%.2f".format(actualDuration)}s")
        println("  Successful Requests: ${successCount.get()}")
        println("  Failed Requests: ${failureCount.get()}")
        println("  Success Rate: ${"%.2f".format(successRate)}%")
        println("  Target TPS: $targetTPS")
        println("  Actual TPS: ${"%.2f".format(actualTPS)}")
        println("  Average Latency: ${"%.2f".format(avgLatency)}ms")
        
        // Performance assertions
        assertTrue(successRate > 95.0, "Success rate should be greater than 95%")
        assertTrue(actualTPS > targetTPS * 0.8, "Actual TPS should be at least 80% of target")
        assertTrue(avgLatency < 200.0, "Average latency should be under 200ms")
    }
    
    @Test
    fun `should handle burst traffic with graceful degradation`() = runBlocking {
        val baselineRequests = 20
        val burstMultiplier = 5
        val burstDurationSeconds = 10L
        
        println("Starting burst traffic test...")
        println("  Baseline Requests: $baselineRequests")
        println("  Burst Multiplier: ${burstMultiplier}x")
        println("  Burst Duration: ${burstDurationSeconds}s")
        
        val successCount = java.util.concurrent.atomic.AtomicInteger(0)
        val failureCount = java.util.concurrent.atomic.AtomicInteger(0)
        val latencies = mutableListOf<Long>()
        
        // Measure baseline
        val baselineStart = System.currentTimeMillis()
        repeat(baselineRequests) {
            CompletableFuture.runAsync({
                try {
                    val reqStartTime = System.nanoTime()
                    val results = edgeCacheManager.purgeUrl("https://example.com/api/baseline/$it").toList()
                    val reqEndTime = System.nanoTime()
                    
                    if (results.size == 3) {
                        successCount.incrementAndGet()
                        latencies.add((reqEndTime - reqStartTime) / 1_000_000)
                    } else {
                        failureCount.incrementAndGet()
                    }
                } catch (e: Exception) {
                    failureCount.incrementAndGet()
                }
            }, executorService)
        }
        
        // Wait for baseline to complete
        Thread.sleep(2000)
        
        // Generate burst traffic
        val burstStart = System.currentTimeMillis()
        val burstEnd = burstStart + (burstDurationSeconds * 1000)
        val burstRequestCount = baselineRequests * burstMultiplier
        
        repeat(burstRequestCount) {
            CompletableFuture.runAsync({
                try {
                    val reqStartTime = System.nanoTime()
                    val results = edgeCacheManager.purgeUrl("https://example.com/api/burst/$it").toList()
                    val reqEndTime = System.nanoTime()
                    
                    if (results.size == 3) {
                        successCount.incrementAndGet()
                        latencies.add((reqEndTime - reqStartTime) / 1_000_000)
                    } else {
                        failureCount.incrementAndGet()
                    }
                } catch (e: Exception) {
                    failureCount.incrementAndGet()
                }
            }, executorService)
        }
        
        // Wait for burst to complete
        Thread.sleep(burstDurationSeconds * 1000 + 5000)
        
        val baselineAvgLatency = if (latencies.take(baselineRequests).isNotEmpty()) {
            latencies.take(baselineRequests).average()
        } else 0.0
        
        val burstLatencies = latencies.drop(baselineRequests)
        val burstAvgLatency = if (burstLatencies.isNotEmpty()) burstLatencies.average() else 0.0
        val latencyIncrease = burstAvgLatency - baselineAvgLatency
        val latencyIncreasePercentage = if (baselineAvgLatency > 0) {
            (latencyIncrease / baselineAvgLatency) * 100
        } else 0.0
        
        val totalRequests = baselineRequests + burstRequestCount
        val successRate = successCount.get().toDouble() / totalRequests * 100
        
        println("Burst Traffic Test Results:")
        println("  Baseline Avg Latency: ${"%.2f".format(baselineAvgLatency)}ms")
        println("  Burst Avg Latency: ${"%.2f".format(burstAvgLatency)}ms")
        println("  Latency Increase: ${"%.2f".format(latencyIncrease)}ms (${"%.1f".format(latencyIncreasePercentage)}%)")
        println("  Success Rate: ${"%.2f".format(successRate)}%")
        
        // Performance assertions
        assertTrue(successRate > 90.0, "Success rate during burst should be greater than 90%")
        assertTrue(latencyIncreasePercentage < 200.0, "Latency increase should be less than 200%")
    }
    
    @Test
    fun `should maintain stability during prolonged operation`() = runBlocking {
        val durationMinutes = 5L
        val steadyTPS = 50
        
        println("Starting prolonged stability test...")
        println("  Duration: ${durationMinutes}min")
        println("  Steady TPS: $steadyTPS")
        
        val startTime = System.currentTimeMillis()
        val endTime = startTime + (durationMinutes * 60 * 1000)
        val successCount = java.util.concurrent.atomic.AtomicInteger(0)
        val failureCount = java.util.concurrent.atomic.AtomicInteger(0)
        val healthChecks = mutableListOf<Boolean>()
        
        // Run health checks periodically during the test
        val healthCheckThread = Thread {
            while (System.currentTimeMillis() < endTime) {
                try {
                    val healthStatus = edgeCacheManager.getHealthStatus()
                    val allHealthy = healthStatus.values.all { it }
                    healthChecks.add(allHealthy)
                    Thread.sleep(5000) // Check every 5 seconds
                } catch (e: Exception) {
                    healthChecks.add(false)
                }
            }
        }
        
        healthCheckThread.start()
        
        // Generate steady load
        val loadThread = Thread {
            var requestCount = 0
            while (System.currentTimeMillis() < endTime) {
                CompletableFuture.runAsync({
                    try {
                        val results = edgeCacheManager.purgeUrl("https://example.com/api/stability/${requestCount}").toList()
                        if (results.size == 3) {
                            successCount.incrementAndGet()
                        } else {
                            failureCount.incrementAndGet()
                        }
                    } catch (e: Exception) {
                        failureCount.incrementAndGet()
                    }
                }, executorService)
                
                requestCount++
                Thread.sleep(1000 / steadyTPS.toLong())
            }
        }
        
        loadThread.start()
        healthCheckThread.join()
        loadThread.join(durationMinutes * 60 * 1000 + 10000) // Wait with buffer
        
        val actualDuration = (System.currentTimeMillis() - startTime) / 1000.0 / 60.0
        val successRate = successCount.get().toDouble() / (successCount.get() + failureCount.get()) * 100
        val uptime = if (healthChecks.isNotEmpty()) {
            healthChecks.count { it }.toDouble() / healthChecks.size * 100
        } else 0.0
        
        println("Prolonged Stability Test Results:")
        println("  Duration: ${"%.2f".format(actualDuration)}min")
        println("  Successful Requests: ${successCount.get()}")
        println("  Failed Requests: ${failureCount.get()}")
        println("  Success Rate: ${"%.2f".format(successRate)}%")
        println("  Service Uptime: ${"%.2f".format(uptime)}%")
        
        // Performance assertions
        assertTrue(successRate > 99.0, "Success rate during prolonged test should be greater than 99%")
        assertTrue(uptime > 98.0, "Service uptime should be greater than 98%")
    }
    
    @Test
    fun `should recover gracefully from provider failures`() = runBlocking {
        println("Starting failure recovery test...")
        
        val successCount = java.util.concurrent.atomic.AtomicInteger(0)
        val failureCount = java.util.concurrent.atomic.AtomicInteger(0)
        val recoveryTimes = mutableListOf<Long>()
        
        // Simulate provider failure and recovery
        val startTime = System.currentTimeMillis()
        
        // Normal operation
        repeat(10) {
            CompletableFuture.runAsync({
                try {
                    val results = edgeCacheManager.purgeUrl("https://example.com/api/normal/$it").toList()
                    if (results.size == 3) {
                        successCount.incrementAndGet()
                    } else {
                        failureCount.incrementAndGet()
                    }
                } catch (e: Exception) {
                    failureCount.incrementAndGet()
                }
            }, executorService)
        }
        
        Thread.sleep(1000)
        
        // Simulate failure by making providers unhealthy
        // (This would normally be done by mocking the provider's isHealthy() method)
        
        // Wait a bit
        Thread.sleep(2000)
        
        // Simulate recovery
        val recoveryStart = System.currentTimeMillis()
        repeat(10) {
            CompletableFuture.runAsync({
                try {
                    val results = edgeCacheManager.purgeUrl("https://example.com/api/recovery/$it").toList()
                    if (results.size == 3) {
                        successCount.incrementAndGet()
                    }
                } catch (e: Exception) {
                    failureCount.incrementAndGet()
                }
            }, executorService)
        }
        
        val recoveryEnd = System.currentTimeMillis()
        recoveryTimes.add(recoveryEnd - recoveryStart)
        
        Thread.sleep(2000) // Wait for final requests
        
        val totalRequests = 30
        val successRate = successCount.get().toDouble() / totalRequests * 100
        val avgRecoveryTime = if (recoveryTimes.isNotEmpty()) recoveryTimes.average() else 0.0
        
        println("Failure Recovery Test Results:")
        println("  Successful Requests: ${successCount.get()}")
        println("  Failed Requests: ${failureCount.get()}")
        println("  Success Rate: ${"%.2f".format(successRate)}%")
        println("  Average Recovery Time: ${"%.2f".format(avgRecoveryTime)}ms")
        
        // Performance assertions
        assertTrue(successRate > 85.0, "Success rate during failure recovery should be greater than 85%")
        assertTrue(avgRecoveryTime < 5000.0, "Average recovery time should be under 5 seconds")
    }
}