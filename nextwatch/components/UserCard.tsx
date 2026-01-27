'use client'

import { Users, MapPin } from 'lucide-react'

interface UserCardProps {
  id: number
  name: string
  age?: number
  gender?: string
  occupation?: string
  similarity?: number
}

export default function UserCard({
  id,
  name,
  age,
  gender,
  occupation,
  similarity,
}: UserCardProps) {
  return (
    <div className="card group hover:shadow-lg hover:shadow-neon-500/30 transition-all duration-300">
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-gradient-to-br from-neon-400 to-neon-600 rounded-full flex items-center justify-center">
            <Users className="w-5 h-5 text-dark-900 font-bold" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white group-hover:text-neon-300 transition-colors">
              {name}
            </h3>
            <p className="text-white/50 text-xs">ID: {id}</p>
          </div>
        </div>

        {similarity !== undefined && (
          <div className="text-right">
            <p className="text-white/60 text-xs mb-1">Similarity</p>
            <p className="text-lg font-bold text-neon-300">{(similarity * 100).toFixed(1)}%</p>
          </div>
        )}
      </div>

      <div className="space-y-2 text-sm">
        {age && (
          <div className="flex items-center justify-between text-white/60">
            <span>Age:</span>
            <span className="text-white font-medium">{age} years</span>
          </div>
        )}

        {gender && (
          <div className="flex items-center justify-between text-white/60">
            <span>Gender:</span>
            <span className="text-white font-medium">{gender === 'M' ? 'Male' : 'Female'}</span>
          </div>
        )}

        {occupation && (
          <div className="flex items-center gap-2 text-white/60">
            <MapPin className="w-4 h-4" />
            <span className="text-white font-medium">{occupation}</span>
          </div>
        )}
      </div>
    </div>
  )
}
