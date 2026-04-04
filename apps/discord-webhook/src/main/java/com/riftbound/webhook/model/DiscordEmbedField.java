package com.riftbound.webhook.model;

public class DiscordEmbedField {
    private String name;
    private String value;
    private Boolean inline;
    
    public String getName() { return name; }
    public void setName(String name) { this.name = name; }
    
    public String getValue() { return value; }
    public void setValue(String value) { this.value = value; }
    
    public Boolean getInline() { return inline; }
    public void setInline(Boolean inline) { this.inline = inline; }
}