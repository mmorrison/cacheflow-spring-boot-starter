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
    Uses an atomic Lua script to fetch and clear increments to avoid race conditions.
    """
    db = SessionLocal()
    # Lua script to atomically fetch HGETALL and then DEL the key
    get_and_del_script = """
    local data = redis.call('HGETALL', KEYS[1])
    if #data > 0 then
        redis.call('DEL', KEYS[1])
        return data
    else
        return nil
    end
    """
    lua_fetch_and_clear = redis_client.register_script(get_and_del_script)
    
    try:
        # Use scan_iter for scalability instead of keys()
        keys_count = 0
        flushed_count = 0
        
        for key in redis_client.scan_iter("curation:item:*:signals"):
            keys_count += 1
            # Extract item_id from key "curation:item:{uuid}:signals"
            parts = key.split(":")
            if len(parts) < 3:
                continue
            item_id = parts[2]

            # Atomic fetch and clear
            # Lua returns HGETALL as a list of [field, value, field, value, ...]
            raw_data = lua_fetch_and_clear(keys=[key])
            if not raw_data:
                continue
            
            # Convert list to dict
            signals = {raw_data[i]: raw_data[i+1] for i in range(0, len(raw_data), 2)}

            upvote_inc = int(signals.get("upvotes", 0))
            downvote_inc = int(signals.get("downvotes", 0))

            if upvote_inc == 0 and downvote_inc == 0:
                continue

            # Update PostgreSQL JSONB column
            item = db.get(ContentItem, item_id)
            if item:
                current_signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
                current_signals["upvotes"] = current_signals.get("upvotes", 0) + upvote_inc
                current_signals["downvotes"] = current_signals.get("downvotes", 0) + downvote_inc
                
                # Assign back to trigger SQLAlchemy's change tracking for JSONB
                item.curation_signals = dict(current_signals)
                db.add(item)
                flushed_count += 1

        db.commit()
        if keys_count > 0:
            print(f"Curation signals flush completed. Processed {keys_count} keys, updated {flushed_count} items.")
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
