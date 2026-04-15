import SwiftUI

@main
struct RiftBoundApp: App {
    @StateObject private var authManager = AuthManager()
    @StateObject private var contentService = ContentService()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(authManager)
                .environmentObject(contentService)
                .preferredColorScheme(.dark)
        }
    }
}
