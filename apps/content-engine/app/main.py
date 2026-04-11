from fastapi import FastAPI, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional, Dict, Any
import uuid
import os

from app.workers.tasks import orchestrate_scraping
from app.db.session import get_db, engine, Base
from app.db.events import (
    on_content_item_insert,
    on_content_item_update,
    on_content_item_delete,
)
from app.models.content import Source, ContentItem
from app.schemas.content import (
    SourceCreate,
    SourceResponse,
    SourceUpdate,
    ContentResponse,
)
from app.core.curation import curation_service
from app.core.cache import CacheFlowService
from app.core.cache_config import create_cache_service, CacheSettings
from app.core.services import ContentService, SourceService, AnalyticsService
from app.core.integrations import (
    IntegrationService,
    DiscordIntegration,
    AnalyticsIntegration,
    SendGridIntegration,
)
from app.core.newsletter import NewsletterService
from app.core.discord_signals import StrategySignalService
from app.services.search import SearchService
from app.config.elasticsearch import elasticsearch_config
from app.schemas.search import SearchQuery, SearchFilters, SearchResponse, SearchSortOrder
from app.middleware.auth import KratosAuthMiddleware

app = FastAPI(title="RiftBound Content Aggregation Engine")

app.add_middleware(KratosAuthMiddleware)

# Global services
cache_service: Optional[CacheFlowService] = None
content_service: Optional[ContentService] = None
source_service: Optional[SourceService] = None
analytics_service: Optional[AnalyticsService] = None
integration_service: Optional[IntegrationService] = None
discord_integration: Optional[DiscordIntegration] = None
analytics_integration: Optional[AnalyticsIntegration] = None
sendgrid_integration: Optional[SendGridIntegration] = None
newsletter_service: Optional[NewsletterService] = None
strategy_signal_service: Optional[StrategySignalService] = None
search_service: Optional[SearchService] = None


@app.on_event("startup")
async def startup():
    global \
        cache_service, \
        content_service, \
        source_service, \
        analytics_service, \
        integration_service, \
        discord_integration, \
        analytics_integration, \
        sendgrid_integration, \
        newsletter_service, \
        strategy_signal_service, \
        search_service

    # Create tables if they don't exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Initialize services
    cache_service = await create_cache_service()
    content_service = ContentService(cache_service)
    source_service = SourceService(cache_service)
    analytics_service = AnalyticsService(cache_service)
    integration_service = IntegrationService(cache_service)
    discord_integration = DiscordIntegration(integration_service)
    analytics_integration = AnalyticsIntegration(integration_service)
    sendgrid_integration = SendGridIntegration(integration_service)
    newsletter_service = NewsletterService(sendgrid_integration)
    strategy_signal_service = StrategySignalService(
        discord_integration, cache_service.redis_client
    )
    elasticsearch_service = await elasticsearch_config.get_client()
    search_service = SearchService(elasticsearch_service)
    await search_service.create_index()
    print("All services initialized successfully")


@app.on_event("shutdown")
async def shutdown():
    global cache_service, integration_service
    if cache_service:
        # Clean up Redis connection if exists
        if hasattr(cache_service, "redis_client") and cache_service.redis_client:
            await cache_service.redis_client.close()

    if integration_service:
        # Clean up HTTP client for integrations
        await integration_service.close()

    print("Services shutdown complete")


def get_cache() -> CacheFlowService:
    """Dependency to get cache service."""
    if cache_service is None:
        raise HTTPException(status_code=500, detail="Cache service not initialized")
    return cache_service


def get_content_service() -> ContentService:
    """Dependency to get content service."""
    if content_service is None:
        raise HTTPException(status_code=500, detail="Content service not initialized")
    return content_service


def get_source_service() -> SourceService:
    """Dependency to get source service."""
    if source_service is None:
        raise HTTPException(status_code=500, detail="Source service not initialized")
    return source_service


def get_analytics_service() -> AnalyticsService:
    """Dependency to get analytics service."""
    if analytics_service is None:
        raise HTTPException(status_code=500, detail="Analytics service not initialized")
    return analytics_service


def get_integration_service() -> IntegrationService:
    """Dependency to get integration service."""
    if integration_service is None:
        raise HTTPException(
            status_code=500, detail="Integration service not initialized"
        )
    return integration_service


def get_discord_integration() -> DiscordIntegration:
    """Dependency to get Discord integration service."""
    if discord_integration is None:
        raise HTTPException(
            status_code=500, detail="Discord integration service not initialized"
        )
    return discord_integration


def get_analytics_integration() -> AnalyticsIntegration:
    """Dependency to get analytics integration service."""
    if analytics_integration is None:
        raise HTTPException(
            status_code=500, detail="Analytics integration service not initialized"
        )
    return analytics_integration


def get_sendgrid_integration() -> SendGridIntegration:
    """Dependency to get SendGrid integration service."""
    if sendgrid_integration is None:
        raise HTTPException(
            status_code=500, detail="SendGrid integration service not initialized"
        )
    return sendgrid_integration


def get_newsletter_service() -> NewsletterService:
    """Dependency to get Newsletter service."""
    if newsletter_service is None:
        raise HTTPException(
            status_code=500, detail="Newsletter service not initialized"
        )
    return newsletter_service


def get_strategy_signal_service() -> StrategySignalService:
    """Dependency to get Strategy Signal service."""
    if strategy_signal_service is None:
        raise HTTPException(
            status_code=500, detail="Strategy Signal service not initialized"
        )
    return strategy_signal_service


@app.get("/")
def read_root():
    return {"message": "RiftBound Content Aggregation Engine is running."}


@app.post("/scrape/all")
def trigger_all_scrape():
    orchestrate_scraping.delay()
    return {"status": "Global scraping orchestration triggered"}


# Source Management
@app.post("/sources", response_model=SourceResponse)
async def create_source(source: SourceCreate, db: AsyncSession = Depends(get_db)):
    db_source = Source(**source.dict())
    db.add(db_source)
    await db.commit()
    await db.refresh(db_source)
    return db_source


@app.get("/sources", response_model=List[SourceResponse])
async def list_sources(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Source))
    return result.scalars().all()


@app.get("/sources/{source_id}", response_model=SourceResponse)
async def get_source(source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    db_source = await db.get(Source, source_id)
    if not db_source:
        raise HTTPException(status_code=44, detail="Source not found")
    return db_source


@app.patch("/sources/{source_id}", response_model=SourceResponse)
async def update_source(
    source_id: uuid.UUID,
    source_update: SourceUpdate,
    db: AsyncSession = Depends(get_db),
):
    db_source = await db.get(Source, source_id)
    if not db_source:
        raise HTTPException(status_code=44, detail="Source not found")

    update_data = source_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_source, key, value)

    await db.commit()
    await db.refresh(db_source)
    return db_source


@app.delete("/sources/{source_id}")
async def delete_source(source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    db_source = await db.get(Source, source_id)
    if not db_source:
        raise HTTPException(status_code=44, detail="Source not found")

    await db.delete(db_source)
    await db.commit()
    return {"status": "deleted"}


# Content Management
@app.get("/content", response_model=List[ContentResponse])
async def list_content(
    skip: int = 0,
    limit: int = 100,
    use_cache: bool = True,
    db: AsyncSession = Depends(get_db),
    content_svc: ContentService = Depends(get_content_service),
):
    """Get content items with optimized caching and async operations."""
    return await content_svc.get_content_items(db, skip, limit, use_cache)


@app.get("/content/{item_id}", response_model=ContentResponse)
async def get_content_item(
    item_id: uuid.UUID,
    use_cache: bool = True,
    db: AsyncSession = Depends(get_db),
    content_svc: ContentService = Depends(get_content_service),
):
    """Get a single content item by ID with caching."""
    item = await content_svc.get_content_item(db, item_id, use_cache)
    if not item:
        raise HTTPException(status_code=404, detail="Content item not found")
    return item


@app.get("/search")
async def search_content(
    q: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    tags: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    content_svc: ContentService = Depends(get_content_service),
):
    """
    Search and filter content items with multi-criteria support.
    """
    tag_list = tags.split(",") if tags else None
    return await content_svc.search_content(
        db, q=q, category=category, tags=tag_list, skip=skip, limit=limit
    )


@app.post("/content/{item_id}/upvote")
async def upvote_content(item_id: uuid.UUID):
    count = curation_service.increment_signal(item_id, "upvotes")
    return {"status": "upvoted", "current_increments": count}


@app.post("/content/{item_id}/downvote")
async def downvote_content(item_id: uuid.UUID):
    count = curation_service.increment_signal(item_id, "downvotes")
    return {"status": "downvoted", "current_increments": count}


# Legacy endpoints
@app.post("/scrape/rss")
def trigger_rss_scrape():
    orchestrate_scraping.delay()
    return {"status": "RSS scraping triggered (via orchestration)"}


@app.post("/scrape/youtube")
def trigger_youtube_scrape():
    orchestrate_scraping.delay()
    return {"status": "YouTube scraping triggered (via orchestration)"}


# Cache Management Endpoints
@app.post("/cache/{key}")
async def cache_put(
    key: str,
    value: str,
    ttl: Optional[int] = 3600,
    tags: Optional[str] = None,
    cache: CacheFlowService = Depends(get_cache),
):
    """Store a value in the cache."""
    tag_set = set(tags.split(",")) if tags else set()
    await cache.put(key, value, ttl, tag_set)
    return {"status": "cached", "key": key, "ttl": ttl}


@app.get("/cache/{key}")
async def cache_get(key: str, cache: CacheFlowService = Depends(get_cache)):
    """Retrieve a value from the cache."""
    value = await cache.get(key)
    if value is None:
        raise HTTPException(status_code=404, detail="Cache key not found")
    return {"key": key, "value": value}


@app.delete("/cache/{key}")
async def cache_delete(key: str, cache: CacheFlowService = Depends(get_cache)):
    """Delete a specific cache key."""
    await cache.evict(key)
    return {"status": "deleted", "key": key}


@app.delete("/cache")
async def cache_clear(cache: CacheFlowService = Depends(get_cache)):
    """Clear all cache entries."""
    await cache.evict_all()
    return {"status": "cleared"}


@app.delete("/cache/by-tags/{tags}")
async def cache_evict_by_tags(tags: str, cache: CacheFlowService = Depends(get_cache)):
    """Evict cache entries by tags."""
    tag_list = tags.split(",")
    await cache.evict_by_tags(*tag_list)
    return {"status": "evicted", "tags": tag_list}


@app.get("/cache/metrics")
async def cache_metrics(cache: CacheFlowService = Depends(get_cache)):
    """Get cache metrics."""
    return cache.get_metrics()


@app.get("/cache/keys")
async def cache_keys(cache: CacheFlowService = Depends(get_cache)):
    """Get all cache keys."""
    return {"keys": list(cache.keys())}


@app.get("/cache/size")
async def cache_size(cache: CacheFlowService = Depends(get_cache)):
    """Get cache size."""
    return {"size": cache.size()}


# Enhanced Analytics Endpoints
@app.get("/analytics/content")
async def get_content_analytics(
    days: int = Query(7, ge=1, le=30, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db),
    analytics_svc: AnalyticsService = Depends(get_analytics_service),
):
    """Get content analytics for the specified number of days."""
    return await analytics_svc.get_content_analytics(db, days)


@app.get("/analytics/sources")
async def get_source_stats(
    db: AsyncSession = Depends(get_db),
    source_svc: SourceService = Depends(get_source_service),
):
    """Get source statistics and metrics."""
    return await source_svc.get_source_stats(db)


# Integration Management Endpoints
@app.get("/integrations")
async def get_all_integrations(
    integration_svc: IntegrationService = Depends(get_integration_service),
):
    """Get status of all registered integrations."""
    return integration_svc.get_all_integrations_status()


@app.get("/integrations/{integration_name}")
async def get_integration_status(
    integration_name: str,
    integration_svc: IntegrationService = Depends(get_integration_service),
):
    """Get the status of a specific integration."""
    return integration_svc.get_integration_status(integration_name)


@app.post("/integrations/{integration_name}/enable")
async def enable_integration(
    integration_name: str,
    integration_svc: IntegrationService = Depends(get_integration_service),
):
    """Enable a specific integration."""
    await integration_svc.enable_integration(integration_name)
    return {"status": "enabled", "integration": integration_name}


@app.post("/integrations/{integration_name}/disable")
async def disable_integration(
    integration_name: str,
    integration_svc: IntegrationService = Depends(get_integration_service),
):
    """Disable a specific integration."""
    await integration_svc.disable_integration(integration_name)
    return {"status": "disabled", "integration": integration_name}


# Discord Integration Endpoints
@app.post("/discord/channels/{channel_id}/messages")
async def send_discord_message(
    channel_id: str,
    content: str,
    embeds: Optional[List[Dict[str, Any]]] = None,
    discord_svc: DiscordIntegration = Depends(get_discord_integration),
):
    """Send a message to a Discord channel."""
    response = await discord_svc.send_channel_message(channel_id, content, embeds)
    if response.success:
        return {"status": "sent", "data": response.data}
    raise HTTPException(
        status_code=response.status_code or 500,
        detail=response.error or "Failed to send Discord message",
    )


@app.post("/discord/channels/{channel_id}/webhooks")
async def create_discord_webhook(
    channel_id: str,
    name: str,
    avatar_url: Optional[str] = None,
    discord_svc: DiscordIntegration = Depends(get_discord_integration),
):
    """Create a webhook for a Discord channel."""
    response = await discord_svc.create_webhook(channel_id, name, avatar_url)
    if response.success:
        return {"status": "created", "webhook": response.data}
    raise HTTPException(
        status_code=response.status_code or 500,
        detail=response.error or "Failed to create Discord webhook",
    )


@app.post("/discord/webhooks/{webhook_id}/{webhook_token}")
async def execute_discord_webhook(
    webhook_id: str,
    webhook_token: str,
    content: str,
    username: Optional[str] = None,
    avatar_url: Optional[str] = None,
    embeds: Optional[List[Dict[str, Any]]] = None,
    discord_svc: DiscordIntegration = Depends(get_discord_integration),
):
    """Execute a Discord webhook."""
    response = await discord_svc.execute_webhook(
        webhook_id, webhook_token, content, username, avatar_url, embeds
    )
    if response.success:
        return {"status": "executed", "data": response.data}
    raise HTTPException(
        status_code=response.status_code or 500,
        detail=response.error or "Failed to execute Discord webhook",
    )


# Analytics Integration Endpoints
@app.post("/analytics/events/track")
async def track_analytics_event(
    event_name: str,
    properties: Optional[Dict[str, Any]] = None,
    distinct_id: Optional[str] = None,
    analytics_integration_svc: AnalyticsIntegration = Depends(
        get_analytics_integration
    ),
):
    """Track an event in PostHog analytics."""
    response = await analytics_integration_svc.track_event(
        event_name, properties, distinct_id
    )
    if response.success:
        return {"status": "tracked", "event": event_name}
    raise HTTPException(
        status_code=response.status_code or 500,
        detail=response.error or "Failed to track analytics event",
    )


@app.get("/analytics/users/{user_id}")
async def get_user_analytics(
    user_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    analytics_integration_svc: AnalyticsIntegration = Depends(
        get_analytics_integration
    ),
):
    """Get analytics data for a specific user."""
    response = await analytics_integration_svc.get_user_analytics(
        user_id, date_from, date_to
    )
    if response.success:
        return response.data
    raise HTTPException(
        status_code=response.status_code or 500,
        detail=response.error or "Failed to get user analytics",
    )


# Enhanced Source Endpoints
@app.get("/sources/enhanced")
async def get_sources_enhanced(
    use_cache: bool = True,
    db: AsyncSession = Depends(get_db),
    source_svc: SourceService = Depends(get_source_service),
):
    """Get enhanced source information with caching."""
    return await source_svc.get_sources(db, use_cache)


@app.get("/sources/due-for-scraping")
async def get_sources_due_for_scraping(
    db: AsyncSession = Depends(get_db),
    source_svc: SourceService = Depends(get_source_service),
):
    """Get sources that are due for scraping (for internal monitoring)."""
    sources = await source_svc.get_sources_due_for_scraping(db)
    return [
        {
            "id": source.id,
            "name": source.name,
            "type": source.type.value,
            "next_scrape_at": source.next_scrape_at,
        }
        for source in sources
    ]


# Newsletter Endpoints
@app.post("/newsletter/send")
async def send_newsletter_email(
    to_email: str,
    subject: str,
    content_html: str,
    sendgrid_svc: SendGridIntegration = Depends(get_sendgrid_integration),
):
    """Send a newsletter email."""
    response = await sendgrid_svc.send_email(to_email, subject, content_html)
    if response.success:
        return {"status": "sent", "to": to_email}
    raise HTTPException(
        status_code=response.status_code or 500,
        detail=response.error or "Failed to send newsletter email",
    )


@app.post("/newsletter/send-bulk")
async def send_bulk_newsletter_email(
    to_emails: List[str],
    subject: str,
    content_html: str,
    sendgrid_svc: SendGridIntegration = Depends(get_sendgrid_integration),
):
    """Send bulk newsletter emails."""
    response = await sendgrid_svc.send_bulk_email(to_emails, subject, content_html)
    if response.success:
        return {"status": "sent", "recipient_count": len(to_emails)}
    raise HTTPException(
        status_code=response.status_code or 500,
        detail=response.error or "Failed to send bulk newsletter emails",
    )


@app.post("/newsletter/weekly-digest")
async def dispatch_weekly_digest(
    recipient_emails: List[str],
    db: AsyncSession = Depends(get_db),
    newsletter_svc: NewsletterService = Depends(get_newsletter_service),
):
    """Generate and dispatch the weekly content digest."""
    success = await newsletter_svc.send_weekly_newsletter(db, recipient_emails)
    if success:
        return {"status": "dispatched", "recipient_count": len(recipient_emails)}
    return {"status": "skipped", "reason": "No content found or SendGrid error"}


# Discord Signal Endpoints
@app.post("/discord/dispatch-signals")
async def dispatch_discord_signals(
    channel_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    signal_svc: StrategySignalService = Depends(get_strategy_signal_service),
):
    """Identify and dispatch high-signal content to Discord."""
    # Use environment variable for default channel if not provided
    target_channel = channel_id or os.getenv("DISCORD_STRATEGY_CHANNEL_ID")
    if not target_channel:
        raise HTTPException(
            status_code=400,
            detail="Discord channel ID must be provided or configured via DISCORD_STRATEGY_CHANNEL_ID",
        )

    count = await signal_svc.dispatch_signals(db, channel_id=target_channel)
    return {"status": "completed", "dispatched_count": count}

def get_search_service() -> SearchService:
    """Dependency to get Search service."""
    if search_service is None:
        raise HTTPException(
            status_code=500, detail="Search service not initialized"
        )
    return search_service


@app.post("/search", response_model=SearchResponse)
async def search_content(
    search_query: SearchQuery,
    search_svc: SearchService = Depends(get_search_service),
):
    """Search content items with multi-criteria filtering."""
    return await search_svc.search(search_query)


@app.get("/search", response_model=SearchResponse)
async def search_content_get(
    q: str = Query(..., min_length=1, description="Search query"),
    content_type: Optional[List[str]] = Query(None, description="Content types to filter by"),
    source_id: Optional[List[str]] = Query(None, description="Source IDs to filter by"),
    tags: Optional[List[str]] = Query(None, description="Tags to filter by"),
    author: Optional[str] = Query(None, description="Author name to filter by"),
    date_from: Optional[str] = Query(None, description="Start date (ISO format)"),
    date_to: Optional[str] = Query(None, description="End date (ISO format)"),
    sort_order: SearchSortOrder = Query(SearchSortOrder.relevance, description="Sort order"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Results per page"),
    search_svc: SearchService = Depends(get_search_service),
):
    """Search content items with GET parameters."""
    filters = SearchFilters(
        content_type=content_type,
        source_id=source_id,
        tags=tags,
        author=author,
        date_from=date_from,
        date_to=date_to
    )
    
    search_query = SearchQuery(
        q=q,
        filters=filters if any([content_type, source_id, tags, author, date_from, date_to]) else None,
        sort_order=sort_order,
        page=page,
        per_page=per_page
    )
    
    return await search_svc.search(search_query)

# Management endpoints for search indexing
@app.post("/search/index/bulk")
async def bulk_index_all_content(
    background_tasks: BackgroundTasks,
    search_svc: SearchService = Depends(get_search_service),
):
    """Trigger bulk indexing of all content items."""
    from app.workers.tasks import bulk_index_content
    
    # Queue the bulk indexing task
    bulk_index_content.delay()
    
    return {"status": "bulk_indexing_queued", "message": "Bulk indexing task has been queued"}


@app.post("/search/index/item/{content_item_id}")
async def index_content_item_endpoint(
    content_item_id: str,
    background_tasks: BackgroundTasks,
    search_svc: SearchService = Depends(get_search_service),
):
    """Index a specific content item."""
    from app.workers.tasks import index_content_item
    
    # Queue the indexing task
    index_content_item.delay(content_item_id)
    
    return {"status": "indexing_queued", "content_item_id": content_item_id}
