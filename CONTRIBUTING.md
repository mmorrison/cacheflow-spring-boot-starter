# Contributing to RiftBound Hub

Thank you for your interest in contributing to RiftBound Hub! This document provides guidelines and information for contributors.

## 🚀 Tech Stack

RiftBound Hub is a monorepo containing several specialized applications:

- **Backend**: Python 3.13, FastAPI, SQLAlchemy (Async), PostgreSQL, Redis.
- **Search**: Elasticsearch.
- **Video**: Node.js, React, Remotion, TailwindCSS.
- **Mobile**: Swift, SwiftUI, Combine.
- **Frontend**: React, TypeScript, Vite.
- **Auth**: Ory Kratos.

## 📝 Code Style

### Python

- Follow [PEP 8](https://peps.python.org/pep-0008/) style guidelines.
- Use `ruff` for linting and formatting.
- Use type hints for all function signatures.
- Write async-first code for database and network operations.

### Swift (iOS)

- Follow [Swift API Design Guidelines](https://swift.org/documentation/api-design-guidelines/).
- Use SwiftUI for all new UI components.
- Leverage the centralized `Theme` for colors and spacing.

### TypeScript / React

- Use functional components and hooks.
- Use TailwindCSS for styling, consuming variables from `index.css`.
- Ensure type safety for all API responses and state objects.

## 🧪 Testing

- **Backend**: Use `pytest` and `pytest-asyncio`. Maintain high coverage for core logic.
- **Frontend**: Use `vitest` for unit tests.
- **iOS**: Use `XCTest` for logic and `SnapshotTesting` if applicable.

## 🔄 Pull Request Process

1. **Focus**: Each PR should address a single feature or fix.
2. **Architecture**: Align changes with the established monorepo structure in `apps/`.
3. **Documentation**: Update `README.md` or specialized docs if your changes affect the system architecture.
4. **Validation**: Ensure all tests pass before submitting.

## 📞 Getting Help

If you have questions or need guidance, please reach out to the Principal Architect or the CTO.

Happy coding! 🃏
