import feedparser
from datetime import datetime
from time import mktime
from typing import List, Optional
import re
import httpx
from app.schemas.content import ContentCreate, ContentSource
from app.core.proxy import proxy_rotator


class YouTubeAggregator:
    def __init__(self, proxy: Optional[str] = None):
        self.rss_base_url = "https://www.youtube.com/feeds/videos.xml?channel_id="
        self.proxy = proxy or proxy_rotator.get_proxy()

    async def fetch_channel_videos(self, channel_id: str) -> List[ContentCreate]:
        url = f"{self.rss_base_url}{channel_id}"
        async with httpx.AsyncClient(proxies=self.proxy) as client:
            try:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                feed_content = response.text
            except Exception as e:
                print(f"Error fetching YouTube feed {url}: {e}")
                feed_content = url

        feed = feedparser.parse(feed_content)
        content_items = []

        for entry in feed.entries:
            published_at = None
            if hasattr(entry, 'published_parsed'):
                published_at = datetime.fromtimestamp(mktime(entry.published_parsed))

            thumbnail_url = None
            if hasattr(entry, 'media_thumbnail'):
                thumbnail_url = entry.media_thumbnail[0]['url']

            content_items.append(ContentCreate(
                title=entry.title,
                description=entry.summary if hasattr(entry, 'summary') else None,
                url=entry.link,
                source=ContentSource.YOUTUBE,
                external_id=entry.yt_videoid,
                author=entry.author if hasattr(entry, 'author') else None,
                published_at=published_at,
                thumbnail_url=thumbnail_url
            ))

        return content_items

    async def get_channel_id_from_url(self, url: str) -> Optional[str]:
        match = re.search(r"youtube\.com/channel/([^/?#]+)", url)
        if match:
            return match.group(1)
        return None
