# Architect Search and Filtering System Plan

This document outlines the plan to architect and implement a search and filtering system for the content hub.

## 1. Search Engine Evaluation

We will evaluate three popular open-source search engines: Elasticsearch, Typesense, and Meilisearch.

| Feature | Elasticsearch | Typesense | Meilisearch |
|---|---|---|---|
| **Ecosystem & Community** | Very large and mature. Extensive documentation, libraries, and community support. | Growing, but smaller than Elasticsearch. Good documentation. | Growing, but smaller than Elasticsearch. Good documentation. |
| **Ease of Use** | Can be complex to set up and manage. Requires more configuration. | Designed for ease of use. Simple to set up and manage. | Designed for ease of use. Simple to set up and manage. |
| **Performance** | Highly performant and scalable, but can require tuning. | Very fast, especially for typo-tolerant search-as-you-type experiences. | Very fast, designed for near-instantaneous search results. |
| **Typo Tolerance** | Supported, but requires configuration. | Built-in and a core feature. | Built-in and a core feature. |
| **Filtering** | Powerful and flexible filtering capabilities. | Good filtering capabilities. | Good filtering capabilities. |
| **Resource Usage** | Can be resource-intensive, especially memory (JVM-based). | Lightweight and fast. | Lightweight and fast. |
| **Schema** | Flexible schema. | Requires a pre-defined schema. | Flexible schema. |
| **Go-live Recommendation**| Given the scale and complexity of our platform, Elasticsearch is the recommended choice. Its robust filtering, scalability, and mature ecosystem make it suitable for our long-term vision. While Typesense and Meilisearch are excellent for simpler use cases, Elasticsearch's power and flexibility will be beneficial as our content and user base grow. | | |

**Recommendation:** Based on our needs for a scalable, flexible, and powerful search and filtering system, **Elasticsearch** is the recommended choice. While it has a steeper learning curve, its mature ecosystem and extensive feature set make it the best long-term investment.

## 2. Indexing Pipeline Design

We will use a combination of a bulk import and a real-time update strategy.

**Initial Bulk Import:**
1. A new Celery task will be created in the `content-engine` application.
2. This task will fetch all `ContentItem` records from the PostgreSQL database.
3. It will then transform these records into the format required by the Elasticsearch index.
4. Finally, it will use the Elasticsearch bulk API to import the data into a new index.

**Real-time Updates:**
1. We will use SQLAlchemy event listeners to capture `after_insert`, `after_update`, and `after_delete` events on the `ContentItem` model.
2. These event listeners will trigger Celery tasks to update the Elasticsearch index in real-time.
    - On `after_insert`, a new document will be added to the index.
    - On `after_update`, the corresponding document in the index will be updated.
    - On `after_delete`, the corresponding document will be removed from the index.

This dual approach ensures that the search index is always up-to-date with the data in the PostgreSQL database.

## 3. API Design

A new endpoint will be added to the `content-engine` FastAPI application to handle search queries.

**Endpoint:** `GET /search`

**Query Parameters:**
- `q` (string, optional): The search query.
- `category` (string, optional): Filter by category.
- `tags` (string, optional): Comma-separated list of tags to filter by.
- `startDate` (string, optional): ISO 8601 date string for the start of the date range.
- `endDate` (string, optional): ISO 8601 date string for the end of the date range.
- `sortBy` (string, optional): Field to sort by (e.g., `published_at`, `score`). Defaults to `score`.
- `sortOrder` (string, optional): `asc` or `desc`. Defaults to `desc`.
- `skip` (integer, optional): Number of results to skip for pagination. Defaults to 0.
- `limit` (integer, optional): Number of results to return. Defaults to 20.

**Example Request:**
`GET /search?q=fastapi&category=backend&tags=python,api&sortBy=published_at&sortOrder=desc`

**Response:**
The response will be a JSON object containing a list of `ContentItem` objects that match the search criteria, along with pagination metadata.

```json
{
  "total": 120,
  "items": [
    {
      "id": "...",
      "title": "...",
      "description": "...",
      "url": "...",
      "author": "...",
      "published_at": "...",
      "thumbnail_url": "...",
      "score": 0.9,
      "category": "backend",
      "tags": ["python", "api", "fastapi"]
    }
  ]
}
```

## 4. Integration Strategy

The new `/search` endpoint will be integrated into the web and iOS applications.

**Web App (`apps/web-dashboard`):**
1. A new `searchContent` method will be added to the `ContentService` in `src/services/api.ts`.
2. This method will take the search parameters as arguments and make a GET request to the `/search` endpoint.
3. A new search bar component will be added to the UI, allowing users to enter search queries and apply filters.
4. The search results will be displayed in a new search results view.

**iOS App (`apps/ios-app`):**
1. A new `searchContent` method will be added to the `ContentService` in `RiftBound/Services/ContentService.swift`.
2. This method will take the search parameters as arguments and make a network request to the `/search` endpoint.
3. A new search view will be added to the UI, with a search bar and filter options.
4. The search results will be displayed in a list.

This plan provides a comprehensive approach to implementing a robust search and filtering system.
