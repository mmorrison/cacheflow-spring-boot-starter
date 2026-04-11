import SwiftUI

struct ContentCard: View {
    let item: ContentItem
    var onUpvote: () -> Void
    var onDownvote: () -> Void
    
    var body: some View {
        VStack(alignment: .leading, spacing: Theme.Spacing.sm) {
            HStack {
                if let source = item.source {
                    Text(source.rawValue.uppercased())
                        .font(.caption2)
                        .fontWeight(.bold)
                        .padding(.horizontal, Theme.Spacing.xs)
                        .padding(.vertical, 2)
                        .background(source == .youtube ? Color.red : Theme.Colors.secondary)
                        .foregroundColor(.white)
                        .cornerRadius(4)
                }
                
                Spacer()
                
                if let category = item.category {
                    Text(category.rawValue.replacingOccurrences(of: "_", with: " ").capitalized)
                        .font(.caption)
                        .foregroundColor(Theme.Colors.textMuted)
                }
            }
            
            if let thumbnailUrl = item.thumbnailUrl {
                AsyncImage(url: thumbnailUrl) { image in
                    image
                        .resizable()
                        .aspectRatio(contentMode: .fill)
                        .frame(height: 150)
                        .clipped()
                        .cornerRadius(8)
                } placeholder: {
                    Rectangle()
                        .fill(Theme.Colors.surface)
                        .frame(height: 150)
                        .overlay(ProgressView())
                }
            }
            
            Text(item.title)
                .font(.headline)
                .foregroundColor(Theme.Colors.text)
                .lineLimit(2)
            
            if let description = item.description {
                Text(description)
                    .font(.subheadline)
                    .foregroundColor(Theme.Colors.textMuted)
                    .lineLimit(3)
            }
            
            HStack {
                if let author = item.author {
                    Text("by \(author)")
                        .font(.caption)
                        .foregroundColor(Theme.Colors.textMuted)
                }
                
                Spacer()
                
                HStack(spacing: Theme.Spacing.md) {
                    if let curationSignals = item.curationSignals {
                        Button(action: onUpvote) {
                            HStack(spacing: 4) {
                                Image(systemName: "arrow.up")
                                Text("\(curationSignals.upvotes)")
                            }
                        }
                        .foregroundColor(Theme.Colors.success)
                        
                        Button(action: onDownvote) {
                            HStack(spacing: 4) {
                                Image(systemName: "arrow.down")
                                Text("\(curationSignals.downvotes)")
                            }
                        }
                        .foregroundColor(Theme.Colors.error)
                    }
                }
                .font(.caption)
                .fontWeight(.bold)
            }
            .padding(.top, Theme.Spacing.xs)
        }
        .padding(Theme.Spacing.md)
        .background(Theme.Colors.surface)
        .cornerRadius(12)
        .shadow(color: Color.black.opacity(0.2), radius: 5, x: 0, y: 2)
    }
}

struct ContentCard_Previews: PreviewProvider {
    static var previews: some View {
        Group {
            ContentCard(item: MockData.contentItem, onUpvote: {}, onDownvote: {})
                .previewLayout(.sizeThatFits)
                .padding()
                .preferredColorScheme(.dark)
            
            ContentCard(item: MockData.items[1], onUpvote: {}, onDownvote: {})
                .previewLayout(.sizeThatFits)
                .padding()
                .preferredColorScheme(.dark)
        }
    }
}
