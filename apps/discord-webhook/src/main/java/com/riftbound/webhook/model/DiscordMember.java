package com.riftbound.webhook.model;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

public class DiscordMember {
    
    private List<String> roles;
    private String premium_since;
    private String permissions;
    private boolean pending;
    @JsonProperty("communication_disabled_until")
    private String communicationDisabledUntil;
    private DiscordUser user;
    private String nick;
    private String joined_at;
    private boolean deaf;
    private boolean mute;
    
    // Getters and Setters
    public List<String> getRoles() { return roles; }
    public void setRoles(List<String> roles) { this.roles = roles; }
    
    public String getPremium_since() { return premium_since; }
    public void setPremium_since(String premium_since) { this.premium_since = premium_since; }
    
    public String getPermissions() { return permissions; }
    public void setPermissions(String permissions) { this.permissions = permissions; }
    
    public boolean isPending() { return pending; }
    public void setPending(boolean pending) { this.pending = pending; }
    
    public String getCommunicationDisabledUntil() { return communicationDisabledUntil; }
    public void setCommunicationDisabledUntil(String communicationDisabledUntil) { this.communicationDisabledUntil = communicationDisabledUntil; }
    
    public DiscordUser getUser() { return user; }
    public void setUser(DiscordUser user) { this.user = user; }
    
    public String getNick() { return nick; }
    public void setNick(String nick) { this.nick = nick; }
    
    public String getJoined_at() { return joined_at; }
    public void setJoined_at(String joined_at) { this.joined_at = joined_at; }
    
    public boolean isDeaf() { return deaf; }
    public void setDeaf(boolean deaf) { this.deaf = deaf; }
    
    public boolean isMute() { return mute; }
    public void setMute(boolean mute) { this.mute = mute; }
}