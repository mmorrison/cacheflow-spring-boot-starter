# ABOUTME: Search service using Elasticsearch for content discovery

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session

from app.services.elasticsearch_service import elasticsearch_service
from app.models.schemas import (
    ContentSubmissionResponse,
    ContentType,
    SubmissionStatus,
)

logger = logging.getLogger(__name__)


class SearchService:
    """Service for handling content search operations using Elasticsearch"""

    def __init__(self):
        self.es_service = elasticsearch_service

    async def search_content(
        self,
        db: Session,
        query: str = "",
        content_types: Optional[List[ContentType]] = None,
        statuses: Optional[List[SubmissionStatus]] = None,
        tags: Optional[List[str]] = None,
        user_id: Optional[str] = None,
        page: int = 1,
        per_page: int = 20,
    ) -> Dict[str, Any]:
        """
        Search content using Elasticsearch with optional filters
        """
        try:
            # Convert enums to strings for Elasticsearch
            content_type_strs: List[str] = (
                [ct.value for ct in content_types] if content_types else []
            )
            status_strs: List[str] = [s.value for s in statuses] if statuses else []
            tag_list: List[str] = tags or []
            user_id_str: str = user_id or ""

            # Calculate pagination
            from_ = (page - 1) * per_page

            # Execute search
            es_response = self.es_service.search_content(
                query=query,
                content_types=content_type_strs,
                statuses=status_strs,
                tags=tag_list,
                user_id=user_id_str,
                from_=from_,
                size=per_page,
            )

            # Process results
            hits = es_response.get("hits", {})
            total = hits.get("total", {}).get("value", 0)
            search_hits = hits.get("hits", [])

            # Convert to submission responses
            submissions = []
            for hit in search_hits:
                source = hit["_source"]

                # Handle updated_at which can be None
                updated_at_str = source.get("updated_at")
                updated_at = None
                if updated_at_str:
                    updated_at = datetime.fromisoformat(
                        updated_at_str.replace("Z", "+00:00")
                    )

                # Create submission response from Elasticsearch document
                submission = ContentSubmissionResponse(
                    id=source["id"],
                    url=source["url"],
                    title=source["title"],
                    description=source.get("description", ""),
                    content_type=ContentType(source["content_type"]),
                    status=SubmissionStatus(source["status"]),
                    tags=source.get("tags", []),
                    user_id=source["user_id"],
                    created_at=datetime.fromisoformat(
                        source["created_at"].replace("Z", "+00:00")
                    ),
                    updated_at=updated_at,
                    content_metadata=source.get("content_metadata", {}),
                )
                submissions.append(submission)

            # Calculate pagination metadata
            total_pages = (total + per_page - 1) // per_page if per_page > 0 else 0
            has_next = page < total_pages
            has_prev = page > 1

            return {
                "items": submissions,
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": total_pages,
                "has_next": has_next,
                "has_prev": has_prev,
                "es_took": es_response.get("took", 0),
                "es_timed_out": es_response.get("timed_out", False),
            }

        except Exception as e:
            logger.error(f"Search failed: {e}")
            # Return empty results on error
            return {
                "items": [],
                "total": 0,
                "page": page,
                "per_page": per_page,
                "total_pages": 0,
                "has_next": False,
                "has_prev": False,
                "error": str(e),
            }

    async def get_popular_tags(
        self, size: int = 50, min_count: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Get popular tags using Elasticsearch terms aggregation
        """
        try:
            if not self.es_service.client:
                return []

            search_body = {
                "size": 0,  # Don't return documents, just aggregations
                "aggs": {
                    "popular_tags": {
                        "terms": {
                            "field": "tags",
                            "size": size,
                            "min_doc_count": min_count,
                        }
                    }
                },
            }

            if self.es_service.client:
                response = self.es_service.client.search(
                    index=self.es_service.content_index, body=search_body
                )
            else:
                return []

            # Process aggregation results
            buckets = (
                response.get("aggregations", {})
                .get("popular_tags", {})
                .get("buckets", [])
            )

            return [
                {"tag": bucket["key"], "count": bucket["doc_count"]}
                for bucket in buckets
            ]

        except Exception as e:
            logger.error(f"Failed to get popular tags: {e}")
            return []

    async def get_content_stats(self) -> Dict[str, Any]:
        """
        Get content statistics using Elasticsearch aggregations
        """
        try:
            if not self.es_service.client:
                return {
                    "total_submissions": 0,
                    "by_content_type": [],
                    "by_status": [],
                    "error": "Elasticsearch not available",
                }

            search_body = {
                "size": 0,
                "aggs": {
                    "by_content_type": {"terms": {"field": "content_type", "size": 20}},
                    "by_status": {"terms": {"field": "status", "size": 10}},
                    "total_submissions": {"value_count": {"field": "_id"}},
                },
            }

            response = self.es_service.client.search(
                index=self.es_service.content_index, body=search_body
            )

            # Process aggregations
            aggregations = response.get("aggregations", {})

            by_content_type = aggregations.get("by_content_type", {}).get("buckets", [])
            by_status = aggregations.get("by_status", {}).get("buckets", [])
            total_submissions = aggregations.get("total_submissions", {}).get(
                "value", 0
            )

            return {
                "total_submissions": total_submissions,
                "by_content_type": [
                    {"content_type": bucket["key"], "count": bucket["doc_count"]}
                    for bucket in by_content_type
                ],
                "by_status": [
                    {"status": bucket["key"], "count": bucket["doc_count"]}
                    for bucket in by_status
                ],
            }

        except Exception as e:
            logger.error(f"Failed to get content stats: {e}")
            return {
                "total_submissions": 0,
                "by_content_type": [],
                "by_status": [],
                "error": str(e),
            }

    async def search_suggestions(
        self, query: str, field: str = "title", size: int = 5
    ) -> List[str]:
        """
        Get search suggestions based on partial query
        """
        try:
            if not self.es_service.client:
                return []

            search_body = {
                "size": 0,
                "suggest": {
                    "suggestions": {
                        "text": query,
                        "completion": {"field": f"{field}.keyword", "size": size},
                    }
                },
            }

            response = self.es_service.client.search(
                index=self.es_service.content_index, body=search_body
            )

            suggestions = response.get("suggest", {}).get("suggestions", [])
            if suggestions:
                options = suggestions[0].get("options", [])
                return [option["text"] for option in options]

            return []

        except Exception as e:
            logger.error(f"Failed to get search suggestions: {e}")
            return []

    async def reindex_all_content(self, db: Session) -> bool:
        """
        Trigger a full reindex of all content in the database
        """
        try:
            logger.info("Starting full reindex of content to Elasticsearch")
            self.es_service.reindex_all_content(db)
            logger.info("Full reindex completed successfully")
            return True
        except Exception as e:
            logger.error(f"Full reindex failed: {e}")
            return False


# Global service instance
search_service = SearchService()
