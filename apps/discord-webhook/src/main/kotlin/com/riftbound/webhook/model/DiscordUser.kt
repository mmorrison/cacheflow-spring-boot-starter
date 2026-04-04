package com.riftbound.webhook.model

data class DiscordUser(
    var id: String? = null,
    var username: String? = null,
    var globalName: String? = null,
    var discriminator: String? = null,
    var avatar: String? = null
)