from typing import List, Dict, Any, Optional
from elasticsearch import AsyncElasticsearch
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.schemas.search import SearchQuery, SearchFilters, SearchResult, SearchResponse, SearchSortOrder
from app.models.content import ContentItem
import json

class SearchService:
    def __init__(self, elasticsearch_client: AsyncElasticsearch):
        self.elasticsearch = elasticsearch_client
        self.index_name = "content_items"
    
    async def create_index(self):
        """Create Elasticsearch index with proper mappings."""
        if await self.elasticsearch.indices.exists(index=self.index_name):
            return
        
        mapping = {
            "mappings": {
                "properties": {
                    "id": {"type": "keyword"},
                    "title": {
                        "type": "text",
                        "analyzer": "english",
                        "fields": {
                            "keyword": {"type": "keyword"}
                        }
                    },
                    "content": {
                        "type": "text",
                        "analyzer": "english"
                    },
                    "summary": {
                        "type": "text",
                        "analyzer": "english"
                    },
                    "url": {"type": "keyword"},
                    "content_type": {"type": "keyword"},
                    "source_id": {"type": "keyword"},
                    "author": {
                        "type": "text",
                        "fields": {
                            "keyword": {"type": "keyword"}
                        }
                    },
                    "published_at": {"type": "date"},
                    "tags": {"type": "keyword"},
                    "created_at": {"type": "date"},
                    "updated_at": {"type": "date"}
                }
            }
        }
        
        await self.elasticsearch.indices.create(
            index=self.index_name,
            body=mapping
        )
    
    async def index_content_item(self, content_item: ContentItem):
        """Index a single content item."""
        doc = {
            "id": str(content_item.id),
            "title": content_item.title,
            "content": content_item.content or "",
            "summary": content_item.summary or "",
            "url": content_item.url,
            "content_type": content_item.content_type,
            "source_id": str(content_item.source_id),
            "author": content_item.author,
            "published_at": content_item.published_at.isoformat() if content_item.published_at else None,
            "tags": content_item.tags or [],
            "created_at": content_item.created_at.isoformat(),
            "updated_at": content_item.updated_at.isoformat()
        }
        
        await self.elasticsearch.index(
            index=self.index_name,
            id=str(content_item.id),
            body=doc
        )
    
    async def bulk_index_content_items(self, content_items: List[ContentItem]):
        """Bulk index multiple content items."""
        if not content_items:
            return
        
        actions = []
        for item in content_items:
            action = {
                "_index": self.index_name,
                "_id": str(item.id),
                "_source": {
                    "id": str(item.id),
                    "title": item.title,
                    "content": item.content or "",
                    "summary": item.summary or "",
                    "url": item.url,
                    "content_type": item.content_type,
                    "source_id": str(item.source_id),
                    "author": item.author,
                    "published_at": item.published_at.isoformat() if item.published_at else None,
                    "tags": item.tags or [],
                    "created_at": item.created_at.isoformat(),
                    "updated_at": item.updated_at.isoformat()
                }
            }
            actions.append(action)
        
        await self.elasticsearch.bulk(body=actions)
    
    def _build_query(self, search_query: SearchQuery) -> Dict[str, Any]:
        """Build Elasticsearch query from search parameters."""
        query = {
            "query": {
                "bool": {
                    "must": [
                        {
                            "multi_match": {
                                "query": search_query.q,
                                "fields": ["title^3", "content", "summary"],
                                "type": "best_fields",
                                "fuzziness": "AUTO"
                            }
                        }
                    ]
                }
            },
            "highlight": {
                "fields": {
                    "title": {},
                    "content": {"fragment_size": 150}
                }
            }
        }
        
        # Add filters
        if search_query.filters:
            if search_query.filters.content_type:
                query["query"]["bool"]["filter"] = query["query"]["bool"].get("filter", [])
                query["query"]["bool"]["filter"].append({
                    "terms": {"content_type": search_query.filters.content_type}
                })
            
            if search_query.filters.source_id:
                query["query"]["bool"]["filter"] = query["query"]["bool"].get("filter", [])
                query["query"]["bool"]["filter"].append({
                    "terms": {"source_id": search_query.filters.source_id}
                })
            
            if search_query.filters.tags:
                query["query"]["bool"]["filter"] = query["query"]["bool"].get("filter", [])
                query["query"]["bool"]["filter"].append({
                    "terms": {"tags": search_query.filters.tags}
                })
            
            if search_query.filters.author:
                query["query"]["bool"]["filter"] = query["query"]["bool"].get("filter", [])
                query["query"]["bool"]["filter"].append({
                    "term": {"author.keyword": search_query.filters.author}
                })
            
            if search_query.filters.date_from or search_query.filters.date_to:
                range_filter = {}
                if search_query.filters.date_from:
                    range_filter["gte"] = search_query.filters.date_from
                if search_query.filters.date_to:
                    range_filter["lte"] = search_query.filters.date_to
                
                query["query"]["bool"]["filter"] = query["query"]["bool"].get("filter", [])
                query["query"]["bool"]["filter"].append({
                    "range": {"published_at": range_filter}
                })
        
        # Add sorting
        if search_query.sort_order == SearchSortOrder.relevance:
            query["sort"] = ["_score"]
        elif search_query.sort_order == SearchSortOrder.date_asc:
            query["sort"] = [{"published_at": {"order": "asc", "missing": "_last"}}]
        elif search_query.sort_order == SearchSortOrder.date_desc:
            query["sort"] = [{"published_at": {"order": "desc", "missing": "_last"}}]
        elif search_query.sort_order == SearchSortOrder.title_asc:
            query["sort"] = [{"title.keyword": {"order": "asc"}}]
        elif search_query.sort_order == SearchSortOrder.title_desc:
            query["sort"] = [{"title.keyword": {"order": "desc"}}]
        
        # Add pagination
        from_val = (search_query.page - 1) * search_query.per_page
        query["from"] = from_val
        query["size"] = search_query.per_page
        
        return query
    
    async def search(self, search_query: SearchQuery) -> SearchResponse:
        """Execute search query."""
        es_query = self._build_query(search_query)
        
        response = await self.elasticsearch.search(
            index=self.index_name,
            body=es_query
        )
        
        # Transform results
        results = []
        for hit in response["hits"]["hits"]:
            source = hit["_source"]
            result = SearchResult(
                id=source["id"],
                title=source["title"],
                content=source["content"],
                summary=source.get("summary"),
                url=source.get("url"),
                content_type=source["content_type"],
                source_id=source["source_id"],
                author=source.get("author"),
                published_at=source.get("published_at"),
                tags=source.get("tags", []),
                score=hit["_score"],
                highlights=hit.get("highlight")
            )
            results.append(result)
        
        total = response["hits"]["total"]["value"]
        total_pages = (total + search_query.per_page - 1) // search_query.per_page
        
        return SearchResponse(
            results=results,
            total=total,
            page=search_query.page,
            per_page=search_query.per_page,
            total_pages=total_pages,
            query=search_query.q,
            filters=search_query.filters,
            sort_order=search_query.sort_order
        )
    
    async def delete_content_item(self, content_item_id: str):
        """Delete a content item from index."""
        await self.elasticsearch.delete(
            index=self.index_name,
            id=content_item_id,
            ignore=404  # Ignore if document doesn't exist
        )
