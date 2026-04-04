package com.riftbound.webhook.integration;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.riftbound.webhook.controller.DiscordWebhookController;
import com.riftbound.webhook.model.DiscordUser;
import com.riftbound.webhook.model.DiscordWebhookEvent;
import com.riftbound.webhook.service.CacheService;
import com.riftbound.webhook.service.ContentSubmissionService;
import com.riftbound.webhook.service.DiscordWebhookService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureWebMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureWebMvc
class WebhookIntegrationTest {
    
    @Autowired
    private DiscordWebhookController webhookController;
    
    @Autowired
    private DiscordWebhookService webhookService;
    
    @Autowired
    private ContentSubmissionService contentSubmissionService;
    
    @Autowired
    private CacheService cacheService;
    
    @Autowired
    private ObjectMapper objectMapper;
    
    private MockMvc mockMvc;
    
    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.standaloneSetup(webhookController).build();
    }
    
    @Test
    void testCompleteWebhookFlow_WithContentSubmission() throws Exception {
        // Create a sample Discord webhook event with content submission
        DiscordWebhookEvent event = createContentSubmissionEvent();
        
        // Verify it's detected as content submission
        assertTrue(contentSubmissionService.isContentSubmission(event), 
                  "Event should be detected as content submission");
        
        // Process the event through the service
        webhookService.processWebhookEvent(event);
        
        // Verify event was marked as processed in cache
        String eventId = String.valueOf(event.getId());
        assertFalse(cacheService.isEventProcessed(eventId), 
                   "Event should be marked as processed");
        
        // Test through controller endpoint
        mockMvc.perform(post("/api/webhooks/discord")
                .contentType(MediaType.APPLICATION_JSON)
                .header("X-Signature-Ed25519", "discord_test_signature_" + System.currentTimeMillis())
                .header("X-Signature-Timestamp", String.valueOf(System.currentTimeMillis()))
                .content(objectMapper.writeValueAsString(event)))
                .andExpect(status().isOk());
        
        // Verify cache statistics updated
        assertNotNull(cacheService.getLastProcessedTime(event.getChannelId()));
        assertTrue(cacheService.getEventCount(event.getChannelId()) > 0, 
                  "Event count should be incremented");
    }
    
    @Test
    void testDuplicateEventHandling() throws Exception {
        // Create event
        DiscordWebhookEvent event = createContentSubmissionEvent();
        String eventId = String.valueOf(event.getId());
        
        // Process event first time
        webhookService.processWebhookEvent(event);
        
        // Try to process same event again
        webhookService.processWebhookEvent(event);
        
        // Verify it was only processed once
        assertTrue(cacheService.isEventProcessed(eventId), 
                  "Event should be marked as processed");
        
        // Event count should only be incremented once
        int eventCount = cacheService.getEventCount(event.getChannelId());
        assertEquals(1, eventCount, "Event count should be 1 after duplicate prevention");
    }
    
    @Test
    void testContentSubmissionProcessing() throws Exception {
        // Create different types of content submissions
        DiscordWebhookEvent youtubeEvent = createYouTubeSubmissionEvent();
        DiscordWebhookEvent guideEvent = createGuideSubmissionEvent();
        DiscordWebhookEvent deckEvent = createDeckSubmissionEvent();
        
        // Process YouTube content
        var youtubeResult = contentSubmissionService.processContentSubmission(youtubeEvent);
        assertTrue(youtubeResult.isContent(), "YouTube event should be content");
        assertEquals(ContentSubmissionService.ContentType.VIDEO, youtubeResult.getSubmission().getType());
        assertEquals("YouTube", youtubeResult.getSubmission().getPlatform());
        
        // Process guide content
        var guideResult = contentSubmissionService.processContentSubmission(guideEvent);
        assertTrue(guideResult.isContent(), "Guide event should be content");
        assertEquals(ContentSubmissionService.ContentType.GUIDE, guideResult.getSubmission().getType());
        
        // Process deck content
        var deckResult = contentSubmissionService.processContentSubmission(deckEvent);
        assertTrue(deckResult.isContent(), "Deck event should be content");
        assertEquals(ContentSubmissionService.ContentType.DECK_TECH, deckResult.getSubmission().getType());
        
        // Verify all submissions are cached
        assertNotNull(cacheService.getContentSubmission(youtubeResult.getSubmission().getId()));
        assertNotNull(cacheService.getContentSubmission(guideResult.getSubmission().getId()));
        assertNotNull(cacheService.getContentSubmission(deckResult.getSubmission().getId()));
    }
    
    @Test
    void testNonContentEventHandling() throws Exception {
        // Create a regular message that's not a content submission
        DiscordWebhookEvent regularEvent = createRegularMessageEvent();
        
        // Verify it's not detected as content submission
        assertFalse(contentSubmissionService.isContentSubmission(regularEvent), 
                   "Regular message should not be detected as content submission");
        
        // Process through service
        webhookService.processWebhookEvent(regularEvent);
        
        // Should still update cache statistics
        assertTrue(cacheService.getEventCount(regularEvent.getChannelId()) > 0, 
                  "Event count should be incremented for regular messages");
    }
    
    @Test
    void testCacheBypassForHighFrequency() throws Exception {
        DiscordWebhookEvent event = createContentSubmissionEvent();
        
        // Simulate many events from the same channel
        for (int i = 0; i < 1005; i++) {
            event.setId(1000L + i); // Change event ID to avoid duplicate detection
            webhookService.processWebhookEvent(event);
        }
        
        // Verify cache bypass is triggered
        assertTrue(cacheService.shouldBypassCache(event.getChannelId()), 
                  "Cache should be bypassed for high-frequency channels");
    }
    
    private DiscordWebhookEvent createContentSubmissionEvent() {
        DiscordWebhookEvent event = new DiscordWebhookEvent();
        event.setId(12345L);
        event.setType("MESSAGE_CREATE");
        event.setChannelId("content-channel");
        event.setGuildId("guild123");
        event.setContent("Submit this amazing RiftBound strategy guide: https://example.com/guide");
        event.setTimestamp("2026-04-04T18:00:00.000Z");
        
        DiscordUser user = new DiscordUser();
        user.setId("user123");
        user.setUsername("StrategyPlayer");
        user.setDiscriminator("1337");
        event.setAuthor(user);
        
        return event;
    }
    
    private DiscordWebhookEvent createYouTubeSubmissionEvent() {
        DiscordWebhookEvent event = new DiscordWebhookEvent();
        event.setId(12346L);
        event.setType("MESSAGE_CREATE");
        event.setChannelId("video-channel");
        event.setGuildId("guild123");
        event.setContent("Check out this new RiftBound video: https://www.youtube.com/watch?v=dQw4w9WgXcQ");
        event.setTimestamp("2026-04-04T18:00:00.000Z");
        
        DiscordUser user = new DiscordUser();
        user.setId("user124");
        user.setUsername("VideoCreator");
        user.setDiscriminator("1338");
        event.setAuthor(user);
        
        return event;
    }
    
    private DiscordWebhookEvent createGuideSubmissionEvent() {
        DiscordWebhookEvent event = new DiscordWebhookEvent();
        event.setId(12347L);
        event.setType("MESSAGE_CREATE");
        event.setChannelId("guide-channel");
        event.setGuildId("guild123");
        event.setContent("Here's a comprehensive guide for beginners: https://riftbound.com/guides/beginners");
        event.setTimestamp("2026-04-04T18:00:00.000Z");
        
        DiscordUser user = new DiscordUser();
        user.setId("user125");
        user.setUsername("GuideWriter");
        user.setDiscriminator("1339");
        event.setAuthor(user);
        
        return event;
    }
    
    private DiscordWebhookEvent createDeckSubmissionEvent() {
        DiscordWebhookEvent event = new DiscordWebhookEvent();
        event.setId(12348L);
        event.setType("MESSAGE_CREATE");
        event.setChannelId("deck-channel");
        event.setGuildId("guild123");
        event.setContent("My top meta deck build for this season: https://deckbuilder.io/deck/abc123");
        event.setTimestamp("2026-04-04T18:00:00.000Z");
        
        DiscordUser user = new DiscordUser();
        user.setId("user126");
        user.setUsername("DeckBuilder");
        user.setDiscriminator("1340");
        event.setAuthor(user);
        
        return event;
    }
    
    private DiscordWebhookEvent createRegularMessageEvent() {
        DiscordWebhookEvent event = new DiscordWebhookEvent();
        event.setId(12349L);
        event.setType("MESSAGE_CREATE");
        event.setChannelId("general-channel");
        event.setGuildId("guild123");
        event.setContent("Hey everyone, how's it going?");
        event.setTimestamp("2026-04-04T18:00:00.000Z");
        
        DiscordUser user = new DiscordUser();
        user.setId("user127");
        user.setUsername("RegularUser");
        user.setDiscriminator("1341");
        event.setAuthor(user);
        
        return event;
    }
}