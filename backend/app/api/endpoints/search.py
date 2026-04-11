# ABOUTME: Search API endpoints using Elasticsearch

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any

from app.core.database import get_db
from app.models.schemas import ContentType, SubmissionStatus
from app.services.search_service import search_service
from app.services.auth_service import AuthService

router = APIRouter()
security = HTTPBearer()
auth_service = AuthService()


@router.get("/search")
async def search_content(
    query: str = Query("", description="Search query text"),
    content_types: List[ContentType] = Query(
        None, description="Filter by content types"
    ),
    statuses: List[SubmissionStatus] = Query(
        None, description="Filter by submission statuses"
    ),
    tags: List[str] = Query(None, description="Filter by tags"),
    user_id: Optional[str] = Query(None, description="Filter by specific user ID"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Search content using Elasticsearch with optional filters.
    Returns paginated results with metadata.
    """
    try:
        # Verify authentication if provided, but allow public search
        current_user_id = None
        if credentials:
            current_user_id = await auth_service.verify_token(credentials.credentials)

        # If user_id is specified, user must be authenticated and can only search their own content
        if user_id:
            if not current_user_id:
                raise HTTPException(
                    status_code=401,
                    detail="Authentication required to search specific user content",
                )
            if current_user_id != user_id:
                raise HTTPException(
                    status_code=403, detail="Can only search your own content"
                )

        # Execute search
        results = await search_service.search_content(
            db=db,
            query=query,
            content_types=content_types,
            statuses=statuses,
            tags=tags,
            user_id=user_id,
            page=page,
            per_page=per_page,
        )

        return results

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/search/suggestions")
async def get_search_suggestions(
    query: str = Query(..., min_length=1, description="Partial search query"),
    field: str = Query("title", description="Field to get suggestions from"),
    size: int = Query(5, ge=1, le=20, description="Number of suggestions to return"),
    db: Session = Depends(get_db),
):
    """
    Get search suggestions based on partial query.
    Useful for autocomplete functionality.
    """
    try:
        suggestions = await search_service.search_suggestions(
            query=query, field=field, size=size
        )

        return {"suggestions": suggestions}

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get suggestions: {str(e)}"
        )


@router.get("/search/tags")
async def get_popular_tags(
    size: int = Query(50, ge=1, le=100, description="Number of tags to return"),
    min_count: int = Query(1, ge=1, description="Minimum tag usage count"),
    db: Session = Depends(get_db),
):
    """
    Get popular tags with usage counts.
    Returns tags ordered by frequency.
    """
    try:
        tags = await search_service.get_popular_tags(size=size, min_count=min_count)

        return {"tags": tags}

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get popular tags: {str(e)}"
        )


@router.get("/search/stats")
async def get_content_stats(
    db: Session = Depends(get_db),
):
    """
    Get content statistics from Elasticsearch.
    Includes counts by content type and status.
    """
    try:
        stats = await search_service.get_content_stats()
        return stats

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get content stats: {str(e)}"
        )


@router.post("/admin/reindex", status_code=status.HTTP_202_ACCEPTED)
async def trigger_reindex(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Admin endpoint to trigger full reindex of all content to Elasticsearch.
    This will recreate the Elasticsearch index and import all data from the database.
    """
    try:
        # Verify admin authentication (you may want to add admin role check here)
        user_id = await auth_service.verify_token(credentials.credentials)

        # TODO: Add admin role verification here if needed

        success = await search_service.reindex_all_content(db)

        if success:
            return {"message": "Reindexing started successfully", "status": "accepted"}
        else:
            raise HTTPException(
                status_code=500, detail="Failed to start reindexing process"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reindexing failed: {str(e)}")
