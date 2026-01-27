'use client'

import { Star, Plus } from 'lucide-react'

interface MovieCardProps {
  id: number
  title: string
  rating?: number
  predictedRating?: number
  onAddToWatchlist?: (id: number) => void
}

export default function MovieCard({
  id,
  title,
  rating,
  predictedRating,
  onAddToWatchlist,
}: MovieCardProps) {
  return (
    <div className="card group hover:shadow-lg hover:shadow-neon-500/30 transition-all duration-300">
      <div className="flex items-start justify-between mb-4">
        <div className="flex-1">
          <h3 className="text-lg font-bold text-white line-clamp-2 group-hover:text-neon-300 transition-colors">
            {title}
          </h3>
        </div>
        {onAddToWatchlist && (
          <button
            onClick={() => onAddToWatchlist(id)}
            className="ml-2 p-2 hover:bg-neon-500/20 rounded-lg transition-colors"
            title="Add to watchlist"
          >
            <Plus className="w-5 h-5 text-neon-400" />
          </button>
        )}
      </div>

      <div className="space-y-2">
        {predictedRating && (
          <div className="flex items-center justify-between">
            <span className="text-white/60 text-sm">AI Recommendation</span>
            <div className="flex items-center gap-1">
              <Star className="w-4 h-4 text-neon-400 fill-neon-400" />
              <span className="font-semibold text-neon-300">
                {predictedRating.toFixed(2)}
              </span>
            </div>
          </div>
        )}

        {rating && (
          <div className="flex items-center justify-between">
            <span className="text-white/60 text-sm">Your Rating</span>
            <div className="flex items-center gap-1">
              <Star className="w-4 h-4 text-yellow-400 fill-yellow-400" />
              <span className="font-semibold text-yellow-300">
                {rating.toFixed(1)}
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
