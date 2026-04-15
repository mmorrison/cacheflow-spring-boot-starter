import feedparser
from datetime import datetime
from time import mktime
from typing import List, Optional
import httpx
from app.schemas.content import ContentCreate, ContentSource
from app.core.proxy import proxy_rotator


class RSSAggregator:
    def __init__(self, proxy: Optional[str] = None):
        self.proxy = proxy or proxy_rotator.get_proxy()

    async def fetch_feed(self, url: str) -> List[ContentCreate]:
        # Using httpx to fetch the feed with proxy support if needed
        async with httpx.AsyncClient(proxies=self.proxy) as client:
            try:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                feed_content = response.text
            except Exception as e:
                print(f"Error fetching RSS feed {url}: {e}")
                # Fallback to feedparser direct fetch if httpx fails
                feed_content = url

        feed = feedparser.parse(feed_content)
        content_items = []

        for entry in feed.entries:
            published_at = None
            if hasattr(entry, 'published_parsed'):
                published_at = datetime.fromtimestamp(mktime(entry.published_parsed))
            elif hasattr(entry, 'updated_parsed'):
                published_at = datetime.fromtimestamp(mktime(entry.updated_parsed))

            thumbnail_url = None
            if hasattr(entry, 'media_thumbnail'):
                thumbnail_url = entry.media_thumbnail[0]['url']
            elif hasattr(entry, 'links'):
                for link in entry.links:
                    if hasattr(link, 'type') and link.type.startswith('image/'):
                        thumbnail_url = link.href
                        break

            content_items.append(ContentCreate(
                title=entry.title,
                description=entry.summary if hasattr(entry, 'summary') else None,
                url=entry.link,
                source=ContentSource.RSS,
                external_id=entry.id if hasattr(entry, 'id') else entry.link,
                author=entry.author if hasattr(entry, 'author') else None,
                published_at=published_at,
                thumbnail_url=thumbnail_url
            ))

        return content_items
