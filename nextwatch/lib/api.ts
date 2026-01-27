import axios from 'axios'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// API service functions
export const apiService = {
  // Stats
  getStats: () => api.get('/api/stats'),
  
  // Users & Movies
  getUsers: () => api.get('/api/users'),
  getMovies: (limit?: number) => api.get('/api/movies', { params: { limit } }),
  
  // Recommendations
  getRecommendations: (userId: number, n_recommendations: number = 10, exclude_rated: boolean = true) =>
    api.post('/api/recommend', { user_id: userId, n_recommendations, exclude_rated }),
  
  // Similarity
  getSimilarUsers: (userId: number, n_similar: number = 5) =>
    api.post('/api/similar-users', { user_id: userId, n_similar }),
  
  getSimilarMovies: (movieId: number, n_similar: number = 5) =>
    api.post('/api/similar-movies', { movie_id: movieId, n_similar }),
  
  // Analytics
  getAnalyticsMetrics: () => api.get('/api/analytics/metrics'),
  
  // User specific
  getUserRatings: (userId: number) => api.get(`/api/user/${userId}/ratings`),
}

export default api
