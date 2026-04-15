import os
from celery import Celery
from celery.schedules import crontab
from dotenv import load_dotenv

load_dotenv()

# Redis configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "content-engine",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.workers.tasks"]
)

# Optional configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# Periodic tasks
celery_app.conf.beat_schedule = {
    "scrape-rss-feeds-every-hour": {
        "task": "app.workers.tasks.scrape_all_rss_feeds",
        "schedule": crontab(minute=0, hour="*"),
    },
    "scrape-youtube-channels-every-hour": {
        "task": "app.workers.tasks.scrape_all_youtube_channels",
        "schedule": crontab(minute=30, hour="*"),
    },
    "flush-curation-signals-every-5-minutes": {
        "task": "app.workers.tasks.flush_curation_signals",
        "schedule": crontab(minute="*/5"),
    },
    "post-discord-strategy-signals-every-6-hours": {
        "task": "app.workers.tasks.post_discord_strategy_signals",
        "schedule": crontab(minute=0, hour="*/6"),
    },
}
