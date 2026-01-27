'use client'

import { useEffect, useState } from 'react'
import { apiService } from '@/lib/api'
import MovieCard from '@/components/MovieCard'
import { Sparkles } from 'lucide-react'

interface Recommendation {
  movie_id: number
  movie_name: string
  predicted_rating: number
}

export default function RecommendationsPage() {
  const [recommendations, setRecommendations] = useState<Recommendation[]>([])
  const [loading, setLoading] = useState(false)
  const [userId, setUserId] = useState(1)
  const [topK, setTopK] = useState(10)

  const loadRecommendations = async () => {
    setLoading(true)
    try {
      const response = await apiService.getRecommendations(userId, topK)
      setRecommendations(response.data.recommendations || [])
    } catch (error) {
      console.error('Failed to load recommendations:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadRecommendations()
  }, [])

  return (
    <div className="min-h-screen bg-gradient-to-b from-dark-950 to-dark-900 py-12 px-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-12">
          <h1 className="text-4xl font-bold text-white mb-3">Movie Recommendations</h1>
          <p className="text-white/60">Personalized picks just for you</p>
        </div>

        {/* Controls */}
        <div className="glass p-6 mb-12">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-white/60 text-sm font-medium mb-2">User ID</label>
              <input
                type="number"
                min="1"
                max="943"
                value={userId}
                onChange={(e) => setUserId(parseInt(e.target.value) || 1)}
                className="w-full px-4 py-2 bg-dark-800 border border-white/10 rounded-lg text-white focus:outline-none focus:border-neon-400"
              />
            </div>
            <div>
              <label className="block text-white/60 text-sm font-medium mb-2">Top-K Results</label>
              <input
                type="number"
                min="1"
                max="50"
                value={topK}
                onChange={(e) => setTopK(parseInt(e.target.value) || 10)}
                className="w-full px-4 py-2 bg-dark-800 border border-white/10 rounded-lg text-white focus:outline-none focus:border-neon-400"
              />
            </div>
            <div className="flex items-end">
              <button
                onClick={loadRecommendations}
                disabled={loading}
                className="w-full btn-primary disabled:opacity-50 flex items-center justify-center gap-2"
              >
                <Sparkles className="w-4 h-4" />
                {loading ? 'Loading...' : 'Get Recommendations'}
              </button>
            </div>
          </div>
        </div>

        {/* Recommendations Grid */}
        {recommendations.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {recommendations.map((movie) => (
              <MovieCard
                key={movie.movie_id}
                id={movie.movie_id}
                title={movie.movie_name}
                predictedRating={movie.predicted_rating}
              />
            ))}
          </div>
        )}

        {recommendations.length === 0 && !loading && (
          <div className="text-center py-12">
            <p className="text-white/60">No recommendations found. Try adjusting your filters.</p>
          </div>
        )}

        {loading && (
          <div className="text-center py-12">
            <div className="w-12 h-12 border-4 border-neon-500/20 border-t-neon-500 rounded-full animate-spin mx-auto mb-4" />
            <p className="text-white/60">Loading recommendations...</p>
          </div>
        )}
      </div>
    </div>
  )
}
