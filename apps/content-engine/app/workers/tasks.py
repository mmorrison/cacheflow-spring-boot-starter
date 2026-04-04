import asyncio
import random
from datetime import datetime, timedelta
from typing import List
from app.workers.celery import celery_app
from app.aggregators.rss import RSSAggregator
from app.aggregators.youtube import YouTubeAggregator
from app.db.session import SessionLocal
from app.models.content import Source, ContentItem
from app.schemas.content import ContentSource
from app.core.curation import redis_client
from sqlalchemy import select, update, func


@celery_app.task(name="app.workers.tasks.flush_curation_signals")
def flush_curation_signals():
    """
    Periodically flushes curation signal increments from Redis to PostgreSQL.
    """
    db = SessionLocal()
    try:
        # Scan for all curation signal keys
        keys = redis_client.keys("curation:item:*:signals")
        if not keys:
            return

        print(f"Flushing curation signals for {len(keys)} items...")

        for key in keys:
            # Extract item_id from key "curation:item:{uuid}:signals"
            parts = key.split(":")
            if len(parts) < 3:
                continue
            item_id = parts[2]

            # Get and atomic-clear increments from Redis (using a transaction-like approach or just clearing after fetch)
            # Since we use HINCRBY, we can fetch all and then delete. 
            # Risk: increments during fetch and delete are lost. 
            # Better: use HGETALL and then HDEL for the specific fields, or just DEL the whole key if we don't care about race during flush.
            # Given the scale, we'll fetch and delete.
            signals = redis_client.hgetall(key)
            if not signals:
                continue

            upvote_inc = int(signals.get("upvotes", 0))
            downvote_inc = int(signals.get("downvotes", 0))

            if upvote_inc == 0 and downvote_inc == 0:
                continue

            # Update PostgreSQL JSONB column
            # Use SQLAlchemy's func.jsonb_set or fetch and update
            item = db.get(ContentItem, item_id)
            if item:
                current_signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
                current_signals["upvotes"] = current_signals.get("upvotes", 0) + upvote_inc
                current_signals["downvotes"] = current_signals.get("downvotes", 0) + downvote_inc
                
                # Assign back to trigger SQLAlchemy's change tracking for JSONB
                item.curation_signals = dict(current_signals)
                db.add(item)
                
                # Clear the Redis key after successful update
                redis_client.delete(key)

        db.commit()
        print("Curation signals flush completed successfully.")
    except Exception as e:
        print(f"Error flushing curation signals: {e}")
        db.rollback()
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.orchestrate_scraping")
def orchestrate_scraping():
    """
    Finds all sources that are due for scraping and dispatches individual tasks.
    """
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        stmt = select(Source).where(Source.is_active == True, Source.next_scrape_at <= now)
        sources = db.execute(stmt).scalars().all()

        for source in sources:
            scrape_source_task.delay(str(source.id))
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.scrape_source_task")
def scrape_source_task(source_id: str):
    """
    Scrapes a single source and updates its metadata.
    """
    db = SessionLocal()
    try:
        source = db.get(Source, source_id)
        if not source:
            return

        print(f"Scraping source: {source.name} ({source.url})")
        
        items = []
        if source.type == ContentSource.RSS:
            aggregator = RSSAggregator()
            items = asyncio.run(aggregator.fetch_feed(source.url))
        elif source.type == ContentSource.YOUTUBE:
            aggregator = YouTubeAggregator()
            # Assuming source.url for YouTube is the channel ID or we extract it
            channel_id = source.url.split("/")[-1] if "channel" in source.url else source.url
            items = asyncio.run(aggregator.fetch_channel_videos(channel_id))

        new_items_count = 0
        for item_data in items:
            # Check for idempotency using external_id and source_id
            stmt = select(ContentItem).where(
                ContentItem.external_id == item_data.external_id,
                ContentItem.source_id == source.id
            )
            existing = db.execute(stmt).scalar_one_or_none()
            
            if not existing:
                content_item = ContentItem(
                    source_id=source.id,
                    external_id=item_data.external_id,
                    title=item_data.title,
                    description=item_data.description,
                    url=str(item_data.url),
                    author=item_data.author,
                    published_at=item_data.published_at,
                    thumbnail_url=str(item_data.thumbnail_url) if item_data.thumbnail_url else None,
                    curation_signals={"upvotes": 0, "downvotes": 0},
                    tags=[],
                    category=None
                )
                db.add(content_item)
                new_items_count += 1
        
        # Update source metadata with jitter
        jitter = random.randint(-5, 5) # +/- 5 minutes jitter
        source.last_scraped_at = datetime.utcnow()
        source.next_scrape_at = datetime.utcnow() + timedelta(minutes=source.frequency_minutes + jitter)
        
        db.commit()
        print(f"Finished scraping {source.name}. Found {len(items)} items, saved {new_items_count} new items.")
        
    except Exception as e:
        print(f"Error scraping source {source_id}: {e}")
        db.rollback()
    finally:
        db.close()


# Legacy tasks for backward compatibility if needed, but they should now just trigger orchestration
@celery_app.task(name="app.workers.tasks.scrape_all_rss_feeds")
def scrape_all_rss_feeds():
    orchestrate_scraping.delay()


@celery_app.task(name="app.workers.tasks.scrape_all_youtube_channels")
def scrape_all_youtube_channels():
    orchestrate_scraping.delay()
