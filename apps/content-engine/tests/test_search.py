import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.search import SearchService
from app.schemas.search import SearchQuery, SearchFilters, SearchSortOrder
from app.models.content import ContentItem, Source
from app.schemas.content import ContentSource, ContentCategory
import uuid
from datetime import datetime

@pytest.fixture
def mock_es():
    return AsyncMock()

@pytest.fixture
def search_service(mock_es):
    return SearchService(mock_es)

@pytest.mark.asyncio
async def test_create_index(search_service, mock_es):
    mock_es.indices.exists.return_value = False
    await search_service.create_index()
    mock_es.indices.create.assert_called_once()

@pytest.mark.asyncio
async def test_index_content_item(search_service, mock_es):
    source = MagicMock(spec=Source)
    source.type = ContentSource.RSS
    
    item = MagicMock(spec=ContentItem)
    item.id = uuid.uuid4()
    item.title = "Test Title"
    item.description = "Test Description"
    item.url = "http://example.com"
    item.source = source
    item.source_id = uuid.uuid4()
    item.external_id = "ext123"
    item.author = "Test Author"
    item.published_at = datetime.utcnow()
    item.created_at = datetime.utcnow()
    item.tags = ["tag1", "tag2"]
    item.category = ContentCategory.STRATEGY
    item.score = 0.95
    item.curation_signals = {"upvotes": 10, "downvotes": 2}
    
    await search_service.index_content_item(item)
    mock_es.index.assert_called_once()
    args, kwargs = mock_es.index.call_args
    assert kwargs["index"] == "content_items"
    assert kwargs["id"] == str(item.id)
    assert kwargs["body"]["title"] == "Test Title"
    assert kwargs["body"]["source"] == "rss"
    assert kwargs["body"]["category"] == "strategy"

@pytest.mark.asyncio
async def test_search(search_service, mock_es):
    mock_es.search.return_value = {
        "hits": {
            "total": {"value": 1},
            "hits": [
                {
                    "_score": 1.5,
                    "_source": {
                        "id": str(uuid.uuid4()),
                        "title": "Result 1",
                        "description": "Description 1",
                        "url": "http://example.com/1",
                        "source": "youtube",
                        "external_id": "yt1",
                        "category": "news",
                        "source_id": str(uuid.uuid4()),
                        "author": "Author 1",
                        "published_at": "2026-04-14T12:00:00",
                        "tags": ["news", "update"],
                        "score": 0.8,
                        "upvotes": 5,
                        "downvotes": 0
                    },
                    "highlight": {"title": ["Result <em>1</em>"]}
                }
            ]
        }
    }
    
    query = SearchQuery(q="test")
    response = await search_service.search(query)
    
    assert response.total == 1
    assert len(response.results) == 1
    assert response.results[0].title == "Result 1"
    assert response.results[0].source == ContentSource.YOUTUBE
    assert response.results[0].category == ContentCategory.NEWS
    assert response.items[0].title == "Result 1" # Test alias compatibility
    assert response.results[0].es_score == 1.5
