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

class SearchResult(BaseModel):
    id: str
    title: str
    content: str
    summary: Optional[str]
    url: Optional[str]
    content_type: str
    source_id: str
    author: Optional[str]
    published_at: Optional[str]
    tags: List[str]
    score: float
    highlights: Optional[Dict[str, Any]]

class SearchResponse(BaseModel):
    results: List[SearchResult]
    total: int
    page: int
    per_page: int
    total_pages: int
    query: str
    filters: Optional[SearchFilters]
    sort_order: SearchSortOrder
