import pytest
from datetime import datetime, timedelta, timezone
from app.core.curation import curation_service
from app.models.content import ContentItem
import uuid


def test_calculate_score_decay():
    now = datetime.now(timezone.utc)

    # Item 1: 10 upvotes, 0 downvotes, published 1 hour ago
    score1 = curation_service.calculate_score(10, 0, now - timedelta(hours=1))

    # Item 2: 10 upvotes, 0 downvotes, published 10 hours ago
    score2 = curation_service.calculate_score(10, 0, now - timedelta(hours=10))

    assert score1 > score2
    print(f"Score 1 (1h ago): {score1}")
    print(f"Score 2 (10h ago): {score2}")


def test_calculate_score_points():
    now = datetime.now(timezone.utc)

    # Item 1: 100 upvotes, published 5 hours ago
    score1 = curation_service.calculate_score(100, 0, now - timedelta(hours=5))

    # Item 2: 10 upvotes, published 5 hours ago
    score2 = curation_service.calculate_score(10, 0, now - timedelta(hours=5))

    assert score1 > score2


from unittest.mock import MagicMock, patch


def test_calculate_score_hn_logic():
    now = datetime.now(timezone.utc)

    # Item with 0 upvotes should have 0 score
    score0 = curation_service.calculate_score(0, 0, now - timedelta(hours=1))
    assert score0 == 0

    # Item with 10 upvotes, 1 hour old
    # Points = 10, Age = 1
    # Score = 10 / (1 + 2)^1.8 = 10 / 3^1.8
    score1 = curation_service.calculate_score(10, 0, now - timedelta(hours=1))
    expected = 10 / pow(3, 1.8)
    assert pytest.approx(score1) == expected


@patch("app.workers.tasks.redis_client")
@patch("app.workers.tasks.SessionLocal")
def test_flush_curation_signals_logic(mock_session_local, mock_redis):
    # Setup mock Redis
    mock_redis.scan_iter.return_value = [
        "curation:item:550e8400-e29b-41d4-a716-446655440000:signals"
    ]

    # Lua script return: [field, value, field, value]
    mock_lua_script = MagicMock()
    mock_lua_script.return_value = ["upvotes", "5", "downvotes", "2"]
    mock_redis.register_script.return_value = mock_lua_script

    # Setup mock DB
    mock_db = MagicMock()
    mock_session_local.return_value = mock_db

    mock_item = MagicMock()
    mock_item.curation_signals = {"upvotes": 10, "downvotes": 5}
    mock_item.id = uuid.UUID("550e8400-e29b-41d4-a716-446655440000")
    mock_item.published_at = datetime.now(timezone.utc) - timedelta(hours=1)
    mock_item.created_at = datetime.now(timezone.utc) - timedelta(hours=1)

    # Mock the execute().scalars().all() chain
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_item]
    mock_db.execute.return_value = mock_result

    # Run the task
    from app.workers.tasks import flush_curation_signals

    flush_curation_signals()

    # Verify bulk_update_mappings was called with correct data
    mock_db.bulk_update_mappings.assert_called_once()
    call_args = mock_db.bulk_update_mappings.call_args
    mappings = call_args[0][1]  # Second argument is the mappings list

    # Find the mapping for our item
    item_mapping = next(m for m in mappings if m["id"] == mock_item.id)
    assert item_mapping["curation_signals"]["upvotes"] == 15
    assert item_mapping["curation_signals"]["downvotes"] == 7
    mock_db.commit.assert_called_once()
