'use client'

import { ReactNode } from 'react'

interface StatCardProps {
  label: string
  value: string | number
  icon?: ReactNode
  trend?: number
}

export default function StatCard({ label, value, icon, trend }: StatCardProps) {
  return (
    <div className="card">
      <div className="flex items-start justify-between mb-4">
        {icon && (
          <div className="p-3 bg-neon-500/10 rounded-lg text-neon-300">
            {icon}
          </div>
        )}
      </div>

      <p className="text-white/60 text-sm font-medium mb-2">{label}</p>
      <div className="flex items-baseline gap-2">
        <p className="text-3xl font-bold text-white">{value}</p>
        {trend !== undefined && (
          <span className={`text-sm font-semibold ${trend >= 0 ? 'text-green-400' : 'text-red-400'}`}>
            {trend >= 0 ? '+' : ''}{trend}%
          </span>
        )}
      </div>
    </div>
  )
}
