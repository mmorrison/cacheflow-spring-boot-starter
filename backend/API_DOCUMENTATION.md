# RiftBound Content API Documentation

## Overview

The RiftBound Content API provides endpoints for users to submit content links for the RiftBound TCG community platform. The API handles content validation, user authentication, and content moderation workflow.

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

All protected endpoints require authentication via Kratos. Include the JWT token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

## Endpoints

### Health Check

```http
GET /health
```

Returns the health status of the API.

**Response:**
```json
{
  "status": "healthy"
}
```

### Content Submission

```http
POST /content/submit
```

Submit a new content link for moderation.

**Request Body:**
```json
{
  "url": "https://example.com/article",
  "title": "Article Title",
  "description": "Brief description of the content",
  "content_type": "article",
  "tags": ["strategy", "beginner"]
}
```

**Content Types:**
- `article` - Blog posts, articles, guides
- `video` - YouTube videos, streams
- `podcast` - Audio content
- `stream` - Live streams
- `guide` - Strategy guides, tutorials
- `news` - News and announcements
- `deck_tech` - Deck technology discussions
- `card_review` - Individual card reviews
- `beginner` - Beginner-friendly content

**Response:**
```json
{
  "id": 1,
  "url": "https://example.com/article",
  "title": "Article Title",
  "description": "Brief description of the content",
  "content_type": "article",
  "status": "pending",
  "tags": ["strategy", "beginner"],
  "user_id": "user-123",
  "created_at": "2023-01-01T00:00:00Z",
  "updated_at": "2023-01-01T00:00:00Z",
  "metadata": {}
}
```

### Get User Submissions

```http
GET /content/submissions
```

Get all submissions for the authenticated user.

**Query Parameters:**
- `skip` (optional): Number of items to skip (default: 0)
- `limit` (optional): Maximum number of items to return (default: 50, max: 100)

**Response:**
```json
[
  {
    "id": 1,
    "url": "https://example.com/article",
    "title": "Article Title",
    "description": "Brief description of the content",
    "content_type": "article",
    "status": "pending",
    "tags": ["strategy", "beginner"],
    "user_id": "user-123",
    "created_at": "2023-01-01T00:00:00Z",
    "updated_at": "2023-01-01T00:00:00Z",
    "metadata": {}
  }
]
```

### Get Specific Submission

```http
GET /content/submissions/{submission_id}
```

Get a specific submission by ID. Users can only access their own submissions.

**Response:**
```json
{
  "id": 1,
  "url": "https://example.com/article",
  "title": "Article Title",
  "description": "Brief description of the content",
  "content_type": "article",
  "status": "pending",
  "tags": ["strategy", "beginner"],
  "user_id": "user-123",
  "created_at": "2023-01-01T00:00:00Z",
  "updated_at": "2023-01-01T00:00:00Z",
  "metadata": {}
}
```

## Error Responses

### 400 Bad Request
Invalid request data or URL validation failed.

**Response:**
```json
{
  "detail": "Invalid URL format"
}
```

### 401 Unauthorized
Authentication failed or token is invalid.

### 403 Forbidden
Authentication required.

### 404 Not Found
Requested resource not found.

### 422 Validation Error
Request body validation failed.

### 500 Internal Server Error
Server error occurred.

## Content Validation Rules

### URL Requirements
- Must be a valid HTTP/HTTPS URL
- Domain must be in the allowed list (see below)
- URL must be accessible (returns HTTP 200)

### Allowed Domains
- `youtube.com`, `youtu.be`
- `twitch.tv`
- `twitter.com`, `x.com`
- `discord.com`
- `reddit.com`
- `blogspot.com`
- `medium.com`
- `substack.com`

### Content Requirements
- Title: 1-200 characters
- Description: Optional, up to 1000 characters
- Tags: Optional, array of strings
- Content type: Must be one of the supported types

## Moderation Workflow

1. **Pending**: Content is submitted and awaiting moderation
2. **Approved**: Content has been approved and is visible to users
3. **Rejected**: Content has been rejected and is not visible
4. **Featured**: Content is featured on the platform

## User Reputation System

Users earn reputation based on:
- Number of submissions
- Quality of submissions (approved vs rejected ratio)
- Community engagement

## Rate Limiting

- Users can submit up to 10 content items per hour
- Burst rate: 3 submissions per minute

## Running Locally

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Run the application:
```bash
uvicorn main:app --reload
```

## Testing

Run tests:
```bash
pytest
```