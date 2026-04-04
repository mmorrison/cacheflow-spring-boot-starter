package com.riftbound.webhook.model;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

public class DiscordWebhookEvent {
    
    private Long id;
    private String type;
    
    @JsonProperty("guild_id")
    private String guildId;
    
    @JsonProperty("channel_id")
    private String channelId;
    
    private DiscordMessage message;
    private DiscordUser author;
    private DiscordMember member;
    
    // Content submission related fields
    @JsonProperty("content")
    private String content;
    
    @JsonProperty("embeds")
    private List<DiscordEmbed> embeds;
    
    @JsonProperty("attachments")
    private List<DiscordAttachment> attachments;
    
    @JsonProperty("timestamp")
    private String timestamp;
    
    // Getters and Setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    
    public String getType() { return type; }
    public void setType(String type) { this.type = type; }
    
    public String getGuildId() { return guildId; }
    public void setGuildId(String guildId) { this.guildId = guildId; }
    
    public String getChannelId() { return channelId; }
    public void setChannelId(String channelId) { this.channelId = channelId; }
    
    public DiscordMessage getMessage() { return message; }
    public void setMessage(DiscordMessage message) { this.message = message; }
    
    public DiscordUser getAuthor() { return author; }
    public void setAuthor(DiscordUser author) { this.author = author; }
    
    public DiscordMember getMember() { return member; }
    public void setMember(DiscordMember member) { this.member = member; }
    
    public String getContent() { return content; }
    public void setContent(String content) { this.content = content; }
    
    public List<DiscordEmbed> getEmbeds() { return embeds; }
    public void setEmbeds(List<DiscordEmbed> embeds) { this.embeds = embeds; }
    
    public List<DiscordAttachment> getAttachments() { return attachments; }
    public void setAttachments(List<DiscordAttachment> attachments) { this.attachments = attachments; }
    
    public String getTimestamp() { return timestamp; }
    public void setTimestamp(String timestamp) { this.timestamp = timestamp; }
}