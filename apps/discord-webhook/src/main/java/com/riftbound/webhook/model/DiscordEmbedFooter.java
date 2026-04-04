package com.riftbound.webhook.model;

import com.fasterxml.jackson.annotation.JsonProperty;

public class DiscordEmbedFooter {
    private String text;
    @JsonProperty("icon_url")
    private String iconUrl;
    @JsonProperty("proxy_icon_url")
    private String proxyIconUrl;
    
    public String getText() { return text; }
    public void setText(String text) { this.text = text; }
    
    public String getIconUrl() { return iconUrl; }
    public void setIconUrl(String iconUrl) { this.iconUrl = iconUrl; }
    
    public String getProxyIconUrl() { return proxyIconUrl; }
    public void setProxyIconUrl(String proxyIconUrl) { this.proxyIconUrl = proxyIconUrl; }
}