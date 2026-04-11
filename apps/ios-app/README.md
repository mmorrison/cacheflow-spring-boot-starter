# RiftBound iOS App

Mobile hub for RiftBound players, providing curated strategy, news, and creator content.

## Architecture

The app follows a modern SwiftUI architecture with **ObservableObject** for state management and **EnvironmentObject** for global services.

### Components
- **Models**: Swift Codable structs matching the FastAPI backend schemas.
- **Services**:
  - `ContentService`: Handles networking with the content-engine API (upvoting, downvoting, fetching feed).
  - `AuthManager`: Manages authentication flows with Ory Kratos.
- **Views**:
  - `ContentView`: Top-level navigation and auth state routing.
  - `FeedView`: Main curated content feed.
  - `LoginView`: User authentication and registration.
  - `Theme`: Unified styling based on company design tokens.

## Integration

- **Backend**: Integrates with `apps/content-engine` (FastAPI).
- **Authentication**: Leverage Ory Kratos for secure identity management.
- **Design System**: Uses `ui/design-tokens.json` for consistent colors and spacing.

## Local Development

To run the app (conceptually, requires Xcode):
1. Open the project in Xcode.
2. Ensure the backend (`content-engine`) and Kratos are running locally.
3. Build and run on an iOS Simulator.
