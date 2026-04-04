package com.riftbound.webhook.model;

public class DiscordEmbedAuthor {
    private String name;
    private String url;
    @JsonProperty("icon_url")
    private String iconUrl;
    @JsonProperty("proxy_icon_url")
    private String proxyIconUrl;
    
    public String getName() { return name; }
    public void setName(String name) { this.name = name; }
    
    public String getUrl() { return url; }
    public void setUrl(String url) { this.url = url; }
    
    public String getIconUrl() { return iconUrl; }
    public void setIconUrl(String iconUrl) { this.iconUrl = iconUrl; }
    
    public String getProxyIconUrl() { return proxyIconUrl; }
    public void setProxyIconUrl(String proxyIconUrl) { this.proxyIconUrl = proxyIconUrl; }
}