# ABOUTME: SQLAlchemy database models

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    JSON,
    Enum,
    ForeignKey,
    Index,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.models.schemas import ContentType, SubmissionStatus

Base = declarative_base()


class ContentSubmission(Base):
    """Model for content submissions"""

    __tablename__ = "content_submissions"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(2048), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    content_type = Column(Enum(ContentType), nullable=False, index=True)
    status = Column(
        Enum(SubmissionStatus),
        nullable=False,
        default=SubmissionStatus.PENDING,
        index=True,
    )
    tags = Column(JSON)  # Store tags as JSON array
    content_metadata = Column(JSON)  # Additional metadata like extracted content, etc.

    # Foreign keys
    user_id = Column(String(255), nullable=False, index=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    moderation_log = relationship("ModerationLog", back_populates="submission")

    # Indexes
    __table_args__ = (
        Index("idx_content_user_status", "user_id", "status"),
        Index("idx_content_type_status", "content_type", "status"),
    )


class UserReputation(Base):
    """Model for tracking user reputation"""

    __tablename__ = "user_reputations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100))
    reputation_score = Column(Integer, default=0)
    submissions_count = Column(Integer, default=0)
    approved_submissions = Column(Integer, default=0)
    rejected_submissions = Column(Integer, default=0)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_active = Column(DateTime(timezone=True))

    # Relationships - Remove the problematic relationship since we don't have a direct FK
    # submissions relationship is handled through user_id field queries


class ModerationLog(Base):
    """Model for tracking moderation actions"""

    __tablename__ = "moderation_logs"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(
        Integer, ForeignKey("content_submissions.id"), nullable=False
    )
    action = Column(String(50), nullable=False)  # 'approved', 'rejected', 'flagged'
    reason = Column(Text)
    moderator_id = Column(
        String(255), nullable=False
    )  # ID of moderator who took action
    notes = Column(Text)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    submission = relationship("ContentSubmission", back_populates="moderation_log")


class ContentCategory(Base):
    """Model for content categories"""

    __tablename__ = "content_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    color = Column(String(7))  # Hex color code
    is_active = Column(String(10), default="true")

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    submissions = relationship("ContentCategoryAssignment", back_populates="category")


class ContentCategoryAssignment(Base):
    """Many-to-many relationship between content and categories"""

    __tablename__ = "content_category_assignments"

    content_id = Column(Integer, ForeignKey("content_submissions.id"), primary_key=True)
    category_id = Column(Integer, ForeignKey("content_categories.id"), primary_key=True)

    # Timestamps
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    content = relationship("ContentSubmission")
    category = relationship("ContentCategory", back_populates="submissions")
