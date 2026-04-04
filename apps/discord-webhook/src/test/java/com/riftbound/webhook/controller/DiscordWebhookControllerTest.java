package com.riftbound.webhook.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.riftbound.webhook.model.DiscordWebhookEvent;
import com.riftbound.webhook.model.DiscordUser;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureWebMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureWebMvc
class DiscordWebhookControllerTest {
    
    @Autowired
    private WebApplicationContext webApplicationContext;
    
    @Autowired
    private ObjectMapper objectMapper;
    
    private MockMvc mockMvc;
    
    @Test
    void testWebhookEndpointReceivesEvent() throws Exception {
        mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext).build();
        
        // Create a sample Discord webhook event
        DiscordWebhookEvent event = createSampleWebhookEvent();
        
        mockMvc.perform(post("/api/webhooks/discord")
                .contentType(MediaType.APPLICATION_JSON)
                .header("X-Signature-Ed25519", "discord_test_signature_123456789")
                .header("X-Signature-Timestamp", String.valueOf(System.currentTimeMillis()))
                .content(objectMapper.writeValueAsString(event)))
                .andExpect(status().isOk());
    }
    
    private DiscordWebhookEvent createSampleWebhookEvent() {
        DiscordWebhookEvent event = new DiscordWebhookEvent();
        event.setId(12345L);
        event.setType("MESSAGE_CREATE");
        event.setChannelId("123456789");
        event.setGuildId("987654321");
        event.setContent("Check out this amazing RiftBound strategy guide: https://example.com/guide");
        event.setTimestamp("2026-04-04T18:00:00.000Z");
        
        // Create sample user
        DiscordUser user = new DiscordUser();
        user.setId("user123");
        user.setUsername("StrategyPlayer");
        user.setDiscriminator("1337");
        event.setAuthor(user);
        
        return event;
    }
}