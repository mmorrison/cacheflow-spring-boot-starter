import Foundation

enum ContentSource: String, Codable {
    case rss = "rss"
    case youtube = "youtube"
}

enum ContentCategory: String, Codable {
    case strategy = "strategy"
    case news = "news"
    case lore = "lore"
    case creatorSpotlight = "creator_spotlight"
    case tournaments = "tournaments"
    case beginnerGuide = "beginner_guide"
}

struct CurationSignal: Codable {
    var upvotes: Int
    var downvotes: Int
}

struct ContentItem: Codable, Identifiable {
    let id: UUID
    let title: String
    let description: String?
    let url: URL
    let source: ContentSource?
    let externalId: String?
    let author: String?
    let publishedAt: Date?
    let thumbnailUrl: URL?
    let curationSignals: CurationSignal?
    let score: Double?
    let category: ContentCategory?
    let tags: [String]?
    
    enum CodingKeys: String, CodingKey {
        case id, title, description, url, source, author, score, category, tags
        case externalId = "external_id"
        case publishedAt = "published_at"
        case thumbnailUrl = "thumbnail_url"
        case curationSignals = "curation_signals"
    }
}

struct SearchResponse: Codable {
    let total: Int
    let items: [ContentItem]
}

struct SourceItem: Codable, Identifiable {
    let id: UUID
    let type: ContentSource
    let url: String
    let name: String
    let isActive: Bool
    let frequency: String // timedelta is usually returned as ISO8601 duration or seconds, assuming string for now
    let lastScrapedAt: Date?
    let nextScrapeAt: Date
    
    enum CodingKeys: String, CodingKey {
        case id, type, url, name
        case isActive = "is_active"
        case frequency
        case lastScrapedAt = "last_scraped_at"
        case nextScrapeAt = "next_scrape_at"
    }
}
