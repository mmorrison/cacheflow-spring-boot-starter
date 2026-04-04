package com.riftbound.webhook.model;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;
import java.util.Map;

public class DiscordEmbed {
    
    private String title;
    private String type;
    private String description;
    private String url;
    private String timestamp;
    private Integer color;
    private DiscordEmbedFooter footer;
    private DiscordEmbedImage image;
    private DiscordEmbedThumbnail thumbnail;
    private DiscordEmbedVideo video;
    private DiscordEmbedProvider provider;
    private DiscordEmbedAuthor author;
    private List<DiscordEmbedField> fields;
    
    // Getters and Setters
    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }
    
    public String getType() { return type; }
    public void setType(String type) { this.type = type; }
    
    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }
    
    public String getUrl() { return url; }
    public void setUrl(String url) { this.url = url; }
    
    public String getTimestamp() { return timestamp; }
    public void setTimestamp(String timestamp) { this.timestamp = timestamp; }
    
    public Integer getColor() { return color; }
    public void setColor(Integer color) { this.color = color; }
    
    public DiscordEmbedFooter getFooter() { return footer; }
    public void setFooter(DiscordEmbedFooter footer) { this.footer = footer; }
    
    public DiscordEmbedImage getImage() { return image; }
    public void setImage(DiscordEmbedImage image) { this.image = image; }
    
    public DiscordEmbedThumbnail getThumbnail() { return thumbnail; }
    public void setThumbnail(DiscordEmbedThumbnail thumbnail) { this.thumbnail = thumbnail; }
    
    public DiscordEmbedVideo getVideo() { return video; }
    public void setVideo(DiscordEmbedVideo video) { this.video = video; }
    
    public DiscordEmbedProvider getProvider() { return provider; }
    public void setProvider(DiscordEmbedProvider provider) { this.provider = provider; }
    
    public DiscordEmbedAuthor getAuthor() { return author; }
    public void setAuthor(DiscordEmbedAuthor author) { this.author = author; }
    
    public List<DiscordEmbedField> getFields() { return fields; }
    public void setFields(List<DiscordEmbedField> fields) { this.fields = fields; }
}