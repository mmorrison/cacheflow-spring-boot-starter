"""
Discord Strategy Signal service for automated high-signal posts.
"""

import logging
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.content import ContentItem
from app.core.curation import curation_service
from app.core.integrations import DiscordIntegration
from app.schemas.content import ContentResponse, ContentCategory

logger = logging.getLogger(__name__)

class StrategySignalService:
    """
    Service for identifying high-signal strategy content and broadcasting to Discord.
    """

    def __init__(self, discord_integration: DiscordIntegration, redis_client):
        self.discord_integration = discord_integration
        self.redis_client = redis_client
        self.signal_threshold = 0.5  # Default score threshold for "high-signal"
        self.history_key = "discord:signals:history"

    async def find_high_signal_content(
        self, db: AsyncSession, days: int = 1, category: Optional[ContentCategory] = ContentCategory.STRATEGY
    ) -> List[ContentResponse]:
        """
        Find content items from the last N days with scores above the threshold.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        stmt = (
            select(ContentItem)
            .options(selectinload(ContentItem.source))
            .where(ContentItem.published_at >= cutoff_date)
        )
        
        if category:
            stmt = stmt.where(ContentItem.category == category)
            
        result = await db.execute(stmt)
        items = result.scalars().all()
        
        high_signal_items = []
        for item in items:
            # Check if already sent
            if await self.redis_client.sismember(self.history_key, str(item.id)):
                continue
                
            # Get live signals and calculate score
            redis_signals = curation_service.get_item_signals(item.id)
            db_signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
            total_upvotes = db_signals.get("upvotes", 0) + redis_signals.get("upvotes", 0)
            total_downvotes = db_signals.get("downvotes", 0) + redis_signals.get("downvotes", 0)
            
            score = curation_service.calculate_score(
                total_upvotes, total_downvotes, item.published_at or item.created_at
            )
            
            if score >= self.signal_threshold:
                content_response = ContentResponse(
                    id=item.id,
                    title=item.title,
                    description=item.description,
                    url=item.url,
                    source=item.source.type if item.source else None,
                    external_id=item.external_id,
                    author=item.author,
                    published_at=item.published_at,
                    thumbnail_url=item.thumbnail_url,
                    curation_signals={"upvotes": total_upvotes, "downvotes": total_downvotes},
                    score=score,
                    category=item.category,
                    tags=item.tags or [],
                )
                high_signal_items.append(content_response)
                
        return high_signal_items

    def format_discord_embed(self, item: ContentResponse) -> Dict[str, Any]:
        """
        Format a content item as a Discord embed.
        """
        color = 0x6366f1  # RiftBound Indigo
        if item.category == ContentCategory.STRATEGY:
            color = 0x10b981  # Strategy Green
        elif item.category == ContentCategory.NEWS:
            color = 0x3b82f6  # News Blue
            
        embed = {
            "title": item.title,
            "description": item.description[:2048] if item.description else "No description available.",
            "url": str(item.url),
            "color": color,
            "timestamp": item.published_at.isoformat() if item.published_at else datetime.utcnow().isoformat(),
            "footer": {
                "text": f"Source: {item.source.upper() if item.source else 'Community'}"
            },
            "fields": [
                {
                    "name": "Curation Signal",
                    "value": f"↑ {item.curation_signals['upvotes']} upvotes",
                    "inline": True
                },
                {
                    "name": "Score",
                    "value": f"{item.score:.2f}",
                    "inline": True
                }
            ]
        }
        
        if item.author:
            embed["author"] = {"name": item.author}
            
        if item.thumbnail_url:
            embed["thumbnail"] = {"url": str(item.thumbnail_url)}
            
        return embed

    async def dispatch_signals(
        self, db: AsyncSession, channel_id: Optional[str] = None, webhook_url: Optional[str] = None
    ) -> int:
        """
        Identify and dispatch high-signal content to Discord.
        """
        items = await self.find_high_signal_content(db)
        if not items:
            logger.info("No new high-signal content found for Discord dispatch.")
            return 0
            
        count = 0
        for item in items:
            embed = self.format_discord_embed(item)
            
            success = False
            if channel_id:
                response = await self.discord_integration.send_channel_message(
                    channel_id=channel_id,
                    content="🚀 **New High-Signal Strategy Guide!**",
                    embeds=[embed]
                )
                success = response.success
            elif webhook_url:
                # Basic webhook execution (assuming webhook_url contains id/token or we use execute_webhook)
                # For simplicity, if webhook_url is provided, we'll assume it's for execute_webhook
                # In a real app, we'd parse the URL or have a separate webhook service.
                logger.warning("Webhook dispatch not fully implemented with direct URL.")
                
            if success:
                # Mark as sent in Redis
                await self.redis_client.sadd(self.history_key, str(item.id))
                count += 1
                logger.info(f"Dispatched strategy signal to Discord: {item.title}")
                
        return count
