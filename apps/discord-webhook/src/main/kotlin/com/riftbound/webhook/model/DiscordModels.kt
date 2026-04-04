package com.riftbound.webhook.model

data class DiscordMember(
    var roles: List<String>? = null,
    var joinedAt: String? = null,
    var premiumSince: String? = null
)

data class DiscordEmbed(
    var title: String? = null,
    var type: String? = null,
    var description: String? = null,
    var url: String? = null,
    var timestamp: String? = null,
    var color: Int? = null,
    var footer: DiscordEmbedFooter? = null,
    var image: DiscordEmbedImage? = null,
    var thumbnail: DiscordEmbedThumbnail? = null,
    var video: DiscordEmbedVideo? = null,
    var provider: DiscordEmbedProvider? = null,
    var author: DiscordEmbedAuthor? = null,
    var fields: List<DiscordEmbedField>? = null
)

data class DiscordAttachment(
    var id: String? = null,
    var filename: String? = null,
    var size: Int? = null,
    var url: String? = null,
    var proxyUrl: String? = null,
    var width: Int? = null,
    var height: Int? = null,
    var contentType: String? = null
)

data class DiscordEmbedFooter(
    var text: String? = null,
    var iconUrl: String? = null,
    var proxyIconUrl: String? = null
)

data class DiscordEmbedImage(
    var url: String? = null,
    var proxyUrl: String? = null,
    var width: Int? = null,
    var height: Int? = null
)

data class DiscordEmbedThumbnail(
    var url: String? = null,
    var proxyUrl: String? = null,
    var width: Int? = null,
    var height: Int? = null
)

data class DiscordEmbedVideo(
    var url: String? = null,
    var proxyUrl: String? = null,
    var width: Int? = null,
    var height: Int? = null
)

data class DiscordEmbedProvider(
    var name: String? = null,
    var url: String? = null
)

data class DiscordEmbedAuthor(
    var name: String? = null,
    var url: String? = null,
    var iconUrl: String? = null,
    var proxyIconUrl: String? = null
)

data class DiscordEmbedField(
    var name: String? = null,
    var value: String? = null,
    var inline: Boolean? = null
)