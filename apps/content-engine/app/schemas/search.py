from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

class SearchSortOrder(str, Enum):
    relevance = "relevance"
    date_asc = "date_asc"
    date_desc = "date_desc"
    title_asc = "title_asc"
    title_desc = "title_desc"

class SearchFilters(BaseModel):
    content_type: Optional[List[str]] = Field(None, description="Content types to filter by")
    source_id: Optional[List[str]] = Field(None, description="Source IDs to filter by")
    tags: Optional[List[str]] = Field(None, description="Tags to filter by")
    date_from: Optional[str] = Field(None, description="Start date (ISO format)")
    date_to: Optional[str] = Field(None, description="End date (ISO format)")
    author: Optional[str] = Field(None, description="Author name to filter by")

class SearchQuery(BaseModel):
    q: str = Field(..., description="Search query string", min_length=1)
    filters: Optional[SearchFilters] = Field(None, description="Search filters")
    sort_order: SearchSortOrder = Field(SearchSortOrder.relevance, description="Sort order")
    page: int = Field(1, ge=1, description="Page number")
    per_page: int = Field(20, ge=1, le=100, description="Results per page")

from app.schemas.content import ContentResponse

class SearchResult(ContentResponse):
    highlights: Optional[Dict[str, Any]] = None
    es_score: Optional[float] = Field(None, description="Score from Elasticsearch")

class SearchResponse(BaseModel):
    results: List[SearchResult]
    items: List[SearchResult] = Field(default_factory=list, description="Alias for results for iOS compatibility")
    total: int
    page: int
    per_page: int
    total_pages: int
    query: str
    filters: Optional[SearchFilters]
    sort_order: SearchSortOrder

    def __init__(self, **data):
        if "results" in data and "items" not in data:
            data["items"] = data["results"]
        elif "items" in data and "results" not in data:
            data["results"] = data["items"]
        super().__init__(**data)
