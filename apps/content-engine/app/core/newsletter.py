"""
Newsletter generation and dispatch service
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.content import ContentItem
from app.core.curation import curation_service
from app.core.integrations import SendGridIntegration
from app.schemas.content import ContentResponse

logger = logging.getLogger(__name__)


class NewsletterService:
    """
    Service for generating and dispatching the weekly newsletter digest.
    """

    def __init__(self, sendgrid_integration: SendGridIntegration):
        self.sendgrid_integration = sendgrid_integration

    async def generate_weekly_digest(
        self, db: AsyncSession, top_n: int = 5
    ) -> List[ContentResponse]:
        """
        Generate a list of top-ranked content items from the last 7 days.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=7)

        # Fetch items from the last 7 days
        stmt = (
            select(ContentItem)
            .options(selectinload(ContentItem.source))
            .where(ContentItem.published_at >= cutoff_date)
        )

        result = await db.execute(stmt)
        items = result.scalars().all()

        # Calculate scores and enhance items
        enhanced_items = []
        for item in items:
            # Get live signals from Redis
            redis_signals = curation_service.get_item_signals(item.id)

            # Combine with persisted signals
            db_signals = item.curation_signals
            total_upvotes = db_signals.upvotes + redis_signals.get("upvotes", 0)
            total_downvotes = db_signals.downvotes + redis_signals.get("downvotes", 0)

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
                curation_signals={
                    "upvotes": total_upvotes,
                    "downvotes": total_downvotes,
                },
                score=curation_service.calculate_score(
                    total_upvotes, total_downvotes, item.published_at or item.created_at
                ),
                category=item.category,
                tags=item.tags or [],
            )
            enhanced_items.append(content_response)

        # Sort by score descending and take top N
        enhanced_items.sort(key=lambda x: x.score or 0, reverse=True)
        return enhanced_items[:top_n]

    def format_digest_html(self, items: List[ContentResponse]) -> str:
        """
        Format the content items into an HTML newsletter.
        """
        html = """
        <html>
        <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h1 style="color: #6366f1; border-bottom: 2px solid #6366f1; padding-bottom: 10px;">RiftBound Weekly Digest</h1>
            <p>Here are the top-ranked strategy guides and news from the community this week!</p>
            <div style="margin-top: 20px;">
        """

        for item in items:
            html += f"""
                <div style="margin-bottom: 30px; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; background-color: #fff;">
                    {f'<img src="{item.thumbnail_url}" style="width: 100%; height: auto;" />' if item.thumbnail_url else ""}
                    <div style="padding: 15px;">
                        <h2 style="margin-top: 0; font-size: 1.25rem;">
                            <a href="{item.url}" style="color: #4f46e5; text-decoration: none;">{item.title}</a>
                        </h2>
                        <p style="color: #64748b; font-size: 0.9rem; margin-bottom: 10px;">
                            By {item.author or "Community"} • {item.source.upper() if item.source else "Article"}
                        </p>
                        <p style="margin-bottom: 15px;">{item.description[:200] + "..." if item.description and len(item.description) > 200 else item.description or ""}</p>
<div style="display: flex; align-items: center; color: #6366f1; font-weight: bold;">
                            <span>↑ {item.curation_signals.upvotes} upvotes</span>
                        </div>
                    </div>
                </div>
            """

        html += """
            </div>
            <footer style="margin-top: 40px; text-align: center; color: #94a3b8; font-size: 0.8rem;">
                <p>You are receiving this because you signed up for RiftBound updates.</p>
                <p><a href="#" style="color: #94a3b8;">Unsubscribe</a></p>
            </footer>
        </body>
        </html>
        """
        return html

    async def send_weekly_newsletter(
        self, db: AsyncSession, recipient_emails: List[str]
    ) -> bool:
        """
        Generate and send the weekly newsletter to recipients.
        """
        items = await self.generate_weekly_digest(db)
        if not items:
            logger.info(
                "No content items found for the weekly newsletter. Skipping dispatch."
            )
            return False

        html_content = self.format_digest_html(items)
        subject = f"RiftBound Weekly Digest - {datetime.now().strftime('%b %d, %Y')}"

        response = await self.sendgrid_integration.send_bulk_email(
            to_emails=recipient_emails, subject=subject, content_html=html_content
        )

        return response.success
