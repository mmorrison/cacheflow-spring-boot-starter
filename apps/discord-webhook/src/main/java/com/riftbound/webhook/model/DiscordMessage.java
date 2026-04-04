package com.riftbound.webhook.model;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

public class DiscordMessage {
    
    private String id;
    @JsonProperty("channel_id")
    private String channelId;
    private DiscordUser author;
    private String content;
    private String timestamp;
    @JsonProperty("edited_timestamp")
    private String editedTimestamp;
    private boolean tts;
    private boolean mention_everyone;
    private List<DiscordUser> mentions;
    private List<String> mention_roles;
    private List<DiscordAttachment> attachments;
    private List<DiscordEmbed> embeds;
    private Integer flags;
    private DiscordMessageReference message_reference;
    private DiscordMessage referenced_message;
    
    // Getters and Setters
    public String getId() { return id; }
    public void setId(String id) { this.id = id; }
    
    public String getChannelId() { return channelId; }
    public void setChannelId(String channelId) { this.channelId = channelId; }
    
    public DiscordUser getAuthor() { return author; }
    public void setAuthor(DiscordUser author) { this.author = author; }
    
    public String getContent() { return content; }
    public void setContent(String content) { this.content = content; }
    
    public String getTimestamp() { return timestamp; }
    public void setTimestamp(String timestamp) { this.timestamp = timestamp; }
    
    public String getEditedTimestamp() { return editedTimestamp; }
    public void setEditedTimestamp(String editedTimestamp) { this.editedTimestamp = editedTimestamp; }
    
    public boolean isTts() { return tts; }
    public void setTts(boolean tts) { this.tts = tts; }
    
    public boolean isMention_everyone() { return mention_everyone; }
    public void setMention_everyone(boolean mention_everyone) { this.mention_everyone = mention_everyone; }
    
    public List<DiscordUser> getMentions() { return mentions; }
    public void setMentions(List<DiscordUser> mentions) { this.mentions = mentions; }
    
    public List<String> getMention_roles() { return mention_roles; }
    public void setMention_roles(List<String> mention_roles) { this.mention_roles = mention_roles; }
    
    public List<DiscordAttachment> getAttachments() { return attachments; }
    public void setAttachments(List<DiscordAttachment> attachments) { this.attachments = attachments; }
    
    public List<DiscordEmbed> getEmbeds() { return embeds; }
    public void setEmbeds(List<DiscordEmbed> embeds) { this.embeds = embeds; }
    
    public Integer getFlags() { return flags; }
    public void setFlags(Integer flags) { this.flags = flags; }
    
    public DiscordMessageReference getMessage_reference() { return message_reference; }
    public void setMessage_reference(DiscordMessageReference message_reference) { this.message_reference = message_reference; }
    
    public DiscordMessage getReferenced_message() { return referenced_message; }
    public void setReferenced_message(DiscordMessage referenced_message) { this.referenced_message = referenced_message; }
}