package com.riftbound.webhook.model;

public class DiscordEmbedThumbnail {
    private String url;
    @JsonProperty("proxy_url")
    private String proxyUrl;
    private Integer width;
    private Integer height;
    
    public String getUrl() { return url; }
    public void setUrl(String url) { this.url = url; }
    
    public String getProxyUrl() { return proxyUrl; }
    public void setProxyUrl(String proxyUrl) { this.proxyUrl = proxyUrl; }
    
    public Integer getWidth() { return width; }
    public void setWidth(Integer width) { this.width = width; }
    
    public Integer getHeight() { return height; }
    public void setHeight(Integer height) { this.height = height; }
}