import uuid
from sqlalchemy import Column, String, DateTime, JSON, Enum, ForeignKey, Integer, Boolean, Index
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.session import Base
from app.schemas.content import ContentSource


class Source(Base):
    __tablename__ = "sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(Enum(ContentSource), nullable=False)
    url = Column(String, nullable=False, unique=True)
    name = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    frequency_minutes = Column(Integer, default=60)
    last_scraped_at = Column(DateTime, nullable=True)
    next_scrape_at = Column(DateTime, default=datetime.utcnow)

    items = relationship("ContentItem", back_populates="source")


class ContentItem(Base):
    __tablename__ = "content_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id = Column(UUID(as_uuid=True), ForeignKey("sources.id"), nullable=False)
    external_id = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    url = Column(String, nullable=False)
    author = Column(String, nullable=True)
    published_at = Column(DateTime, nullable=True)
    thumbnail_url = Column(String, nullable=True)
    curation_signals = Column(JSONB, default={"upvotes": 0, "downvotes": 0})
    category = Column(String, nullable=True)
    tags = Column(ARRAY(String), default=[])
    created_at = Column(DateTime, default=datetime.utcnow)

    source = relationship("Source", back_populates="items")

    __table_args__ = (
        Index("idx_external_id_source", "external_id", "source_id", unique=True),
    )
