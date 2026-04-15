"""
Enhanced async backend services with caching and performance optimizations
"""

import asyncio
import uuid
import random
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, delete
from sqlalchemy.orm import selectinload

from app.models.content import Source, ContentItem
from app.schemas.content import ContentResponse, ContentCategory
from app.core.cache import RiftBoundCacheService
from app.core.curation import curation_service


class ContentService:
    """
    Enhanced content service with caching and async operations.
    Provides high-performance access to content data with multi-layer caching.
    """

    def __init__(self, cache_service: RiftBoundCacheService):
        self.cache_service = cache_service
        self.cache_ttl = 300  # 5 minutes default TTL
        self.cache_tags = {"content", "api"}

    async def get_content_items(
        self, db: AsyncSession, skip: int = 0, limit: int = 100, use_cache: bool = True
    ) -> List[ContentResponse]:
        """
        Get content items with caching support and DB-level ranking.
        """
        cache_key = f"content:list:{skip}:{limit}"

        if use_cache:
            cached_result = await self.cache_service.get(cache_key)
            if cached_result is not None:
                return cached_result

        # Use async database operations with server-side sorting by score
        stmt = (
            select(ContentItem)
            .options(selectinload(ContentItem.source))
            .order_by(ContentItem.score.desc())
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(stmt)
        items = result.scalars().all()

        # Apply ranking score using curation service for fresh live signals
        enhanced_items = []
        for item in items:
            # Get live signals from Redis
            redis_signals = curation_service.get_item_signals(item.id)

            # Combine with persisted signals
            db_signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
            total_upvotes = db_signals.get("upvotes", 0) + redis_signals.get(
                "upvotes", 0
            )
            total_downvotes = db_signals.get("downvotes", 0) + redis_signals.get(
                "downvotes", 0
            )

            # Convert to response model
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

        # Re-sort only if live signals changed the relative order of the fetched subset
        enhanced_items.sort(key=lambda x: x.score or 0, reverse=True)

        # Cache the result
        if use_cache:
            await self.cache_service.put(
                cache_key, enhanced_items, ttl=self.cache_ttl, tags=self.cache_tags
            )

        return enhanced_items

    async def get_content_item(
        self, db: AsyncSession, item_id: uuid.UUID, use_cache: bool = True
    ) -> Optional[ContentResponse]:
        """
        Get a single content item by ID with caching.
        """
        cache_key = f"content:item:{item_id}"

        if use_cache:
            cached_result = await self.cache_service.get(cache_key)
            if cached_result is not None:
                return cached_result

        stmt = (
            select(ContentItem)
            .options(selectinload(ContentItem.source))
            .where(ContentItem.id == item_id)
        )

        result = await db.execute(stmt)
        item = result.scalar_one_or_none()

        if not item:
            return None

        # Get live signals from Redis
        redis_signals = curation_service.get_item_signals(item.id)

        # Combine with persisted signals
        db_signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
        total_upvotes = db_signals.get("upvotes", 0) + redis_signals.get("upvotes", 0)
        total_downvotes = db_signals.get("downvotes", 0) + redis_signals.get(
            "downvotes", 0
        )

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
            score=curation_service.calculate_score(
                total_upvotes, total_downvotes, item.published_at or item.created_at
            ),
            category=item.category,
            tags=item.tags or [],
        )

        # Cache the result
        if use_cache:
            await self.cache_service.put(
                cache_key, content_response, ttl=self.cache_ttl, tags=self.cache_tags
            )

        return content_response

    async def search_content(
        self,
        db: AsyncSession,
        q: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Dict[str, Any]:
        """
        Search and filter content items using SQLAlchemy.
        This is a basic implementation that will be replaced by Elasticsearch.
        """
        stmt = select(ContentItem).options(selectinload(ContentItem.source))

        if q:
            # Simple keyword search on title and description
            stmt = stmt.where(
                (ContentItem.title.ilike(f"%{q}%")) | 
                (ContentItem.description.ilike(f"%{q}%"))
            )

        if category:
            stmt = stmt.where(ContentItem.category == category)

        if tags:
            # Filter items that have at least one of the tags
            stmt = stmt.where(ContentItem.tags.overlap(tags))

        # Count total matches
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = await db.scalar(count_stmt) or 0

        # Apply sorting and pagination
        stmt = stmt.order_by(ContentItem.score.desc()).offset(skip).limit(limit)
        
        result = await db.execute(stmt)
        items = result.scalars().all()

        # Map to response models
        enhanced_items = []
        for item in items:
            # Get live signals from Redis
            redis_signals = curation_service.get_item_signals(item.id)
            db_signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
            
            total_upvotes = db_signals.get("upvotes", 0) + redis_signals.get("upvotes", 0)
            total_downvotes = db_signals.get("downvotes", 0) + redis_signals.get("downvotes", 0)

            enhanced_items.append(ContentResponse(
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
            ))

        return {
            "total": total,
            "items": enhanced_items,
            "skip": skip,
            "limit": limit
        }

    async def get_sources(
        self, db: AsyncSession, use_cache: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Get all sources with caching.
        """
        cache_key = "content:sources:all"

        if use_cache:
            cached_result = await self.cache_service.get(cache_key)
            if cached_result is not None:
                return cached_result

        stmt = select(Source).where(Source.is_active == True)
        result = await db.execute(stmt)
        sources = result.scalars().all()

        sources_data = [
            {
                "id": source.id,
                "type": source.type.value,
                "name": source.name,
                "url": source.url,
                "is_active": source.is_active,
                "last_scraped_at": source.last_scraped_at,
                "next_scrape_at": source.next_scrape_at,
                "frequency": source.frequency,
            }
            for source in sources
        ]

        # Cache the result
        if use_cache:
            await self.cache_service.put(
                cache_key, sources_data, ttl=self.cache_ttl, tags={"sources", "api"}
            )

        return sources_data

    async def invalidate_content_cache(self, *item_ids: uuid.UUID):
        """
        Invalidate cache for specific content items.
        """
        for item_id in item_ids:
            cache_keys = [
                f"content:item:{item_id}",
                f"content:list:*",  # Invalidate list caches that might contain this item
            ]
            for key_pattern in cache_keys:
                if "*" in key_pattern:
                    # Pattern-based invalidation (would need pattern matching in cache service)
                    # For now, just invalidate by tags
                    await self.cache_service.evict_by_tags("content")
                else:
                    await self.cache_service.evict(key_pattern)

    async def invalidate_all_content_cache(self):
        """
        Invalidate all content-related cache entries.
        """
        await self.cache_service.evict_by_tags("content")


class SourceService:
    """
    Enhanced source management service with caching and async operations.
    """

    def __init__(self, cache_service: RiftBoundCacheService):
        self.cache_service = cache_service
        self.cache_ttl = 600  # 10 minutes default TTL for sources

    async def get_sources(
        self, db: AsyncSession, use_cache: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Get all sources with caching.
        """
        cache_key = "content:sources:all"

        if use_cache:
            cached_result = await self.cache_service.get(cache_key)
            if cached_result is not None:
                return cached_result

        stmt = select(Source).where(Source.is_active == True)
        result = await db.execute(stmt)
        sources = result.scalars().all()

        sources_data = [
            {
                "id": source.id,
                "type": source.type.value,
                "name": source.name,
                "url": source.url,
                "is_active": source.is_active,
                "last_scraped_at": source.last_scraped_at,
                "next_scrape_at": source.next_scrape_at,
                "frequency": source.frequency,
            }
            for source in sources
        ]

        # Cache the result
        if use_cache:
            await self.cache_service.put(
                cache_key, sources_data, ttl=self.cache_ttl, tags={"sources", "api"}
            )

        return sources_data

    async def get_sources_due_for_scraping(self, db: AsyncSession) -> List[Source]:
        """
        Get sources that are due for scraping.
        """
        now = datetime.utcnow()
        stmt = select(Source).where(
            Source.is_active == True, Source.next_scrape_at <= now
        )

        result = await db.execute(stmt)
        return result.scalars().all()

    async def update_source_scrape_metadata(
        self, db: AsyncSession, source_id: uuid.UUID, new_items_count: int = 0
    ) -> Source:
        """
        Update source metadata after scraping.
        """
        source = await db.get(Source, source_id)
        if not source:
            raise ValueError(f"Source {source_id} not found")

        # Add jitter to prevent thundering herd
        jitter = random.randint(-5, 5)  # +/- 5 minutes jitter

        source.last_scraped_at = datetime.utcnow()
        source.next_scrape_at = (
            datetime.utcnow() + source.frequency + timedelta(minutes=jitter)
        )

        await db.commit()
        await db.refresh(source)

        # Invalidate source cache
        await self.cache_service.evict_by_tags("sources")

        return source

    async def get_source_stats(self, db: AsyncSession) -> Dict[str, Any]:
        """
        Get statistics about sources and their content.
        """
        cache_key = "content:sources:stats"

        cached_result = await self.cache_service.get(cache_key)
        if cached_result is not None:
            return cached_result

        # Get total source count
        total_sources = await db.scalar(
            select(func.count(Source.id)).where(Source.is_active == True)
        )

        # Get total content items count
        total_items = await db.scalar(select(func.count(ContentItem.id)))

        # Get items by source type
        source_type_stats = await db.execute(
            select(Source.type, func.count(ContentItem.id).label("item_count"))
            .join(ContentItem, Source.id == ContentItem.source_id, isouter=True)
            .group_by(Source.type)
        )

        stats = {
            "total_sources": total_sources or 0,
            "total_content_items": total_items or 0,
            "by_source_type": [
                {
                    "type": stat.type.value if stat.type else "unknown",
                    "count": stat.item_count or 0,
                }
                for stat in source_type_stats
            ],
        }

        # Cache the result
        await self.cache_service.put(
            cache_key,
            stats,
            ttl=1800,  # 30 minutes TTL for stats
            tags={"stats", "sources"},
        )

        return stats


class AnalyticsService:
    """
    Analytics service for tracking content performance and user engagement.
    """

    def __init__(self, cache_service: RiftBoundCacheService):
        self.cache_service = cache_service

    async def get_content_analytics(
        self, db: AsyncSession, days: int = 7
    ) -> Dict[str, Any]:
        """
        Get content analytics for the specified number of days.
        """
        cache_key = f"analytics:content:{days}days"

        cached_result = await self.cache_service.get(cache_key)
        if cached_result is not None:
            return cached_result

        cutoff_date = datetime.utcnow() - timedelta(days=days)

        # Get content items created in the time period
        new_items_stmt = select(func.count(ContentItem.id)).where(
            ContentItem.created_at >= cutoff_date
        )
        new_items_count = await db.scalar(new_items_stmt) or 0

        # Get total engagement metrics
        engagement_stats = await db.execute(
            select(
                func.sum(ContentItem.curation_signals["upvotes"].as_integer()).label(
                    "total_upvotes"
                ),
                func.sum(ContentItem.curation_signals["downvotes"].as_integer()).label(
                    "total_downvotes"
                ),
            )
        )

        engagement = engagement_stats.first()

        analytics = {
            "period_days": days,
            "new_content_items": new_items_count,
            "total_upvotes": engagement.total_upvotes or 0,
            "total_downvotes": engagement.total_downvotes or 0,
            "engagement_rate": (
                (engagement.total_upvotes or 0) + (engagement.total_downvotes or 0)
            )
            / max(new_items_count, 1),
        }

        # Cache the result
        await self.cache_service.put(
            cache_key,
            analytics,
            ttl=3600,  # 1 hour TTL
            tags={"analytics", "content"},
        )

        return analytics
