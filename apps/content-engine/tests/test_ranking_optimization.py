import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from datetime import datetime, timezone, timedelta
from app.workers.tasks import flush_curation_signals, recalculate_all_scores
from app.models.content import ContentItem
from app.schemas.content import ContentSource
import uuid


@pytest.fixture
def mock_db():
    with patch("app.workers.tasks.SessionLocal") as mock_session_local:
        db = MagicMock()
        mock_session_local.return_value = db
        yield db


@pytest.fixture
def mock_redis():
    with patch("app.workers.tasks.redis_client") as mock_redis_client:
        yield mock_redis_client


def test_flush_curation_signals_updates_score(mock_db, mock_redis):
    # Setup mock Redis signals
    item_id = str(uuid.uuid4())
    key = f"curation:item:{item_id}:signals"
    mock_redis.scan_iter.return_value = [key]

    # Lua script return: ["upvotes", "5", "downvotes", "2"]
    mock_lua_script = MagicMock()
    mock_lua_script.return_value = ["upvotes", "5", "downvotes", "2"]
    mock_redis.register_script.return_value = mock_lua_script

    # Setup mock DB item
    mock_item = MagicMock(spec=ContentItem)
    mock_item.id = uuid.UUID(item_id)
    mock_item.curation_signals = {"upvotes": 10, "downvotes": 5}
    mock_item.published_at = datetime.now(timezone.utc) - timedelta(hours=1)
    mock_item.score = 0.0

    # Mock db.execute(stmt).scalars().all()
    mock_db.execute.return_value.scalars.return_value.all.return_value = [mock_item]

    # Run the task
    flush_curation_signals()

    # Verify bulk update mappings
    mock_db.bulk_update_mappings.assert_called_once()
    args, _ = mock_db.bulk_update_mappings.call_args
    assert args[0] == ContentItem
    mappings = args[1]
    assert len(mappings) == 1
    assert mappings[0]["id"] == mock_item.id
    assert mappings[0]["curation_signals"]["upvotes"] == 15
    assert mappings[0]["curation_signals"]["downvotes"] == 7
    assert mappings[0]["score"] > 0.0

    mock_db.commit.assert_called_once()


def test_recalculate_all_scores(mock_db):
    # Setup mock DB items
    item1 = MagicMock(spec=ContentItem)
    item1.curation_signals = {"upvotes": 100, "downvotes": 0}
    item1.published_at = datetime.now(timezone.utc) - timedelta(hours=1)
    item1.score = 0.0

    item2 = MagicMock(spec=ContentItem)
    item2.curation_signals = {"upvotes": 10, "downvotes": 0}
    item2.published_at = datetime.now(timezone.utc) - timedelta(hours=10)
    item2.score = 5.0  # Stale score

    mock_db.execute.return_value.scalars.return_value.all.return_value = [item1, item2]

    # Run the task
    recalculate_all_scores()

    # Verify scores updated
    assert item1.score > 0.0
    assert item2.score < 5.0  # Score should have decayed
    assert item1.score > item2.score

    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_get_content_items_sorting():
    from app.core.services import ContentService
    from app.schemas.content import ContentResponse

    mock_cache = MagicMock()
    mock_cache.get.return_value = None

    content_svc = ContentService(mock_cache)

    # Mock DB session
    mock_session = AsyncMock()

    # Setup items returned by DB (already sorted by score in query)
    item1 = MagicMock(spec=ContentItem)
    item1.id = uuid.uuid4()
    item1.title = "High Score"
    item1.description = "Test Description 1"
    item1.url = "https://example.com/1"
    item1.score = 100.0
    item1.curation_signals = {"upvotes": 100, "downvotes": 0}
    item1.published_at = datetime.now(timezone.utc)
    item1.source = MagicMock()
    item1.source.type = ContentSource.RSS
    item1.external_id = "1"
    item1.author = "A"
    item1.thumbnail_url = "https://example.com/thumb1.jpg"
    item1.category = "strategy"
    item1.tags = ["tag1"]

    item2 = MagicMock(spec=ContentItem)
    item2.id = uuid.uuid4()
    item2.title = "Low Score"
    item2.description = "Test Description 2"
    item2.url = "https://example.com/2"
    item2.score = 10.0
    item2.curation_signals = {"upvotes": 10, "downvotes": 0}
    item2.published_at = datetime.now(timezone.utc)
    item2.source = MagicMock()
    item2.source.type = ContentSource.RSS
    item2.external_id = "2"
    item2.author = "B"
    item2.thumbnail_url = "https://example.com/thumb2.jpg"
    item2.category = "news"
    item2.tags = ["tag2"]

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [item1, item2]
    mock_session.execute.return_value = mock_result

    # Mock curation service (no live Redis signals)
    with patch("app.core.services.curation_service") as mock_curation:
        mock_curation.get_item_signals.return_value = {"upvotes": 0, "downvotes": 0}
        mock_curation.calculate_score.side_effect = lambda u, d, t: float(
            u - d
        )  # Simple score for test

        # Run service method
        results = await content_svc.get_content_items(mock_session, use_cache=False)

        # Verify results
        assert len(results) == 2
        assert results[0].title == "High Score"
        assert results[1].title == "Low Score"
        assert results[0].score == 100.0
        assert results[1].score == 10.0
