import Foundation

struct MockData {
    static let contentItem = ContentItem(
        id: UUID(),
        title: "Mastering the Rift: Advanced Strategy Guide",
        description: "Explore the depths of RiftBound strategy with this comprehensive guide on deck building and resource management.",
        url: URL(string: "https://example.com/strategy")!,
        source: .rss,
        externalId: "ext-1",
        author: "RiftMaster",
        publishedAt: Date(),
        thumbnailUrl: nil,
        curationSignals: CurationSignal(upvotes: 42, downvotes: 3),
        score: 1.2,
        category: .strategy,
        tags: ["guide", "advanced"]
    )
    
    static let items = [
        contentItem,
        ContentItem(
            id: UUID(),
            title: "New Expansion Announced: The Void Unveiled",
            description: "Check out the latest cards coming to RiftBound in the upcoming Void Unveiled expansion.",
            url: URL(string: "https://youtube.com/watch?v=123")!,
            source: .youtube,
            externalId: "yt-1",
            author: "RiftBound Official",
            publishedAt: Date().addingTimeInterval(-3600),
            thumbnailUrl: URL(string: "https://images.unsplash.com/photo-1614850523296-d8c1af93d400?w=800")!,
            curationSignals: CurationSignal(upvotes: 128, downvotes: 5),
            score: 2.5,
            category: .news,
            tags: ["expansion", "reveal"]
        ),
        ContentItem(
            id: UUID(),
            title: "Top 10 Beginner Mistakes in RiftBound",
            description: "Avoid these common pitfalls to improve your win rate and climb the ladder faster.",
            url: URL(string: "https://example.com/beginners")!,
            source: .rss,
            externalId: "ext-2",
            author: "ProPlayer99",
            publishedAt: Date().addingTimeInterval(-86400),
            thumbnailUrl: URL(string: "https://images.unsplash.com/photo-1550745165-9bc0b252726f?w=800")!,
            curationSignals: CurationSignal(upvotes: 256, downvotes: 12),
            score: 3.8,
            category: .beginner_resources,
            tags: ["beginner", "tips"]
        ),
        ContentItem(
            id: UUID(),
            title: "The Competitive Meta: April 2026",
            description: "An in-depth analysis of the current competitive landscape and the decks to beat.",
            url: URL(string: "https://example.com/meta")!,
            source: .rss,
            externalId: "ext-3",
            author: "MetaAnalyst",
            publishedAt: Date().addingTimeInterval(-172800),
            thumbnailUrl: URL(string: "https://images.unsplash.com/photo-1511512578047-dfb367046420?w=800")!,
            curationSignals: CurationSignal(upvotes: 89, downvotes: 2),
            score: 1.9,
            category: .competitive_meta,
            tags: ["meta", "analysis"]
        )
    ]
}
