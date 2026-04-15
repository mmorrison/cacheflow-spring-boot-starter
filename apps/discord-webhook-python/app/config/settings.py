ABOUTME: Configuration settings for Discord webhook integration
ABOUTME: Manages environment variables and application settings

from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """Application settings"""
    
    # Server settings
    server_host: str = "0.0.0.0"
    server_port: int = 8000
    debug: bool = False
    
    # Discord webhook settings
    discord_webhook_secret: str
    discord_webhook_endpoint: str = "/api/webhooks/discord"
    
    # Security settings
    webhook_signature_tolerance: int = 300  # 5 minutes in seconds
    
    # Content processing settings
    content_keywords: list[str] = [
        "submit",
        "content", 
        "article",
        "video",
        "guide"
    ]
    
    # Logging settings
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        env_prefix = "DISCORD_"

# Global settings instance
_settings: Optional[Settings] = None

def get_settings() -> Settings:
    """Get the global settings instance"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings

def reload_settings():
    """Reload settings from environment"""
    global _settings
    _settings = Settings()