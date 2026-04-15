import pytest
from app.aggregators.rss import RSSAggregator
from app.aggregators.youtube import YouTubeAggregator
from app.schemas.content import ContentSource

@pytest.mark.asyncio
async def test_rss_aggregator_scaffolding():
    # This is a scaffolding test to ensure the aggregator can be instantiated
    aggregator = RSSAggregator()
    assert aggregator is not None

@pytest.mark.asyncio
async def test_youtube_aggregator_scaffolding():
    # This is a scaffolding test to ensure the aggregator can be instantiated
    aggregator = YouTubeAggregator()
    assert aggregator is not None
    assert aggregator.rss_base_url.startswith("https://www.youtube.com")

@pytest.mark.asyncio
async def test_youtube_channel_id_extraction():
    aggregator = YouTubeAggregator()
    url = "https://www.youtube.com/channel/UC-2Y8L_S1S_S-S_S_S_S_S_S"
    channel_id = await aggregator.get_channel_id_from_url(url)
    assert channel_id == "UC-2Y8L_S1S_S-S_S_S_S_S_S"
