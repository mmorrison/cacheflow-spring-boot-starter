import uuid
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict
from pydantic import BaseModel, HttpUrl, Field, ConfigDict


class ContentSource(str, Enum):
    RSS = "rss"
    YOUTUBE = "youtube"


class ContentBase(BaseModel):
    title: str
    description: Optional[str] = None
    url: HttpUrl
    source: ContentSource
    external_id: str
    author: Optional[str] = None
    published_at: Optional[datetime] = None
    thumbnail_url: Optional[HttpUrl] = None


class ContentCreate(ContentBase):
    pass


class ContentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    url: Optional[HttpUrl] = None
    author: Optional[str] = None
    thumbnail_url: Optional[HttpUrl] = None


class ContentResponse(ContentBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    curation_signals: Dict[str, int] = Field(default_factory=lambda: {"upvotes": 0, "downvotes": 0})
    score: Optional[float] = 0.0
    category: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class SourceBase(BaseModel):
    type: ContentSource
    url: str
    name: str
    is_active: bool = True
    frequency_minutes: int = 60


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    type: Optional[ContentSource] = None
    url: Optional[str] = None
    name: Optional[str] = None
    is_active: Optional[bool] = None
    frequency_minutes: Optional[int] = None


class SourceResponse(SourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    last_scraped_at: Optional[datetime] = None
    next_scrape_at: datetime
