from fastapi import FastAPI, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid

from app.workers.tasks import orchestrate_scraping
from app.db.session import get_db, engine, Base
from app.models.content import Source, ContentItem
from app.schemas.content import SourceCreate, SourceResponse, SourceUpdate, ContentResponse
from app.core.curation import curation_service

app = FastAPI(title="RiftBound Content Aggregation Engine")


@app.on_event("startup")
async def startup():
    # Create tables if they don't exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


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
async def update_source(source_id: uuid.UUID, source_update: SourceUpdate, db: AsyncSession = Depends(get_db)):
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
async def list_content(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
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
        total_downvotes = db_signals.get("downvotes", 0) + redis_signals.get("downvotes", 0)
        
        # Update ephemeral item state for response
        item.curation_signals = {"upvotes": total_upvotes, "downvotes": total_downvotes}
        # Calculate score (ephemeral)
        item.score = curation_service.calculate_score(total_upvotes, total_downvotes, item.published_at or item.created_at)

    # Sort by score descending
    items.sort(key=lambda x: getattr(x, "score", 0), reverse=True)
    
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
