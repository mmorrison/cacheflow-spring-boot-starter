import Foundation
import Combine

class ContentService: ObservableObject {
    @Published var contentItems: [ContentItem] = []
    @Published var searchResults: [ContentItem] = []
    @Published var isSearching = false
    @Published var isLoading = false
    @Published var errorMessage: String? = nil
    
    private let baseURL = URL(string: "http://localhost:8000")! // Assuming local for now
    private var cancellables = Set<AnyCancellable>()
    
    func fetchContent() {
        isLoading = true
        errorMessage = nil
        
        let url = baseURL.appendingPathComponent("content")
        
        URLSession.shared.dataTaskPublisher(for: url)
            .map(\.data)
            .decode(type: [ContentItem].self, decoder: jsonDecoder)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { completion in
                self.isLoading = false
                if case .failure(let error) = completion {
                    self.errorMessage = "Failed to fetch content: \(error.localizedDescription)"
                }
            }, receiveValue: { items in
                self.contentItems = items
            })
            .store(in: &cancellables)
    }
    
    func upvote(itemId: UUID) {
        let url = baseURL.appendingPathComponent("content/\(itemId.uuidString.lowercased())/upvote")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        
        URLSession.shared.dataTaskPublisher(for: request)
            .sink(receiveCompletion: { _ in }, receiveValue: { _ in
                // Refresh content or update local state
                if let index = self.contentItems.firstIndex(where: { $0.id == itemId }) {
                    DispatchQueue.main.async {
                        // Assuming simple local increment for immediate feedback
                        // In reality, would wait for server response or refetch
                        // self.contentItems[index].curationSignals.upvotes += 1
                        self.fetchContent() // Simple refresh
                    }
                }
            })
            .store(in: &cancellables)
    }

    func downvote(itemId: UUID) {
        let url = baseURL.appendingPathComponent("content/\(itemId.uuidString.lowercased())/downvote")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        
        URLSession.shared.dataTaskPublisher(for: request)
            .sink(receiveCompletion: { _ in }, receiveValue: { _ in
                self.fetchContent() // Simple refresh
            })
            .store(in: &cancellables)
    }

    func searchContent(query: String, category: String? = nil, tags: [String]? = nil) {
        guard !query.isEmpty else {
            self.searchResults = []
            return
        }
        
        isSearching = true
        errorMessage = nil
        
        var components = URLComponents(url: baseURL.appendingPathComponent("search"), resolvingAgainstBaseURL: true)!
        var queryItems = [URLQueryItem(name: "q", value: query)]
        
        if let category = category {
            queryItems.append(URLQueryItem(name: "category", value: category))
        }
        
        if let tags = tags, !tags.isEmpty {
            queryItems.append(URLQueryItem(name: "tags", value: tags.joined(separator: ",")))
        }
        
        components.queryItems = queryItems
        
        guard let url = components.url else { return }
        
        URLSession.shared.dataTaskPublisher(for: url)
            .map(\.data)
            .decode(type: SearchResponse.self, decoder: jsonDecoder)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { completion in
                self.isSearching = false
                if case .failure(let error) = completion {
                    self.errorMessage = "Search failed: \(error.localizedDescription)"
                }
            }, receiveValue: { response in
                self.searchResults = response.items
            })
            .store(in: &cancellables)
    }
    
    private var jsonDecoder: JSONDecoder {
        let decoder = JSONDecoder()
        let formatter = DateFormatter()
        formatter.calendar = Calendar(identifier: .iso8601)
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = TimeZone(secondsFromGMT: 0)
        
        // Handle ISO8601 with milliseconds if needed
        decoder.dateDecodingStrategy = .custom { decoder in
            let container = try decoder.singleValueContainer()
            let dateString = try container.decode(String.self)
            
            formatter.dateFormat = "yyyy-MM-dd'T'HH:mm:ss.SSSSSS"
            if let date = formatter.date(from: dateString) { return date }
            formatter.dateFormat = "yyyy-MM-dd'T'HH:mm:ss"
            if let date = formatter.date(from: dateString) { return date }
            
            throw DecodingError.dataCorruptedError(in: container, debugDescription: "Cannot decode date string \(dateString)")
        }
        return decoder
    }
}
