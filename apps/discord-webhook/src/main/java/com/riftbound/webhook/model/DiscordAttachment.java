package com.riftbound.webhook.model;

import com.fasterxml.jackson.annotation.JsonProperty;

public class DiscordAttachment {
    
    private String id;
    private String filename;
    private String description;
    private String content_type;
    private Integer size;
    private String url;
    private String proxy_url;
    private Integer width;
    private Integer height;
    private Boolean ephemeral;
    private Double duration_secs;
    private String waveform;
    private Integer flags;
    
    // Getters and Setters
    public String getId() { return id; }
    public void setId(String id) { this.id = id; }
    
    public String getFilename() { return filename; }
    public void setFilename(String filename) { this.filename = filename; }
    
    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }
    
    public String getContent_type() { return content_type; }
    public void setContent_type(String content_type) { this.content_type = content_type; }
    
    public Integer getSize() { return size; }
    public void setSize(Integer size) { this.size = size; }
    
    public String getUrl() { return url; }
    public void setUrl(String url) { this.url = url; }
    
    public String getProxy_url() { return proxy_url; }
    public void setProxy_url(String proxy_url) { this.proxy_url = proxy_url; }
    
    public Integer getWidth() { return width; }
    public void setWidth(Integer width) { this.width = width; }
    
    public Integer getHeight() { return height; }
    public void setHeight(Integer height) { this.height = height; }
    
    public Boolean getEphemeral() { return ephemeral; }
    public void setEphemeral(Boolean ephemeral) { this.ephemeral = ephemeral; }
    
    public Double getDuration_secs() { return duration_secs; }
    public void setDuration_secs(Double duration_secs) { this.duration_secs = duration_secs; }
    
    public String getWaveform() { return waveform; }
    public void setWaveform(String waveform) { this.waveform = waveform; }
    
    public Integer getFlags() { return flags; }
    public void setFlags(Integer flags) { this.flags = flags; }
}