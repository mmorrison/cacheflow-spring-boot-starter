# ABOUTME: Pydantic models and schemas for API

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ContentType(str, Enum):
    """Types of content that can be submitted"""

    ARTICLE = "article"
    VIDEO = "video"
    PODCAST = "podcast"
    STREAM = "stream"
    GUIDE = "guide"
    NEWS = "news"
    DECK_TECH = "deck_tech"
    CARD_REVIEW = "card_review"
    BEGINNER = "beginner"


class SubmissionStatus(str, Enum):
    """Status of content submissions"""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    FEATURED = "featured"


class ContentSubmissionCreate(BaseModel):
    """Schema for creating a new content submission"""

    url: str = Field(..., description="URL of the content to submit")
    title: str = Field(
        ..., min_length=1, max_length=200, description="Title of the content"
    )
    description: Optional[str] = Field(
        None, max_length=1000, description="Brief description of the content"
    )
    content_type: ContentType = Field(
        ..., description="Type of content being submitted"
    )
    tags: List[str] = Field(default=[], description="Tags for the content")

    @field_validator("url")
    @classmethod
    def validate_url_format(cls, v):
        import re

        url_pattern = re.compile(
            r"^https?://"  # http:// or https://
            r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|[A-Z0-9-]*\.?[A-Z0-9-]*)"  # domain...
            r"(?:/?|[/?]\S+)$",
            re.IGNORECASE,
        )

        if not url_pattern.match(v):
            raise ValueError("Invalid URL format")
        return v

    @field_validator("description")
    @classmethod
    def validate_description_length(cls, v):
        if v and len(v) > 1000:
            raise ValueError("Description too long")
        return v


class ContentSubmissionResponse(BaseModel):
    """Schema for content submission response"""

    id: int
    url: str
    title: str
    description: Optional[str]
    content_type: ContentType
    status: SubmissionStatus
    tags: List[str]
    user_id: str
    created_at: datetime
    updated_at: Optional[datetime]
    content_metadata: Optional[Dict[str, Any]] = None

    class ConfigDict:
        from_attributes = True


class UserReputation(BaseModel):
    """Schema for user reputation information"""

    user_id: str
    username: Optional[str]
    reputation_score: int = 0
    submissions_count: int = 0
    approved_submissions: int = 0
    rejected_submissions: int = 0
    created_at: datetime
    last_active: Optional[datetime]


class ContentListResponse(BaseModel):
    """Schema for paginated content list"""

    items: List[ContentSubmissionResponse]
    total: int
    page: int
    per_page: int
    has_next: bool
    has_prev: bool
