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
from app.core.curation import redis_client, curation_service
from app.core.integrations import IntegrationService, SendGridIntegration
from app.core.newsletter import NewsletterService
from sqlalchemy import select, update, func


@celery_app.task(name="app.workers.tasks.flush_curation_signals")
def flush_curation_signals():
    """
    Periodically flushes curation signal increments from Redis to PostgreSQL.
    Uses an atomic Lua script to fetch and clear increments.
    Optimized with bulk database updates.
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
        # 1. Collect all signal increments from Redis
        pending_updates = {}
        keys_count = 0
        
        for key in redis_client.scan_iter("curation:item:*:signals"):
            keys_count += 1
            parts = key.split(":")
            if len(parts) < 3:
                continue
            item_id = parts[2]

            raw_data = lua_fetch_and_clear(keys=[key])
            if not raw_data:
                continue
            
            signals = {raw_data[i]: raw_data[i+1] for i in range(0, len(raw_data), 2)}
            upvote_inc = int(signals.get("upvotes", 0))
            downvote_inc = int(signals.get("downvotes", 0))

            if upvote_inc != 0 or downvote_inc != 0:
                pending_updates[item_id] = (upvote_inc, downvote_inc)

        if not pending_updates:
            return

        # 2. Fetch all affected ContentItem objects in one go
        item_ids = list(pending_updates.keys())
        stmt = select(ContentItem).where(ContentItem.id.in_(item_ids))
        items = db.execute(stmt).scalars().all()
        
        # 3. Prepare bulk update data
        update_mappings = []
        for item in items:
            upvote_inc, downvote_inc = pending_updates[str(item.id)]
            current_signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
            total_upvotes = current_signals.get("upvotes", 0) + upvote_inc
            total_downvotes = current_signals.get("downvotes", 0) + downvote_inc
            
            new_signals = {"upvotes": total_upvotes, "downvotes": total_downvotes}
            new_score = curation_service.calculate_score(
                total_upvotes, total_downvotes, item.published_at or item.created_at
            )
            
            update_mappings.append({
                "id": item.id,
                "curation_signals": new_signals,
                "score": new_score
            })

        # 4. Perform bulk update
        if update_mappings:
            db.bulk_update_mappings(ContentItem, update_mappings)
            db.commit()
            print(f"Bulk flushed curation signals for {len(update_mappings)} items (processed {keys_count} Redis keys).")
            
    except Exception as e:
        print(f"Error flushing curation signals: {e}")
        db.rollback()
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.recalculate_all_scores")
def recalculate_all_scores():
    """
    Periodically recalculates the ranking score for all content items to account for time decay.
    """
    db = SessionLocal()
    try:
        # Fetch all items that might still be relevant for ranking (e.g., last 30 days)
        # For simplicity, we'll recalculate all items for now, but in prod we'd limit this.
        stmt = select(ContentItem)
        items = db.execute(stmt).scalars().all()
        
        updated_count = 0
        for item in items:
            signals = item.curation_signals or {"upvotes": 0, "downvotes": 0}
            new_score = curation_service.calculate_score(
                signals.get("upvotes", 0),
                signals.get("downvotes", 0),
                item.published_at or item.created_at
            )
            
            # Only update if there's a significant change to reduce DB noise
            if abs(item.score - new_score) > 0.0001:
                item.score = new_score
                db.add(item)
                updated_count += 1
        
        db.commit()
        print(f"Recalculated scores for {len(items)} items. Updated {updated_count} items.")
    except Exception as e:
        print(f"Error recalculating scores: {e}")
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
        source.next_scrape_at = datetime.utcnow() + source.frequency + timedelta(minutes=jitter)
        
        db.commit()
        print(f"Finished scraping {source.name}. Found {len(items)} items, saved {new_items_count} new items.")
        
    except Exception as e:
        print(f"Error scraping source {source_id}: {e}")
        db.rollback()
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.post_discord_strategy_signals")
def post_discord_strategy_signals():
    """
    Fetches top-ranked content and posts formatted strategy signals to configured Discord channels.
    Uses StrategySignalService to track already sent items and avoid duplicates.
    """
    async def _run():
        import os
        from app.db.session import engine
        from sqlalchemy.ext.asyncio import AsyncSession
        from app.core.cache_config import create_cache_service
        from app.core.integrations import IntegrationService, DiscordIntegration
        from app.core.discord_signals import StrategySignalService
        
        channel_id = os.getenv("DISCORD_STRATEGY_CHANNEL_ID")
        if not channel_id:
            print("DISCORD_STRATEGY_CHANNEL_ID not configured, skipping Discord signal.")
            return

        cache_svc = await create_cache_service()
        integration_svc = IntegrationService(cache_svc)
        discord_svc = DiscordIntegration(integration_svc)
        signal_svc = StrategySignalService(discord_svc, cache_svc.redis_client)
        
        try:
            async with AsyncSession(engine) as session:
                count = await signal_svc.dispatch_signals(session, channel_id=channel_id)
                if count > 0:
                    print(f"Successfully dispatched {count} new strategy signals to Discord.")
                else:
                    print("No new high-signal content found to post.")
                    
        finally:
            await integration_svc.close()
            if hasattr(cache_svc, "redis_client") and cache_svc.redis_client:
                await cache_svc.redis_client.close()

    asyncio.run(_run())


# Legacy tasks for backward compatibility if needed, but they should now just trigger orchestration
@celery_app.task(name="app.workers.tasks.scrape_all_rss_feeds")
def scrape_all_rss_feeds():
    orchestrate_scraping.delay()


@celery_app.task(name="app.workers.tasks.scrape_all_youtube_channels")
def scrape_all_youtube_channels():
    orchestrate_scraping.delay()


@celery_app.task(name="app.workers.tasks.dispatch_weekly_newsletter_task")
def dispatch_weekly_newsletter_task(recipient_emails: List[str]):
    """
    Task to generate and dispatch the weekly newsletter digest.
    """
    async def _run():
        db = SessionLocal()
        try:
            # Initialize necessary services manually since they are usually tied to FastAPI's app lifecycle
            # We mock the cache service with None because we don't need it for the newsletter generation
            integration_svc = IntegrationService(cache_service=None)
            sendgrid_svc = SendGridIntegration(integration_svc)
            newsletter_svc = NewsletterService(sendgrid_svc)
            
            # Using SessionLocal instead of AsyncSession for simplicity in background tasks
            # but we need to ensure compatibility with NewsletterService
            # Actually, NewsletterService expects AsyncSession.
            # We'll need to wrap it correctly if we want to use AsyncSession in Celery.
            # For now, let's assume we can get an AsyncSession or adapt NewsletterService.
            # Let's check how main.py gets it: db: AsyncSession = Depends(get_db)
            # SessionLocal in tasks.py is synchronous.
            
            # Let's adapt NewsletterService or the task to handle both if possible.
            # But NewsletterService is already using 'await' everywhere.
            
            from app.db.session import engine
            from sqlalchemy.ext.asyncio import AsyncSession
            
            async with AsyncSession(engine) as session:
                success = await newsletter_svc.send_weekly_newsletter(session, recipient_emails)
                print(f"Weekly newsletter dispatch {'succeeded' if success else 'skipped'}")
                
            await integration_svc.close()
        finally:
            db.close()

    asyncio.run(_run())

from app.services.search import SearchService
from app.config.elasticsearch import elasticsearch_config
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


@celery_app.task(name="app.workers.tasks.bulk_index_content")
def bulk_index_content():
    """
    Bulk index all existing content items into Elasticsearch.
    """
    import asyncio
    from app.db.session import AsyncSessionLocal
    from sqlalchemy.orm import selectinload
    
    async def _run():
        async with AsyncSessionLocal() as db:
            # Get all content items with source loaded
            result = await db.execute(
                select(ContentItem).options(selectinload(ContentItem.source))
            )
            content_items = result.scalars().all()
            
            if not content_items:
                print("No content items to index")
                return
            
            # Initialize Elasticsearch client
            es_client = await elasticsearch_config.get_client()
            search_service = SearchService(es_client)
            
            # Create index if it doesn't exist
            await search_service.create_index()
            
            # Bulk index content items
            await search_service.bulk_index_content_items(content_items)
            
            print(f"Successfully indexed {len(content_items)} content items")
            
            # Clean up
            await es_client.close()
    
    return asyncio.run(_run())


@celery_app.task(name="app.workers.tasks.index_content_item")
def index_content_item(content_item_id: str):
    """
    Index a single content item into Elasticsearch.
    """
    import asyncio
    from app.db.session import AsyncSessionLocal
    from sqlalchemy.orm import selectinload
    
    async def _run():
        async with AsyncSessionLocal() as db:
            # Get content item with source loaded
            result = await db.execute(
                select(ContentItem)
                .options(selectinload(ContentItem.source))
                .where(ContentItem.id == content_item_id)
            )
            content_item = result.scalars().first()
            
            if not content_item:
                print(f"Content item {content_item_id} not found")
                return
            
            # Initialize Elasticsearch client
            es_client = await elasticsearch_config.get_client()
            search_service = SearchService(es_client)
            
            # Index content item
            await search_service.index_content_item(content_item)
            
            print(f"Successfully indexed content item {content_item_id}")
            
            # Clean up
            await es_client.close()
    
    return asyncio.run(_run())


@celery_app.task(name="app.workers.tasks.delete_content_item_from_index")
def delete_content_item_from_index(content_item_id: str):
    """
    Delete a content item from Elasticsearch index.
    """
    import asyncio
    
    async def _run():
        # Initialize Elasticsearch client
        es_client = await elasticsearch_config.get_client()
        search_service = SearchService(es_client)
        
        # Delete content item
        await search_service.delete_content_item(content_item_id)
        
        print(f"Successfully deleted content item {content_item_id} from index")
        
        # Clean up
        await es_client.close()
    
    return asyncio.run(_run())
