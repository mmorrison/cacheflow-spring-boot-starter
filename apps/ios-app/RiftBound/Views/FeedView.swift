import SwiftUI

struct FeedView: View {
    @EnvironmentObject var contentService: ContentService
    @State private var searchText = ""
    
    var filteredItems: [ContentItem] {
        if searchText.isEmpty {
            return contentService.contentItems
        } else {
            return contentService.contentItems.filter { $0.title.localizedCaseInsensitiveContains(searchText) }
        }
    }
    
    var body: some View {
        NavigationView {
            ZStack {
                Theme.Colors.background.ignoresSafeArea()
                
                if contentService.isLoading && contentService.contentItems.isEmpty {
                    ProgressView("Summoning content...")
                        .foregroundColor(Theme.Colors.textMuted)
                } else if let error = contentService.errorMessage {
                    VStack {
                        Image(systemName: "exclamationmark.triangle")
                            .font(.largeTitle)
                        Text(error)
                            .multilineTextAlignment(.center)
                        Button("Retry") {
                            contentService.fetchContent()
                        }
                        .padding()
                        .background(Theme.Colors.primary)
                        .foregroundColor(.white)
                        .cornerRadius(8)
                    }
                    .padding()
                } else {
                    ScrollView {
                        LazyVStack(spacing: Theme.Spacing.lg) {
                            ForEach(filteredItems) { item in
                                Link(destination: item.url) {
                                    ContentCard(item: item) {
                                        contentService.upvote(itemId: item.id)
                                    } onDownvote: {
                                        contentService.downvote(itemId: item.id)
                                    }
                                }
                                .buttonStyle(PlainButtonStyle())
                            }
                        }
                        .padding(Theme.Spacing.lg)
                    }
                    .refreshable {
                        contentService.fetchContent()
                    }
                }
            }
            .navigationTitle("RiftBound Hub")
            .searchable(text: $searchText, prompt: "Search strategy, news...")
            .onAppear {
                contentService.fetchContent()
            }
        }
    }
}
