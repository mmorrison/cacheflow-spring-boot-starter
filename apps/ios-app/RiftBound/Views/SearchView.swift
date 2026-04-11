import SwiftUI

struct SearchView: View {
    @EnvironmentObject var contentService: ContentService
    @State private var searchText = ""
    @State private var selectedCategory: String? = nil
    
    let categories = [
        "strategy", "news", "lore", "creator_spotlight", "tournaments", "beginner_guide"
    ]
    
    var body: some View {
        NavigationView {
            ZStack {
                Theme.Colors.background.ignoresSafeArea()
                
                VStack(spacing: 0) {
                    // Search Bar
                    HStack {
                        Image(systemName: "magnifyingglass")
                            .foregroundColor(Theme.Colors.textDisabled)
                        
                        TextField("Search strategy, news...", text: $searchText)
                            .foregroundColor(Theme.Colors.text)
                            .submitLabel(.search)
                            .onSubmit {
                                contentService.searchContent(query: searchText, category: selectedCategory)
                            }
                        
                        if !searchText.isEmpty {
                            Button(action: {
                                searchText = ""
                                contentService.searchResults = []
                            }) {
                                Image(systemName: "xmark.circle.fill")
                                    .foregroundColor(Theme.Colors.textDisabled)
                            }
                        }
                    }
                    .padding(Theme.Spacing.md)
                    .background(Theme.Colors.surface)
                    .cornerRadius(12)
                    .padding(.horizontal, Theme.Spacing.lg)
                    .padding(.top, Theme.Spacing.md)
                    
                    // Filters
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: Theme.Spacing.sm) {
                            FilterChip(title: "All", isSelected: selectedCategory == nil) {
                                selectedCategory = nil
                                if !searchText.isEmpty {
                                    contentService.searchContent(query: searchText, category: nil)
                                }
                            }
                            
                            ForEach(categories, id: \.self) { category in
                                FilterChip(title: category.replacingOccurrences(of: "_", with: " ").capitalized,
                                           isSelected: selectedCategory == category) {
                                    selectedCategory = category
                                    if !searchText.isEmpty {
                                        contentService.searchContent(query: searchText, category: category)
                                    }
                                }
                            }
                        }
                        .padding(.horizontal, Theme.Spacing.lg)
                        .padding(.vertical, Theme.Spacing.md)
                    }
                    
                    // Results
                    if contentService.isSearching {
                        Spacer()
                        ProgressView("Searching the Rift...")
                            .foregroundColor(Theme.Colors.textMuted)
                        Spacer()
                    } else if let error = contentService.errorMessage {
                        Spacer()
                        VStack(spacing: Theme.Spacing.md) {
                            Image(systemName: "exclamationmark.triangle")
                                .font(.largeTitle)
                                .foregroundColor(Theme.Colors.error)
                            Text(error)
                                .foregroundColor(Theme.Colors.textMuted)
                                .multilineTextAlignment(.center)
                        }
                        .padding()
                        Spacer()
                    } else if contentService.searchResults.isEmpty && !searchText.isEmpty {
                        Spacer()
                        VStack(spacing: Theme.Spacing.md) {
                            Image(systemName: "doc.text.magnifyingglass")
                                .font(.largeTitle)
                                .foregroundColor(Theme.Colors.textDisabled)
                            Text("No results found for \"\(searchText)\"")
                                .foregroundColor(Theme.Colors.textMuted)
                        }
                        Spacer()
                    } else if searchText.isEmpty {
                        Spacer()
                        VStack(spacing: Theme.Spacing.md) {
                            Image(systemName: "sparkles")
                                .font(.largeTitle)
                                .foregroundColor(Theme.Colors.primary)
                            Text("Enter keywords to search the hub")
                                .foregroundColor(Theme.Colors.textMuted)
                        }
                        Spacer()
                    } else {
                        ScrollView {
                            LazyVStack(spacing: Theme.Spacing.lg) {
                                ForEach(contentService.searchResults) { item in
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
                    }
                }
            }
            .navigationTitle("Search")
        }
    }
}

struct FilterChip: View {
    let title: String
    let isSelected: Bool
    let action: () -> Void
    
    var body: some View {
        Button(action: action) {
            Text(title)
                .font(.subheadline)
                .fontWeight(.medium)
                .padding(.horizontal, Theme.Spacing.md)
                .padding(.vertical, Theme.Spacing.sm)
                .background(isSelected ? Theme.Colors.primary : Theme.Colors.surfaceElevated)
                .foregroundColor(isSelected ? .white : Theme.Colors.text)
                .cornerRadius(20)
                .overlay(
                    RoundedRectangle(cornerRadius: 20)
                        .stroke(isSelected ? Theme.Colors.primary : Theme.Colors.textDisabled.opacity(0.3), lineWidth: 1)
                )
        }
    }
}
