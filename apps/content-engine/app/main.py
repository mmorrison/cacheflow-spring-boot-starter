from fastapi import FastAPI, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional, Dict, Any
import uuid

from app.workers.tasks import orchestrate_scraping
from app.db.session import get_db, engine, Base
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

app = FastAPI(title="RiftBound Content Aggregation Engine")

# Global services
cache_service: Optional[CacheFlowService] = None
content_service: Optional[ContentService] = None
source_service: Optional[SourceService] = None
analytics_service: Optional[AnalyticsService] = None


@app.on_event("startup")
async def startup():
    global cache_service, content_service, source_service, analytics_service

    # Create tables if they don't exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Initialize services
    cache_service = await create_cache_service()
    content_service = ContentService(cache_service)
    source_service = SourceService(cache_service)
    analytics_service = AnalyticsService(cache_service)
    print("All services initialized successfully")


@app.on_event("shutdown")
async def shutdown():
    global cache_service
    if cache_service:
        # Clean up Redis connection if exists
        if hasattr(cache_service, "redis_client") and cache_service.redis_client:
            await cache_service.redis_client.close()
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
    cache.put(key, value, ttl, tag_set)
    return {"status": "cached", "key": key, "ttl": ttl}


@app.get("/cache/{key}")
async def cache_get(key: str, cache: CacheFlowService = Depends(get_cache)):
    """Retrieve a value from the cache."""
    value = cache.get(key)
    if value is None:
        raise HTTPException(status_code=404, detail="Cache key not found")
    return {"key": key, "value": value}


@app.delete("/cache/{key}")
async def cache_delete(key: str, cache: CacheFlowService = Depends(get_cache)):
    """Delete a specific cache key."""
    cache.evict(key)
    return {"status": "deleted", "key": key}


@app.delete("/cache")
async def cache_clear(cache: CacheFlowService = Depends(get_cache)):
    """Clear all cache entries."""
    cache.evict_all()
    return {"status": "cleared"}


@app.delete("/cache/by-tags/{tags}")
async def cache_evict_by_tags(tags: str, cache: CacheFlowService = Depends(get_cache)):
    """Evict cache entries by tags."""
    tag_list = tags.split(",")
    cache.evict_by_tags(*tag_list)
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
