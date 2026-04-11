# Stacked Deck 🃏

Engineering the future of TCG community platforms.

## Overview

Stacked Deck is a monorepo containing the services and applications for the RiftBound TCG Hub. We aim for a high-signal, community-driven platform for strategy, curation, and content dissemination.

## Repository Structure

- **apps/content-engine**: Python/FastAPI backend for content aggregation, curation, and dissemination.
- **apps/video-engine**: Remotion-based video generation engine for automated shorts and highlights.
- **apps/ios-app**: Native Swift/SwiftUI mobile application for community members.
- **apps/web-dashboard**: React-based administrative and analytics panel.
- **apps/discord-webhook-python**: Python-based integration for Discord strategy signals.

## Tech Stack

- **Backend**: Python 3.13, FastAPI, SQLAlchemy (Async), PostgreSQL, Redis.
- **Video**: Node.js, React, Remotion, TailwindCSS.
- **Mobile**: Swift, SwiftUI, Combine.
- **Frontend**: React, TypeScript, Vite.
- **Auth**: Ory Kratos.

## License

MIT
