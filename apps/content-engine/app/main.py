from fastapi import FastAPI, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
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

app = FastAPI(title="RiftBound Content Aggregation Engine")

# Global cache service instance
cache_service: Optional[CacheFlowService] = None


@app.on_event("startup")
async def startup():
    global cache_service

    # Create tables if they don't exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Initialize cache service
    cache_service = await create_cache_service()
    print("CacheFlow service initialized")


@app.on_event("shutdown")
async def shutdown():
    global cache_service
    if cache_service:
        # Clean up Redis connection if exists
        if hasattr(cache_service, "redis_client") and cache_service.redis_client:
            await cache_service.redis_client.close()
        print("CacheFlow service shutdown complete")


def get_cache() -> CacheFlowService:
    """Dependency to get cache service."""
    if cache_service is None:
        raise HTTPException(status_code=500, detail="Cache service not initialized")
    return cache_service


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
    cache: CacheFlowService = Depends(get_cache),
):
    # Create cache key for this request
    cache_key = f"content:list:{skip}:{limit}"

    if use_cache:
        # Try to get from cache first
        cached_result = cache.get(cache_key)
        if cached_result is not None:
            return cached_result

    # Fetch content items
    result = await db.execute(select(ContentItem).offset(skip).limit(limit))
    items = result.scalars().all()

    # Apply ranking score using Redis signals + DB signals
    for item in items:
        # Get live signals from Redis (increments since last flush)
        redis_signals = curation_service.get_item_signals(item.id)

        # Combine with persisted signals
        db_signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
        total_upvotes = db_signals.get("upvotes", 0) + redis_signals.get("upvotes", 0)
        total_downvotes = db_signals.get("downvotes", 0) + redis_signals.get(
            "downvotes", 0
        )

        # Update ephemeral item state for response
        item.curation_signals = {"upvotes": total_upvotes, "downvotes": total_downvotes}
        # Calculate score (ephemeral)
        item.score = curation_service.calculate_score(
            total_upvotes, total_downvotes, item.published_at or item.created_at
        )

    # Sort by score descending
    items.sort(key=lambda x: getattr(x, "score", 0), reverse=True)

    # Cache the result if caching is enabled
    if use_cache:
        cache.put(cache_key, items, ttl=300, tags={"content", "list"})  # 5 minute TTL

    return items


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
