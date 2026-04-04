package com.riftbound.webhook.model

import com.fasterxml.jackson.annotation.JsonProperty

data class DiscordWebhookEvent(
    var id: Long? = null,
    var type: String? = null,
    
    @JsonProperty("guild_id")
    var guildId: String? = null,
    
    @JsonProperty("channel_id")
    var channelId: String? = null,
    
    var message: DiscordMessage? = null,
    var author: DiscordUser? = null,
    var member: DiscordMember? = null,
    
    @JsonProperty("content")
    var content: String? = null,
    
    @JsonProperty("embeds")
    var embeds: List<DiscordEmbed>? = null,
    
    @JsonProperty("attachments")
    var attachments: List<DiscordAttachment>? = null,
    
    @JsonProperty("timestamp")
    var timestamp: String? = null
)