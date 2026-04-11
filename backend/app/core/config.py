# ABOUTME: Application configuration settings

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional
import os


class Settings(BaseSettings):
    # Application settings
    DEBUG: bool = True
    APP_NAME: str = "RiftBound Content API"
    VERSION: str = "1.0.0"

    # Database settings
    DATABASE_URL: str = "postgresql://user:password@localhost/riftbound_db"

    # Redis settings
    REDIS_URL: str = "redis://localhost:6379"

    # Security settings
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # CORS settings
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]

    # Kratos settings
    KRATOS_ADMIN_URL: str = "http://localhost:4434"
    KRATOS_PUBLIC_URL: str = "http://localhost:4433"

    # Discord webhook settings
    DISCORD_WEBHOOK_URL: Optional[str] = None
    DISCORD_PUBLIC_KEY: Optional[str] = None
    DISCORD_APPLICATION_ID: Optional[str] = None
    DISCORD_NOTIFY_ON_SUBMISSION: bool = True
    DISCORD_NOTIFY_ON_APPROVAL: bool = True
    DISCORD_NOTIFY_ON_REJECTION: bool = True

    # Elasticsearch settings
    ELASTICSEARCH_HOST: str = "localhost"
    ELASTICSEARCH_PORT: int = 9200
    ELASTICSCARCH_INDEX_PREFIX: str = "riftbound"
    ELASTICSEARCH_TIMEOUT: int = 30
    ELASTICSEARCH_MAX_RETRIES: int = 3

    # Content validation settings
    MAX_CONTENT_LENGTH: int = 10000  # Maximum characters for content descriptions
    ALLOWED_DOMAINS: List[str] = [
        "youtube.com",
        "youtu.be",
        "twitch.tv",
        "twitter.com",
        "x.com",
        "discord.com",
        "reddit.com",
        "blogspot.com",
        "medium.com",
        "substack.com",
    ]

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)


settings = Settings()
