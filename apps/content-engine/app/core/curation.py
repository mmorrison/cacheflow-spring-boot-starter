import os
import redis
from datetime import datetime, timezone
import math
import uuid
from typing import Dict, Any

# Redis configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

class RedisCurationService:
    @staticmethod
    def _get_key(item_id: uuid.UUID) -> str:
        return f"curation:item:{item_id}:signals"

    @classmethod
    def increment_signal(cls, item_id: uuid.UUID, signal_type: str) -> int:
        """
        Increment upvotes or downvotes in Redis using HINCRBY.
        signal_type should be "upvotes" or "downvotes"
        """
        key = cls._get_key(item_id)
        return redis_client.hincrby(key, signal_type, 1)

    @classmethod
    def get_item_signals(cls, item_id: uuid.UUID) -> Dict[str, int]:
        """
        Retrieve upvotes and downvotes from Redis.
        """
        key = cls._get_key(item_id)
        signals = redis_client.hgetall(key)
        return {
            "upvotes": int(signals.get("upvotes", 0)),
            "downvotes": int(signals.get("downvotes", 0))
        }

    @staticmethod
    def calculate_score(upvotes: int, downvotes: int, published_at: datetime) -> float:
        """
        Time-decay ranking algorithm (Hacker News style).
        Score = (P - 1) / (T + 2)^G
        where:
        P = points (upvotes - downvotes + 1 base point)
        T = time since publication in hours
        G = gravity (default 1.8)
        """
        gravity = 1.8
        # We add 1 to points to represent the initial submission point, 
        # so (P - 1) becomes just (upvotes - downvotes).
        points = upvotes - downvotes
        
        # Ensure published_at is timezone-aware
        if published_at.tzinfo is None:
            published_at = published_at.replace(tzinfo=timezone.utc)
        
        now = datetime.now(timezone.utc)
        time_diff = now - published_at
        age_hours = max(0, time_diff.total_seconds() / 3600)
        
        # HN Formula: (Points - 1) / (Age + 2)^Gravity
        # Since we use upvotes-downvotes as (Points - 1):
        score = points / math.pow(age_hours + 2, gravity)
        return score

curation_service = RedisCurationService()
