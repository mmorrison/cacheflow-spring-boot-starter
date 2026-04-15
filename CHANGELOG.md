# Changelog

All notable changes to RiftBound Hub will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Search and Filtering System**:
    - Elasticsearch integration for high-performance content search.
    - `SearchService` implementation with multi-criteria filtering (category, tags, author, date).
    - Celery-based indexing pipeline for real-time and bulk content indexing.
    - Integrated search UI in Web Dashboard and iOS App.
- **Content Engine Curation**:
    - Redis-buffered curation signals using atomic `HINCRBY` increments.
    - Periodic flush task to persist signals from Redis to PostgreSQL.
    - Time-decay ranking algorithm (Hacker News style) for feed freshness.
- **Discord Integration**:
    - Automated high-signal strategy bot for Discord.
    - Periodic Celery task to post top-ranked content to configured channels.
- **Multi-Layer Caching**:
    - Russian Doll caching strategy (Local -> Redis -> Edge).
    - Distributed dependency tracking using Redis.
- **Authentication**:
    - Ory Kratos integration for centralized identity management.
- **Analytics**:
    - Unified analytics service with PostHog and GA4 support.

### Changed
- **Monorepo Restructuring**: Finalized the monorepo structure, housing all active applications in the `apps/` directory.
- **Repository Sanitization**: Finalized rebranding to RiftBound and Stacked Deck. Removed legacy CacheFlow project remnants, including Java/Kotlin/Gradle artifacts and outdated documentation.

### Fixed
- **API Quality**: Fixed invalid HTTP status codes in the content-engine.
- **iOS Alignment**: Updated Swift models to match real-world content categories.
