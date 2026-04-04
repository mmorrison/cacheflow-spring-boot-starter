package com.riftbound.webhook.model;

import com.fasterxml.jackson.annotation.JsonProperty;

public class DiscordMessageReference {
    
    @JsonProperty("message_id")
    private String messageId;
    
    @JsonProperty("channel_id")
    private String channelId;
    
    @JsonProperty("guild_id")
    private String guildId;
    
    private Boolean fail_if_not_exists;
    
    // Getters and Setters
    public String getMessageId() { return messageId; }
    public void setMessageId(String messageId) { this.messageId = messageId; }
    
    public String getChannelId() { return channelId; }
    public void setChannelId(String channelId) { this.channelId = channelId; }
    
    public String getGuildId() { return guildId; }
    public void setGuildId(String guildId) { this.guildId = guildId; }
    
    public Boolean getFail_if_not_exists() { return fail_if_not_exists; }
    public void setFail_if_not_exists(Boolean fail_if_not_exists) { this.fail_if_not_exists = fail_if_not_exists; }
}