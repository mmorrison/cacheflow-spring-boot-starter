package com.riftbound.webhook.model

data class DiscordMessage(
    var id: String? = null,
    var content: String? = null,
    var channelId: String? = null,
    var author: DiscordUser? = null,
    var timestamp: String? = null
)