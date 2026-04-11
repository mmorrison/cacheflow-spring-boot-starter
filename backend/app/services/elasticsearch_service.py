# ABOUTME: Elasticsearch service for indexing and searching content

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from elasticsearch import Elasticsearch
from elasticsearch.exceptions import ConnectionError, RequestError
from sqlalchemy.orm import Session
from sqlalchemy import event

from app.core.config import settings
from app.models.database import ContentSubmission, Base
from app.models.schemas import ContentType, SubmissionStatus

logger = logging.getLogger(__name__)


class ElasticsearchService:
    """Service for managing Elasticsearch indexing and search operations"""

    def __init__(self):
        self.client = None
        self.content_index = f"{settings.ELASTICSCARCH_INDEX_PREFIX}_content"
        self._connect()

    def _connect(self):
        """Connect to Elasticsearch cluster"""
        try:
            # For Elasticsearch 8.x, hosts should be a string or a list of strings/dicts with scheme
            url = f"http://{settings.ELASTICSEARCH_HOST}:{settings.ELASTICSEARCH_PORT}"
            self.client = Elasticsearch(
                [url],
                timeout=settings.ELASTICSEARCH_TIMEOUT,
                max_retries=settings.ELASTICSEARCH_MAX_RETRIES,
            )

            # Test connection
            if not self.client.ping():
                raise ConnectionError("Could not connect to Elasticsearch")

            logger.info("Connected to Elasticsearch successfully")

            # Create index if it doesn't exist
            self._ensure_index_exists()

        except Exception as e:
            logger.error(f"Failed to connect to Elasticsearch: {e}")
            # Don't raise exception - we'll continue without Elasticsearch
            # and log warnings when operations fail
            self.client = None

    def _ensure_index_exists(self):
        """Create the content index with proper mapping if it doesn't exist"""
        if not self.client:
            return

        try:
            if not self.client.indices.exists(index=self.content_index):
                mapping = {
                    "mappings": {
                        "properties": {
                            "id": {"type": "integer"},
                            "url": {"type": "keyword"},
                            "title": {
                                "type": "text",
                                "analyzer": "standard",
                                "fields": {"keyword": {"type": "keyword"}},
                            },
                            "description": {"type": "text", "analyzer": "standard"},
                            "content_type": {"type": "keyword"},
                            "status": {"type": "keyword"},
                            "tags": {"type": "keyword"},
                            "user_id": {"type": "keyword"},
                            "content_metadata": {"type": "object"},
                            "created_at": {"type": "date"},
                            "updated_at": {"type": "date"},
                            "category_names": {"type": "keyword"},
                            "moderation_notes": {"type": "text"},
                        }
                    },
                    "settings": {
                        "number_of_shards": 1,
                        "number_of_replicas": 1,
                        "analysis": {"analyzer": {"standard": {"type": "standard"}}},
                    },
                }

                self.client.indices.create(index=self.content_index, body=mapping)
                logger.info(f"Created Elasticsearch index: {self.content_index}")

        except Exception as e:
            logger.error(f"Failed to create Elasticsearch index: {e}")

    def index_submission(
        self, submission: ContentSubmission, categories: List[str] = None
    ):
        """Index a single content submission"""
        if not self.client:
            logger.warning("Elasticsearch not available, skipping indexing")
            return

        try:
            doc = {
                "id": submission.id,
                "url": submission.url,
                "title": submission.title,
                "description": submission.description or "",
                "content_type": submission.content_type,
                "status": submission.status,
                "tags": submission.tags or [],
                "user_id": submission.user_id,
                "content_metadata": submission.content_metadata or {},
                "created_at": submission.created_at.isoformat(),
                "updated_at": submission.updated_at.isoformat()
                if submission.updated_at
                else submission.created_at.isoformat(),
                "category_names": categories or [],
            }

            # Add moderation notes if available
            if hasattr(submission, "moderation_log") and submission.moderation_log:
                doc["moderation_notes"] = submission.moderation_log.notes or ""

            self.client.index(
                index=self.content_index,
                id=submission.id,
                body=doc,
                refresh=False,  # Don't refresh for individual documents for performance
            )

        except Exception as e:
            logger.error(f"Failed to index submission {submission.id}: {e}")

    def bulk_index_submissions(self, submissions: List[ContentSubmission]):
        """Bulk index multiple content submissions"""
        if not self.client:
            logger.warning("Elasticsearch not available, skipping bulk indexing")
            return

        if not submissions:
            return

        try:
            from app.models.database import ContentCategoryAssignment, ContentCategory

            # Get category names for all submissions
            submission_ids = [sub.id for sub in submissions]
            category_names = self._get_category_names_for_submissions(submission_ids)

            bulk_body = []

            for submission in submissions:
                # Prepare document
                doc = {
                    "id": submission.id,
                    "url": submission.url,
                    "title": submission.title,
                    "description": submission.description or "",
                    "content_type": submission.content_type,
                    "status": submission.status,
                    "tags": submission.tags or [],
                    "user_id": submission.user_id,
                    "content_metadata": submission.content_metadata or {},
                    "created_at": submission.created_at.isoformat(),
                    "updated_at": submission.updated_at.isoformat()
                    if submission.updated_at
                    else submission.created_at.isoformat(),
                    "category_names": category_names.get(submission.id, []),
                }

                # Add moderation notes if available
                if hasattr(submission, "moderation_log") and submission.moderation_log:
                    doc["moderation_notes"] = submission.moderation_log.notes or ""

                # Add bulk operation
                bulk_body.append(
                    {"index": {"_index": self.content_index, "_id": submission.id}}
                )
                bulk_body.append(doc)

            # Execute bulk operation
            if bulk_body:
                self.client.bulk(body=bulk_body, refresh=True)
                logger.info(f"Bulk indexed {len(submissions)} submissions")

        except Exception as e:
            logger.error(f"Failed to bulk index submissions: {e}")

    def _get_category_names_for_submissions(
        self, submission_ids: List[int]
    ) -> Dict[int, List[str]]:
        """Get category names for a list of submission IDs"""
        # This would typically query the database
        # For now, return empty dict - can be enhanced later
        return {sub_id: [] for sub_id in submission_ids}

    def delete_submission(self, submission_id: int):
        """Delete a submission from Elasticsearch index"""
        if not self.client:
            return

        try:
            self.client.delete(
                index=self.content_index, id=submission_id, refresh=False
            )
            logger.info(f"Deleted submission {submission_id} from Elasticsearch")

        except Exception as e:
            logger.error(f"Failed to delete submission {submission_id}: {e}")

    def search_content(
        self,
        query: str,
        content_types: List[str] = None,
        statuses: List[str] = None,
        tags: List[str] = None,
        user_id: str = None,
        from_: int = 0,
        size: int = 20,
    ) -> Dict[str, Any]:
        """Search content in Elasticsearch"""
        if not self.client:
            logger.warning("Elasticsearch not available, returning empty results")
            return {"hits": {"total": {"value": 0}, "hits": []}}

        try:
            # Build search query
            search_body = {
                "query": {"bool": {"must": [], "filter": []}},
                "from_": from_,
                "size": size,
                "sort": [{"created_at": {"order": "desc"}}],
            }

            # Add text search
            if query:
                search_body["query"]["bool"]["must"].append(
                    {
                        "multi_match": {
                            "query": query,
                            "fields": ["title^2", "description", "content_metadata.*"],
                            "type": "best_fields",
                            "fuzziness": "AUTO",
                        }
                    }
                )

            # Add filters
            if content_types:
                search_body["query"]["bool"]["filter"].append(
                    {"terms": {"content_type": content_types}}
                )

            if statuses:
                search_body["query"]["bool"]["filter"].append(
                    {"terms": {"status": statuses}}
                )

            if tags:
                search_body["query"]["bool"]["filter"].append({"terms": {"tags": tags}})

            if user_id:
                search_body["query"]["bool"]["filter"].append(
                    {"term": {"user_id": user_id}}
                )

            # If no query, use match_all
            if not query:
                search_body["query"]["bool"]["must"] = [{"match_all": {}}]

            # Execute search
            response = self.client.search(index=self.content_index, body=search_body)
            return response

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return {"hits": {"total": {"value": 0}, "hits": []}}

    def reindex_all_content(self, db: Session):
        """Bulk reindex all content from database to Elasticsearch"""
        if not self.client:
            logger.warning("Elasticsearch not available, skipping reindex")
            return

        try:
            # Get all submissions
            submissions = db.query(ContentSubmission).all()

            if not submissions:
                logger.info("No submissions found to reindex")
                return

            # Delete existing index and recreate it
            self.client.indices.delete(index=self.content_index, ignore=[404])
            self._ensure_index_exists()

            # Bulk index all submissions
            self.bulk_index_submissions(submissions)

            logger.info(f"Reindexed {len(submissions)} submissions")

        except Exception as e:
            logger.error(f"Failed to reindex all content: {e}")

    def close(self):
        """Close Elasticsearch client connection"""
        if self.client:
            # Elasticsearch client doesn't need explicit close in newer versions
            pass


# Global instance
elasticsearch_service = ElasticsearchService()


# SQLAlchemy event listeners for real-time updates
def after_insert_listener(mapper, connection, target):
    """Handle new content submissions"""
    if isinstance(target, ContentSubmission):
        elasticsearch_service.index_submission(target)


def after_update_listener(mapper, connection, target):
    """Handle updated content submissions"""
    if isinstance(target, ContentSubmission):
        elasticsearch_service.index_submission(target)


def after_delete_listener(mapper, connection, target):
    """Handle deleted content submissions"""
    if isinstance(target, ContentSubmission):
        elasticsearch_service.delete_submission(target.id)


# Register event listeners
event.listen(ContentSubmission, "after_insert", after_insert_listener)
event.listen(ContentSubmission, "after_update", after_update_listener)
event.listen(ContentSubmission, "after_delete", after_delete_listener)
