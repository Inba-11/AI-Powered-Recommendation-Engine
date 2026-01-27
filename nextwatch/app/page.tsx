'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import StatCard from '@/components/StatCard'
import { apiService } from '@/lib/api'
import { Stats } from '@/lib/types'
import { Film, Zap, TrendingUp, Users, ArrowRight, Sparkles } from 'lucide-react'
import { ROUTES } from '@/lib/config'

export default function Home() {
  const [stats, setStats] = useState<Stats | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const loadStats = async () => {
      try {
        const response = await apiService.getStats()
        setStats(response.data)
      } catch (error) {
        console.error('Failed to load stats:', error)
      } finally {
        setLoading(false)
      }
    }

    loadStats()
  }, [])

  return (
    <div className="min-h-screen bg-gradient-to-b from-dark-950 via-dark-900 to-dark-950">
      {/* Hero Section */}
      <section className="relative overflow-hidden pt-20 pb-32 px-4">
        <div className="absolute inset-0 -z-10">
          <div className="absolute top-0 -right-40 w-80 h-80 bg-neon-500/10 rounded-full blur-3xl" />
          <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-neon-600/10 rounded-full blur-3xl" />
        </div>

        <div className="max-w-4xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-neon-500/10 border border-neon-400/20 mb-6">
            <Zap className="w-4 h-4 text-neon-400" />
            <span className="text-neon-300 text-sm font-semibold">AI-Powered Discovery</span>
          </div>

          <h1 className="text-5xl sm:text-6xl font-black text-white mb-6 leading-tight">
            Discover Movies
            <span className="bg-gradient-to-r from-neon-400 to-neon-300 bg-clip-text text-transparent"> You'll Love</span>
          </h1>

          <p className="text-xl text-white/60 mb-8 max-w-2xl mx-auto">
            Experience personalized movie recommendations powered by advanced machine learning. Get recommendations tailored to your unique taste.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link href={ROUTES.recommendations} className="btn-primary flex items-center gap-2">
              <Sparkles className="w-5 h-5" />
              Get Recommendations
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link href={ROUTES.analytics} className="btn-secondary">
              View Analytics
            </Link>
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="py-16 px-4 border-t border-white/10">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl font-bold text-white mb-12 text-center">System Overview</h2>

          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {[...Array(4)].map((_, i) => (
                <div key={i} className="card animate-pulse h-32" />
              ))}
            </div>
          ) : stats ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard
                label="Total Users"
                value={stats.total_users}
                icon={<Users className="w-8 h-8" />}
              />
              <StatCard
                label="Movie Database"
                value={stats.total_movies}
                icon={<Film className="w-8 h-8" />}
              />
              <StatCard
                label="Ratings Analyzed"
                value={stats.total_ratings.toLocaleString()}
                icon={<TrendingUp className="w-8 h-8" />}
              />
              <StatCard
                label="Embedding Dimensions"
                value={stats.embedding_dim}
                icon={<Zap className="w-8 h-8" />}
              />
            </div>
          ) : null}
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 px-4">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl font-bold text-white mb-12 text-center">Features</h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                icon: '🎬',
                title: 'Smart Recommendations',
                description: 'Get personalized movie suggestions based on collaborative filtering and advanced ML algorithms.',
              },
              {
                icon: '🔍',
                title: 'Discover Similar Movies',
                description: 'Find movies similar to ones you like using embedding-based semantic search.',
              },
              {
                icon: '📊',
                title: 'Real-time Analytics',
                description: 'Monitor model performance with detailed metrics including RMSE, Recall, and NDCG.',
              },
            ].map((feature, index) => (
              <div key={index} className="card text-center">
                <div className="text-4xl mb-4">{feature.icon}</div>
                <h3 className="text-xl font-bold text-white mb-3">{feature.title}</h3>
                <p className="text-white/60">{feature.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  )
}
