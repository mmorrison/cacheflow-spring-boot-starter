ABOUTME: Discord webhook event models and validation
ABOUTME: Pydantic models for Discord webhook events and data structures

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Any, Dict
from datetime import datetime
import re

class DiscordUser(BaseModel):
    """Discord user model"""
    id: str
    username: str
    discriminator: Optional[str] = None
    avatar: Optional[str] = None
    bot: bool = False
    system: bool = False
    mfa_enabled: bool = False
    locale: Optional[str] = None
    verified: bool = False
    email: Optional[str] = None
    flags: Optional[int] = None
    premium_type: Optional[int] = None
    public_flags: Optional[int] = None

class DiscordMember(BaseModel):
    """Discord guild member model"""
    user: Optional[DiscordUser] = None
    nick: Optional[str] = None
    roles: List[str] = []
    joined_at: Optional[datetime] = None
    premium_since: Optional[datetime] = None
    deaf: bool = False
    mute: bool = False
    pending: bool = False
    permissions: Optional[str] = None
    communication_disabled_until: Optional[datetime] = None

class DiscordAttachment(BaseModel):
    """Discord message attachment model"""
    id: str
    filename: str
    size: int
    url: str
    proxy_url: str
    width: Optional[int] = None
    height: Optional[int] = None
    content_type: Optional[str] = None

class DiscordEmbedThumbnail(BaseModel):
    """Discord embed thumbnail model"""
    url: Optional[str] = None
    proxy_url: Optional[str] = None
    height: Optional[int] = None
    width: Optional[int] = None

class DiscordEmbedVideo(BaseModel):
    """Discord embed video model"""
    url: Optional[str] = None
    proxy_url: Optional[str] = None
    height: Optional[int] = None
    width: Optional[int] = None

class DiscordEmbedImage(BaseModel):
    """Discord embed image model"""
    url: Optional[str] = None
    proxy_url: Optional[str] = None
    height: Optional[int] = None
    width: Optional[int] = None

class DiscordEmbedProvider(BaseModel):
    """Discord embed provider model"""
    name: Optional[str] = None
    url: Optional[str] = None

class DiscordEmbedAuthor(BaseModel):
    """Discord embed author model"""
    name: Optional[str] = None
    url: Optional[str] = None
    icon_url: Optional[str] = None
    proxy_icon_url: Optional[str] = None

class DiscordEmbedFooter(BaseModel):
    """Discord embed footer model"""
    text: Optional[str] = None
    icon_url: Optional[str] = None
    proxy_icon_url: Optional[str] = None

class DiscordEmbedField(BaseModel):
    """Discord embed field model"""
    name: str
    value: str
    inline: bool = False

class DiscordEmbed(BaseModel):
    """Discord embed model"""
    title: Optional[str] = None
    type: Optional[str] = "rich"
    description: Optional[str] = None
    url: Optional[str] = None
    timestamp: Optional[datetime] = None
    color: Optional[int] = None
    footer: Optional[DiscordEmbedFooter] = None
    image: Optional[DiscordEmbedImage] = None
    thumbnail: Optional[DiscordEmbedThumbnail] = None
    video: Optional[DiscordEmbedVideo] = None
    provider: Optional[DiscordEmbedProvider] = None
    author: Optional[DiscordEmbedAuthor] = None
    fields: List[DiscordEmbedField] = []

class DiscordReaction(BaseModel):
    """Discord reaction model"""
    count: int
    me: bool
    emoji: Dict[str, Any]

class DiscordMessageActivity(BaseModel):
    """Discord message activity model"""
    type: int
    party_id: Optional[str] = None

class DiscordMessageApplication(BaseModel):
    """Discord message application model"""
    id: str
    cover_image: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    name: str

class DiscordMessageReference(BaseModel):
    """Discord message reference model"""
    message_id: Optional[str] = None
    channel_id: Optional[str] = None
    guild_id: Optional[str] = None
    fail_if_not_exists: bool = True

class DiscordMessage(BaseModel):
    """Discord message model"""
    id: str
    channel_id: str
    author: DiscordUser
    content: str
    timestamp: datetime
    edited_timestamp: Optional[datetime] = None
    tts: bool = False
    mention_everyone: bool = False
    mentions: List[DiscordUser] = []
    mention_roles: List[str] = []
    mention_channels: List[Any] = []
    attachments: List[DiscordAttachment] = []
    embeds: List[DiscordEmbed] = []
    reactions: List[DiscordReaction] = []
    nonce: Optional[str] = None
    pinned: bool = False
    webhook_id: Optional[str] = None
    type: int = 0
    activity: Optional[DiscordMessageActivity] = None
    application: Optional[DiscordMessageApplication] = None
    message_reference: Optional[DiscordMessageReference] = None
    flags: Optional[int] = None
    referenced_message: Optional['DiscordMessage'] = None
    interaction: Optional[Dict[str, Any]] = None
    thread: Optional[Dict[str, Any]] = None
    components: Optional[List[Any]] = None
    sticker_items: Optional[List[Any]] = None

class DiscordWebhookEvent(BaseModel):
    """Discord webhook event model"""
    id: str
    guild_id: Optional[str] = None
    channel_id: str
    type: str = Field(..., description="Event type: MESSAGE_CREATE, MESSAGE_UPDATE, MESSAGE_DELETE")
    message: Optional[DiscordMessage] = None
    
    @validator('type')
    def validate_event_type(cls, v):
        """Validate that the event type is supported"""
        valid_types = ['MESSAGE_CREATE', 'MESSAGE_UPDATE', 'MESSAGE_DELETE']
        if v not in valid_types:
            raise ValueError(f"Invalid event type: {v}. Must be one of: {valid_types}")
        return v
    
    @property
    def content(self) -> str:
        """Get message content for backward compatibility"""
        return self.message.content if self.message else ""
    
    @property
    def author(self) -> Optional[DiscordUser]:
        """Get message author for backward compatibility"""
        return self.message.author if self.message else None