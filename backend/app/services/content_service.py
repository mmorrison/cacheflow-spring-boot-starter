# ABOUTME: Content submission service business logic

import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime
import httpx
from sqlalchemy.orm import Session
from urllib.parse import urlparse

from app.models.schemas import (
    ContentSubmissionCreate,
    ContentSubmissionResponse,
    SubmissionStatus,
    ContentType,
)
from app.models.database import ContentSubmission, UserReputation, Base
from app.core.config import settings
from app.services.discord_service import discord_webhook_service
from app.services.elasticsearch_service import elasticsearch_service


class ContentService:
    """Service for handling content submissions and validation"""

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=10.0)

    async def validate_url(self, url: str) -> str:
        """
        Validate a URL for submission
        Returns normalized URL if valid, raises ValueError if invalid
        """
        # Basic URL validation
        parsed = urlparse(url)
        if not all([parsed.scheme, parsed.netloc]):
            raise ValueError("Invalid URL format")

        # Parse URL to check domain
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        # Check if domain is in allowed list
        domain_allowed = any(allowed in domain for allowed in settings.ALLOWED_DOMAINS)

        if not domain_allowed:
            raise ValueError(f"Domain {domain} is not allowed for content submission")

        # Check if URL is accessible (HEAD request)
        try:
            response = await self.client.head(url, follow_redirects=True)
            if response.status_code >= 400:
                raise ValueError(f"URL returned status code {response.status_code}")
        except httpx.RequestError:
            raise ValueError("Could not access the URL")

        # Return normalized URL
        return url.rstrip("/")

    async def extract_url_metadata(self, url: str) -> Dict[str, Any]:
        """
        Extract metadata from a URL (title, description, etc.)
        """
        try:
            response = await self.client.get(url, follow_redirects=True)
            response.raise_for_status()

            # TODO: Implement proper HTML parsing with BeautifulSoup
            # For now, return basic metadata
            return {
                "content_type": "unknown",
                "content_length": len(response.content),
                "last_checked": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            # Don't fail submission if metadata extraction fails
            return {"error": str(e)}

    async def create_submission(
        self,
        db: Session,
        user_id: str,
        url: str,
        title: str,
        description: Optional[str] = None,
        content_type: ContentType = ContentType.ARTICLE,
        tags: Optional[List[str]] = None,
    ) -> ContentSubmissionResponse:
        """
        Create a new content submission
        """
        # Extract URL metadata
        metadata = await self.extract_url_metadata(url)

        # Create database record
        db_submission = ContentSubmission(
            url=url,
            title=title,
            description=description,
            content_type=content_type.value,
            status=SubmissionStatus.PENDING.value,
            tags=tags or [],
            user_id=user_id,
            content_metadata=metadata,
        )

        db.add(db_submission)
        db.commit()
        db.refresh(db_submission)

        # Update user's submission count
        self._update_user_submission_count(db, user_id)

        # Send Discord notification if enabled
        if settings.DISCORD_NOTIFY_ON_SUBMISSION:
            submission_data = {
                "id": db_submission.id,
                "url": db_submission.url,
                "title": db_submission.title,
                "description": db_submission.description,
                "content_type": db_submission.content_type,
                "status": db_submission.status,
                "user_id": db_submission.user_id,
                "tags": db_submission.tags or [],
            }

            # Send notification asynchronously (don't wait for it)
            asyncio.create_task(
                discord_webhook_service.notify_content_submission(submission_data)
            )

        return ContentSubmissionResponse.from_orm(db_submission)

    async def update_submission(
        self,
        db: Session,
        submission_id: int,
        user_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        status: Optional[SubmissionStatus] = None,
    ) -> Optional[ContentSubmissionResponse]:
        """
        Update an existing content submission
        """
        submission = (
            db.query(ContentSubmission)
            .filter(
                ContentSubmission.id == submission_id,
                ContentSubmission.user_id == user_id,
            )
            .first()
        )

        if not submission:
            return None

        # Update fields
        if title is not None:
            submission.title = title
        if description is not None:
            submission.description = description
        if tags is not None:
            submission.tags = tags
        if status is not None:
            submission.status = status.value

        db.commit()
        db.refresh(submission)

        # Elasticsearch indexing is handled by SQLAlchemy event listeners
        return ContentSubmissionResponse.from_orm(submission)

    async def delete_submission(
        self, db: Session, submission_id: int, user_id: str
    ) -> bool:
        """
        Delete a content submission
        """
        submission = (
            db.query(ContentSubmission)
            .filter(
                ContentSubmission.id == submission_id,
                ContentSubmission.user_id == user_id,
            )
            .first()
        )

        if not submission:
            return False

        # Delete from database (Elasticsearch deletion is handled by event listener)
        db.delete(submission)
        db.commit()

        return True

    async def get_user_submissions(
        self, db: Session, user_id: str, skip: int = 0, limit: int = 50
    ) -> List[ContentSubmissionResponse]:
        """
        Get all submissions for a user
        """
        submissions = (
            db.query(ContentSubmission)
            .filter(ContentSubmission.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .all()
        )

        return [ContentSubmissionResponse.from_orm(sub) for sub in submissions]

    async def get_submission(
        self, db: Session, submission_id: int, user_id: str
    ) -> Optional[ContentSubmissionResponse]:
        """
        Get a specific submission by ID, ensuring user has access
        """
        submission = (
            db.query(ContentSubmission)
            .filter(
                ContentSubmission.id == submission_id,
                ContentSubmission.user_id == user_id,
            )
            .first()
        )

        if submission:
            return ContentSubmissionResponse.from_orm(submission)
        return None

    def _update_user_submission_count(self, db: Session, user_id: str):
        """
        Update user's submission count in reputation system
        """
        user_rep = (
            db.query(UserReputation).filter(UserReputation.user_id == user_id).first()
        )

        if user_rep:
            user_rep.submissions_count = (user_rep.submissions_count or 0) + 1
            user_rep.last_active = datetime.utcnow()
        else:
            # Create new user reputation record
            user_rep = UserReputation(
                user_id=user_id,
                submissions_count=1,
                created_at=datetime.utcnow(),
                last_active=datetime.utcnow(),
            )
            db.add(user_rep)

        db.commit()

    async def get_content_statistics(self, db: Session) -> Dict[str, Any]:
        """
        Get content statistics for Discord commands
        Returns counts for pending, approved, and rejected submissions
        """
        from sqlalchemy import func
        from datetime import date

        # Count submissions by status
        status_counts = (
            db.query(
                ContentSubmission.status,
                func.count(ContentSubmission.id).label("count"),
            )
            .group_by(ContentSubmission.status)
            .all()
        )

        # Convert to dictionary
        stats = {"pending": 0, "approved": 0, "rejected": 0, "featured": 0}

        for status, count in status_counts:
            stats[status.value] = count

        # Get today's counts
        today = date.today()

        today_approved = (
            db.query(func.count(ContentSubmission.id))
            .filter(
                ContentSubmission.status == "approved",
                func.date(ContentSubmission.created_at) == today,
            )
            .scalar()
            or 0
        )

        today_rejected = (
            db.query(func.count(ContentSubmission.id))
            .filter(
                ContentSubmission.status == "rejected",
                func.date(ContentSubmission.created_at) == today,
            )
            .scalar()
            or 0
        )

        stats["today_approved"] = today_approved
        stats["today_rejected"] = today_rejected

        return stats

    async def get_latest_submissions(
        self, db: Session, limit: int = 5, status: str = "pending"
    ) -> List[Dict[str, Any]]:
        """
        Get latest submissions for Discord commands
        """
        submissions = (
            db.query(ContentSubmission)
            .filter(ContentSubmission.status == status)
            .order_by(ContentSubmission.created_at.desc())
            .limit(limit)
            .all()
        )

        return [
            {
                "id": sub.id,
                "title": sub.title,
                "url": sub.url,
                "content_type": sub.content_type.value,
                "status": sub.status.value,
                "created_at": sub.created_at.isoformat(),
                "user_id": sub.user_id,
            }
            for sub in submissions
        ]

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
