# Stacked Deck 🃏

**Engineering the future of TCG community platforms.**

Stacked Deck is the core monorepo for the **RiftBound TCG Hub**, a high-signal, community-driven platform for trading card game strategy, content curation, and real-time dissemination. We leverage modern engineering patterns to provide a seamless experience for players, creators, and analysts alike.

---

## 🏗️ Repository Structure

The Stacked Deck monorepo organizes our services and applications by function:

- **[apps/analytics](/apps/analytics)**: Unified analytics service (Kotlin/Spring Boot) with PostHog and GA4 integration for deep engagement tracking.
- **[apps/content-engine](/apps/content-engine)**: Core Python/FastAPI backend handling RSS/YouTube aggregation, Russian Doll caching, and content curation logic.
- **[apps/ios-app](/apps/ios-app)**: Native Swift/SwiftUI mobile application for community members to access the RiftBound feed and strategy signals.
- **[apps/web-dashboard](/apps/web-dashboard)**: React-based administrative panel for content management and analytics visualization.
- **[apps/discord-webhook-python](/apps/discord-webhook-python)**: Integration service for delivering strategy signals and alerts directly to Discord.

## 🛠️ Tech Stack

- **Backend Architecture**: Python 3.13, FastAPI, SQLAlchemy (Async), PostgreSQL, Redis.
- **Analytics Layer**: Java 24, Spring Boot 3.2, Kotlin 2.2.
- **Mobile Foundation**: Swift 6, SwiftUI, Combine.
- **Web Interface**: React 18, TypeScript, Vite, Vanilla CSS.
- **Infrastructure**: Docker, Ory Kratos (Auth), Elasticsearch (Search).

---

## 🚀 Getting Started

### Prerequisites

- **Python**: 3.13+
- **JDK**: 24+
- **Node.js**: 20+
- **Docker**: For running infrastructure services (PostgreSQL, Redis, Elasticsearch).

### Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/mmorrison/stacked-deck.git
   cd stacked-deck
   ```

2. **Spin up infrastructure**:
   ```bash
   docker-compose up -d
   ```

3. **Explore individual apps**:
   Navigate to any directory in `apps/` to find specific READMEs and setup instructions for that component.

---

## 📜 License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

Copyright (c) 2026 RiftBound Contributors
