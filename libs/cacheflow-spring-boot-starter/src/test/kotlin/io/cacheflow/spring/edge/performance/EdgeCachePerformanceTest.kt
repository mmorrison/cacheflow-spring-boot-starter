package io.cacheflow.spring.edge.performance

import io.cacheflow.spring.edge.EdgeCacheManager
import io.cacheflow.spring.edge.impl.AbstractEdgeCacheProvider
import io.cacheflow.spring.edge.impl.CloudflareEdgeCacheProvider
import io.cacheflow.spring.edge.impl.AwsCloudFrontEdgeCacheProvider
import io.cacheflow.spring.edge.impl.FastlyEdgeCacheProvider
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.Assertions.*
import org.mockito.Mockito.mock
import org.mockito.kotlin.whenever
import java.time.Duration
import java.util.concurrent.CompletableFuture
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import kotlin.math.roundToInt
import kotlin.math.sqrt

/**
 * Performance tests for Edge Cache integration.
 * Tests latency, throughput, and concurrent performance across multiple providers.
 */
class EdgeCachePerformanceTest {
    
    private lateinit var edgeCacheManager: EdgeCacheManager
    private lateinit var executorService: ExecutorService
    
    @BeforeEach
    fun setUp() {
        // Mock providers with realistic latency simulation
        val cloudflareProvider = createMockProvider("cloudflare", Duration.ofMillis(50))
        val awsProvider = createMockProvider("aws-cloudfront", Duration.ofMillis(80))
        val fastlyProvider = createMockProvider("fastly", Duration.ofMillis(60))
        
        val allProviders = listOf(cloudflareProvider, awsProvider, fastlyProvider)
        
        edgeCacheManager = EdgeCacheManager(
            providers = allProviders,
            configuration = EdgeCacheConfiguration(
                provider = "test",
                enabled = true,
                rateLimit = RateLimit(1000, 100), // High limit for performance testing
                circuitBreaker = CircuitBreakerConfig(),
                batching = BatchingConfig(batchSize = 10, batchTimeout = Duration.ofMillis(100)),
                monitoring = MonitoringConfig()
            )
        )
        
        executorService = Executors.newFixedThreadPool(20)
    }
    
    private fun createMockProvider(name: String, baseLatency: Duration): AbstractEdgeCacheProvider {
        val provider = mock(CloudflareEdgeCacheProvider::class.java)
        
        runBlocking {
            whenever(provider.providerName).thenReturn(name)
            whenever(provider.isHealthy()).thenReturn(true)
            
            // Simulate realistic API calls with latency
            whenever(provider.purgeUrl(anyString())).thenAnswer { invocation ->
                val url = invocation.getArgument<String>(0)
                simulateNetworkCall(baseLatency, name, "PURGE_URL", url = url)
            }
            
            whenever(provider.purgeByTag(anyString())).thenAnswer { invocation ->
                val tag = invocation.getArgument<String>(0)
                simulateNetworkCall(baseLatency, name, "PURGE_TAG", tag = tag)
            }
            
            whenever(provider.purgeAll()).thenAnswer {
                simulateNetworkCall(baseLatency, name, "PURGE_ALL")
            }
        }
        
        return provider as AbstractEdgeCacheProvider
    }
    
    private fun simulateNetworkCall(
        latency: Duration,
        provider: String,
        operation: String,
        url: String? = null,
        tag: String? = null
    ): CompletableFuture<io.cacheflow.spring.edge.EdgeCacheResult> {
        return CompletableFuture.supplyAsync({
            // Add some randomness to simulate real network conditions (±20%)
            val actualLatency = (latency.toMillis() * (0.8 + Math.random() * 0.4)).toLong()
            Thread.sleep(actualLatency)
            
            io.cacheflow.spring.edge.EdgeCacheResult.success(
                provider = provider,
                operation = io.cacheflow.spring.edge.EdgeCacheOperation.valueOf(operation),
                url = url,
                tag = tag
            )
        }, executorService)
    }
    
    @Test
    fun `should measure single URL purge latency`() = runBlocking {
        val iterations = 50
        val url = "https://example.com/api/users/123"
        
        val latencies = mutableListOf<Long>()
        
        repeat(iterations) {
            val startTime = System.nanoTime()
            val results = edgeCacheManager.purgeUrl(url).toList()
            val endTime = System.nanoTime()
            
            assertEquals(3, results.size) // Should purge from all 3 providers
            latencies.add((endTime - startTime) / 1_000_000) // Convert to milliseconds
        }
        
        val avgLatency = latencies.average()
        val minLatency = latencies.minOrNull() ?: 0
        val maxLatency = latencies.maxOrNull() ?: 0
        val stdDev = calculateStandardDeviation(latencies)
        
        println("Single URL Purge Performance ($iterations iterations):")
        println("  Average Latency: ${"%.2f".format(avgLatency)}ms")
        println("  Min Latency: ${minLatency}ms")
        println("  Max Latency: ${maxLatency}ms")
        println("  Standard Deviation: ${"%.2f".format(stdDev)}ms")
        println("  P95: ${calculatePercentile(latencies, 95)}ms")
        println("  P99: ${calculatePercentile(latencies, 99)}ms")
        
        // Performance assertions
        assertTrue(avgLatency < 150.0, "Average latency should be under 150ms")
        assertTrue(stdDev < 30.0, "Latency standard deviation should be under 30ms")
    }
    
    @Test
    fun `should measure batch purge throughput`() = runBlocking {
        val urls = (1..100).map { "https://example.com/api/users/$it" }
        val batchSize = 10
        
        val startTime = System.nanoTime()
        val results = edgeCacheManager.purgeUrls(urls.asFlow()).toList()
        val endTime = System.nanoTime()
        
        val totalTime = (endTime - startTime) / 1_000_000 // Convert to milliseconds
        
        assertEquals(urls.size * 3, results.size) // Should hit all 3 providers for each URL
        
        val throughput = urls.size / (totalTime / 1000.0) // URLs per second
        val avgLatencyPerUrl = totalTime.toDouble() / urls.size
        
        println("Batch Purge Performance:")
        println("  Total URLs: ${urls.size}")
        println("  Batch Size: $batchSize")
        println("  Total Time: ${"%.2f".format(totalTime)}ms")
        println("  Throughput: ${"%.2f".format(throughput)} URLs/sec")
        println("  Average Latency per URL: ${"%.2f".format(avgLatencyPerUrl)}ms")
        
        // Performance assertions
        assertTrue(throughput > 50.0, "Throughput should be greater than 50 URLs/sec")
        assertTrue(avgLatencyPerUrl < 20.0, "Average latency per URL should be under 20ms")
    }
    
    @Test
    fun `should measure concurrent purge performance`() = runBlocking {
        val concurrentUsers = 20
        val requestsPerUser = 10
        val url = "https://example.com/api/users/123"
        
        val startLatch = java.util.concurrent.CountDownLatch(1)
        val finishLatch = java.util.concurrent.CountDownLatch(concurrentUsers)
        val latencies = mutableListOf<Long>()
        
        repeat(concurrentUsers) {
            CompletableFuture.runAsync({
                startLatch.await()
                val userLatencies = mutableListOf<Long>()
                
                repeat(requestsPerUser) {
                    val startTime = System.nanoTime()
                    val results = edgeCacheManager.purgeUrl(url).toList()
                    val endTime = System.nanoTime()
                    
                    userLatencies.add((endTime - startTime) / 1_000_000)
                }
                
                synchronized(latencies) {
                    latencies.addAll(userLatencies)
                }
                finishLatch.countDown()
            }, executorService)
        }
        
        // Start all threads at once
        startLatch.countDown()
        finishLatch.await(30, TimeUnit.SECONDS)
        
        val totalRequests = concurrentUsers * requestsPerUser
        val avgLatency = latencies.average()
        val throughput = totalRequests / (latencies.maxOrNull()!! / 1000.0)
        
        println("Concurrent Purge Performance:")
        println("  Concurrent Users: $concurrentUsers")
        println("  Requests per User: $requestsPerUser")
        println("  Total Requests: $totalRequests")
        println("  Average Latency: ${"%.2f".format(avgLatency)}ms")
        println("  Throughput: ${"%.2f".format(throughput)} requests/sec")
        
        // Performance assertions
        assertTrue(avgLatency < 300.0, "Average concurrent latency should be under 300ms")
        assertTrue(throughput > 100.0, "Concurrent throughput should be greater than 100 requests/sec")
    }
    
    @Test
    fun `should measure tag purge performance`() = runBlocking {
        val tags = listOf("users", "products", "categories", "articles", "comments")
        val iterations = 30
        
        val latencies = mutableListOf<Long>()
        
        repeat(iterations) {
            tags.forEach { tag ->
                val startTime = System.nanoTime()
                val results = edgeCacheManager.purgeByTag(tag).toList()
                val endTime = System.nanoTime()
                
                assertEquals(3, results.size)
                latencies.add((endTime - startTime) / 1_000_000)
            }
        }
        
        val avgLatency = latencies.average()
        val throughput = (tags.size * iterations) / (latencies.sum() / 1000.0)
        
        println("Tag Purge Performance:")
        println("  Total Operations: ${tags.size * iterations}")
        println("  Average Latency: ${"%.2f".format(avgLatency)}ms")
        println("  Throughput: ${"%.2f".format(throughput)} operations/sec")
        
        // Performance assertions
        assertTrue(avgLatency < 120.0, "Average tag purge latency should be under 120ms")
        assertTrue(throughput > 25.0, "Tag purge throughput should be greater than 25 operations/sec")
    }
    
    @Test
    fun `should measure memory usage during high load`() = runBlocking {
        val runtime = Runtime.getRuntime()
        val initialMemory = runtime.totalMemory() - runtime.freeMemory()
        
        val urls = (1..1000).map { "https://example.com/api/users/$it" }
        
        // Run high load test
        edgeCacheManager.purgeUrls(urls.asFlow()).toList()
        
        // Force garbage collection
        System.gc()
        Thread.sleep(100)
        
        val finalMemory = runtime.totalMemory() - runtime.freeMemory()
        val memoryIncrease = finalMemory - initialMemory
        val memoryIncreaseMB = memoryIncrease / (1024.0 * 1024.0)
        
        println("Memory Usage Analysis:")
        println("  Initial Memory: ${initialMemory / (1024 * 1024)}MB")
        println("  Final Memory: ${finalMemory / (1024 * 1024)}MB")
        println("  Memory Increase: ${"%.2f".format(memoryIncreaseMB)}MB")
        
        // Performance assertions
        assertTrue(memoryIncreaseMB < 50.0, "Memory increase should be under 50MB for 1000 operations")
    }
    
    @Test
    fun `should validate service availability under load`() = runBlocking {
        val iterations = 100
        
        val unavailableCount = mutableListOf<Int>()
        
        repeat(iterations) {
            val healthStatus = edgeCacheManager.getHealthStatus()
            val unavailableProviders = healthStatus.values.count { !it }
            unavailableCount.add(unavailableProviders)
        }
        
        val availabilityRate = 1.0 - (unavailableCount.average() / 3.0) // 3 providers total
        
        println("Service Availability:")
        println("  Average Availability Rate: ${"%.2f".format(availabilityRate * 100)}%")
        
        // Performance assertions
        assertTrue(availabilityRate > 0.99, "Service availability should be greater than 99%")
    }
    
    private fun calculateStandardDeviation(values: List<Long>): Double {
        if (values.isEmpty()) return 0.0
        
        val mean = values.average()
        val variance = values.map { (it - mean) * (it - mean) }.average()
        return sqrt(variance)
    }
    
    private fun calculatePercentile(values: List<Long>, percentile: Int): Long {
        if (values.isEmpty()) return 0L
        
        val sorted = values.sorted()
        val index = (values.size * percentile / 100.0).toInt().coerceAtMost(values.size - 1)
        return sorted[index]
    }
}