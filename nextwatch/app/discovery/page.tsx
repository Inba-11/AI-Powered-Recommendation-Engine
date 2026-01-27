'use client'

import { useEffect, useState } from 'react'
import { apiService } from '@/lib/api'
import UserCard from '@/components/UserCard'
import MovieCard from '@/components/MovieCard'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

interface SimilarUser {
  user_id: number
  user_name: string
  age: number
  gender: string
  occupation: string
  similarity: number
}

interface SimilarMovie {
  movie_id: number
  movie_name: string
}

export default function DiscoveryPage() {
  const [similarUsers, setSimilarUsers] = useState<SimilarUser[]>([])
  const [similarMovies, setSimilarMovies] = useState<SimilarMovie[]>([])
  const [loading, setLoading] = useState(false)
  const [userId, setUserId] = useState(1)
  const [movieId, setMovieId] = useState(1)

  const loadSimilarUsers = async () => {
    setLoading(true)
    try {
      const response = await apiService.getSimilarUsers(userId, 5)
      setSimilarUsers(response.data.similar_users || [])
    } catch (error) {
      console.error('Failed to load similar users:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadSimilarMovies = async () => {
    setLoading(true)
    try {
      const response = await apiService.getSimilarMovies(movieId, 5)
      setSimilarMovies(response.data.similar_movies || [])
    } catch (error) {
      console.error('Failed to load similar movies:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSimilarUsers()
  }, [])

  return (
    <div className="min-h-screen bg-gradient-to-b from-dark-950 to-dark-900 py-12 px-4">
      <div className="max-w-7xl mx-auto">
        <div className="mb-12">
          <h1 className="text-4xl font-bold text-white mb-3">Discovery Hub</h1>
          <p className="text-white/60">Find similar users and movies</p>
        </div>

        <Tabs defaultValue="users" className="space-y-6">
          <TabsList className="grid w-full grid-cols-2 bg-dark-800 border border-white/10 p-1 rounded-lg">
            <TabsTrigger value="users">Similar Users</TabsTrigger>
            <TabsTrigger value="movies">Similar Movies</TabsTrigger>
          </TabsList>

          <TabsContent value="users" className="space-y-6">
            <div className="glass p-6">
              <div className="flex gap-4">
                <input
                  type="number"
                  min="1"
                  max="943"
                  value={userId}
                  onChange={(e) => setUserId(parseInt(e.target.value) || 1)}
                  className="flex-1 px-4 py-2 bg-dark-800 border border-white/10 rounded-lg text-white focus:outline-none focus:border-neon-400"
                  placeholder="Enter user ID (1-943)"
                />
                <button onClick={loadSimilarUsers} disabled={loading} className="btn-primary disabled:opacity-50">
                  {loading ? 'Loading...' : 'Find Similar Users'}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {similarUsers.map((user) => (
                <UserCard
                  key={user.user_id}
                  id={user.user_id}
                  name={user.user_name}
                  age={user.age}
                  gender={user.gender}
                  occupation={user.occupation}
                  similarity={user.similarity}
                />
              ))}
            </div>

            {similarUsers.length === 0 && !loading && (
              <div className="text-center py-12">
                <p className="text-white/60">No similar users found. Try a different user ID.</p>
              </div>
            )}
          </TabsContent>

          <TabsContent value="movies" className="space-y-6">
            <div className="glass p-6">
              <div className="flex gap-4">
                <input
                  type="number"
                  min="1"
                  max="1682"
                  value={movieId}
                  onChange={(e) => setMovieId(parseInt(e.target.value) || 1)}
                  className="flex-1 px-4 py-2 bg-dark-800 border border-white/10 rounded-lg text-white focus:outline-none focus:border-neon-400"
                  placeholder="Enter movie ID (1-1682)"
                />
                <button onClick={loadSimilarMovies} disabled={loading} className="btn-primary disabled:opacity-50">
                  {loading ? 'Loading...' : 'Find Similar Movies'}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {similarMovies.map((movie) => (
                <MovieCard key={movie.movie_id} id={movie.movie_id} title={movie.movie_name} />
              ))}
            </div>

            {similarMovies.length === 0 && !loading && (
              <div className="text-center py-12">
                <p className="text-white/60">No similar movies found. Try a different movie ID.</p>
              </div>
            )}
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}
