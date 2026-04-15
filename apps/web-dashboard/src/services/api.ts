import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const ContentService = {
  getContent: async (skip = 0, limit = 100) => {
    const response = await api.get(`/content?skip=${skip}&limit=${limit}`)
    return response.data
  },
  
  getContentItem: async (itemId: string) => {
    const response = await api.get(`/content/${itemId}`)
    return response.data
  },

  upvoteContent: async (itemId: string) => {
    const response = await api.post(`/content/${itemId}/upvote`)
    return response.data
  },

  downvoteContent: async (itemId: string) => {
    const response = await api.post(`/content/${itemId}/downvote`)
    return response.data
  },

  searchContent: async (params: { q: string, category?: string, tags?: string[], skip?: number, limit?: number }) => {
    const { q, category, tags, skip = 0, limit = 20 } = params
    let url = `/search?q=${encodeURIComponent(q)}&skip=${skip}&limit=${limit}`
    
    if (category) {
      url += `&category=${encodeURIComponent(category)}`
    }
    
    if (tags && tags.length > 0) {
      url += `&tags=${encodeURIComponent(tags.join(','))}`
    }
    
    const response = await api.get(url)
    return response.data
  },
}

export const SourceService = {
  getSources: async () => {
    const response = await api.get('/sources')
    return response.data
  },
}

export const AnalyticsService = {
  getContentAnalytics: async (days = 7) => {
    const response = await api.get(`/analytics/content?days=${days}`)
    return response.data
  },
}

export default api
