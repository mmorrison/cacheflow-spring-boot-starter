# ABOUTME: Discord webhook integration service

import httpx
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime
import json
from pydantic import BaseModel, Field

from app.core.config import settings


class DiscordEmbed(BaseModel):
    """Discord embed object for rich messages"""

    title: str
    description: str
    color: Optional[int] = Field(default=None)  # Decimal color code
    fields: Optional[List[Dict[str, Any]]] = Field(default=None)
    timestamp: Optional[datetime] = Field(default=None)
    footer: Optional[Dict[str, str]] = Field(default=None)
    author: Optional[Dict[str, str]] = Field(default=None)


class DiscordMessage(BaseModel):
    """Discord webhook message structure"""

    content: Optional[str] = Field(default=None)
    username: Optional[str] = Field(default="RiftBound Bot")
    avatar_url: Optional[str] = Field(default=None)
    embeds: Optional[List[DiscordEmbed]] = Field(default=None)


class DiscordWebhookService:
    """Service for sending Discord webhook notifications"""

    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url or settings.DISCORD_WEBHOOK_URL
        self.client = httpx.AsyncClient(timeout=10.0)

    async def send_message(self, message: DiscordMessage) -> bool:
        """
        Send a message to Discord webhook
        Returns True if successful, False otherwise
        """
        if not self.webhook_url:
            # Skip if webhook URL is not configured
            return False

        try:
            payload = message.model_dump(exclude_none=True)

            # Convert datetime objects to ISO format strings
            if "embeds" in payload:
                for embed in payload["embeds"]:
                    if "timestamp" in embed and isinstance(
                        embed["timestamp"], datetime
                    ):
                        embed["timestamp"] = embed["timestamp"].isoformat()

            response = await self.client.post(self.webhook_url, json=payload)

            if response.status_code in [200, 204]:
                return True
            else:
                print(
                    f"Discord webhook failed: {response.status_code} - {response.text}"
                )
                return False

        except Exception as e:
            print(f"Error sending Discord webhook: {e}")
            return False

    async def notify_content_submission(self, submission_data: Dict[str, Any]) -> bool:
        """
        Send notification for new content submission
        """
        # Color: Blue for new submissions
        embed = DiscordEmbed(
            title=f"📝 New Content Submission: {submission_data['title']}",
            description=f"A new {submission_data['content_type']} has been submitted for review.",
            color=3447003,  # Blue
            fields=[
                {"name": "URL", "value": submission_data["url"], "inline": False},
                {
                    "name": "Submitted By",
                    "value": submission_data["user_id"],
                    "inline": True,
                },
                {
                    "name": "Content Type",
                    "value": submission_data["content_type"],
                    "inline": True,
                },
                {"name": "Status", "value": submission_data["status"], "inline": True},
            ],
            timestamp=datetime.utcnow(),
            footer={"text": "RiftBound Content Platform"},
        )

        # Add description if available
        if submission_data.get("description"):
            embed.description += (
                f"\n\n**Description:** {submission_data['description']}"
            )

        # Add tags if available
        if submission_data.get("tags"):
            tags_str = ", ".join(submission_data["tags"])
            if embed.fields is None:
                embed.fields = []
            embed.fields.append({"name": "Tags", "value": tags_str, "inline": False})

        message = DiscordMessage(
            content="🔔 **New Content Submission Requires Review**", embeds=[embed]
        )

        return await self.send_message(message)

    async def notify_content_approved(self, submission_data: Dict[str, Any]) -> bool:
        """
        Send notification when content is approved
        """
        # Color: Green for approved content
        embed = DiscordEmbed(
            title=f"✅ Content Approved: {submission_data['title']}",
            description=f"The submitted content has been approved and is now live!",
            color=3066993,  # Green
            fields=[
                {"name": "URL", "value": submission_data["url"], "inline": False},
                {
                    "name": "Content Type",
                    "value": submission_data["content_type"],
                    "inline": True,
                },
                {
                    "name": "Approved By",
                    "value": submission_data.get("moderator_id", "System"),
                    "inline": True,
                },
            ],
            timestamp=datetime.utcnow(),
            footer={"text": "RiftBound Content Platform"},
        )

        message = DiscordMessage(
            content="🎉 **Content Approved and Published**", embeds=[embed]
        )

        return await self.send_message(message)

    async def notify_content_rejected(
        self, submission_data: Dict[str, Any], reason: str
    ) -> bool:
        """
        Send notification when content is rejected
        """
        # Color: Red for rejected content
        embed = DiscordEmbed(
            title=f"❌ Content Rejected: {submission_data['title']}",
            description=f"The submitted content has been rejected.",
            color=15158332,  # Red
            fields=[
                {"name": "URL", "value": submission_data["url"], "inline": False},
                {
                    "name": "Content Type",
                    "value": submission_data["content_type"],
                    "inline": True,
                },
                {
                    "name": "Rejected By",
                    "value": submission_data.get("moderator_id", "System"),
                    "inline": True,
                },
                {"name": "Reason", "value": reason, "inline": False},
            ],
            timestamp=datetime.utcnow(),
            footer={"text": "RiftBound Content Platform"},
        )

        message = DiscordMessage(
            content="🚫 **Content Submission Rejected**", embeds=[embed]
        )

        return await self.send_message(message)

    async def notify_system_alert(
        self, title: str, message: str, level: str = "warning"
    ) -> bool:
        """
        Send system alert/notification
        """
        # Color coding based on alert level
        colors = {
            "info": 3447003,  # Blue
            "warning": 15105570,  # Orange
            "error": 15158332,  # Red
            "success": 3066993,  # Green
        }

        color = colors.get(level.lower(), 3447003)

        embed = DiscordEmbed(
            title=f"🔰 {title}",
            description=message,
            color=color,
            timestamp=datetime.utcnow(),
            footer={"text": "RiftBound System Alert"},
        )

        discord_message = DiscordMessage(
            content=f"**System Alert: {level.upper()}**", embeds=[embed]
        )

        return await self.send_message(discord_message)

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()


# Global instance for easy access
discord_webhook_service = DiscordWebhookService()
