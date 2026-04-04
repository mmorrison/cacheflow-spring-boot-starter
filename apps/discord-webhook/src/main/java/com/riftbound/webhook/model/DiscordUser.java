package com.riftbound.webhook.model;

import com.fasterxml.jackson.annotation.JsonProperty;

public class DiscordUser {
    
    private String id;
    private String username;
    private String avatar;
    private String discriminator;
    @JsonProperty("global_name")
    private String globalName;
    
    // Getters and Setters
    public String getId() { return id; }
    public void setId(String id) { this.id = id; }
    
    public String getUsername() { return username; }
    public void setUsername(String username) { this.username = username; }
    
    public String getAvatar() { return avatar; }
    public void setAvatar(String avatar) { this.avatar = avatar; }
    
    public String getDiscriminator() { return discriminator; }
    public void setDiscriminator(String discriminator) { this.discriminator = discriminator; }
    
    public String getGlobalName() { return globalName; }
    public void setGlobalName(String globalName) { this.globalName = globalName; }
}