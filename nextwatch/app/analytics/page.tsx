'use client'

import { useEffect, useState } from 'react'
import { apiService } from '@/lib/api'
import StatCard from '@/components/StatCard'
import { AnalyticsData } from '@/lib/types'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ComposedChart, Bar } from 'recharts'
import { TrendingDown, Zap } from 'lucide-react'

export default function AnalyticsPage() {
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const loadAnalytics = async () => {
      try {
        const response = await apiService.getAnalyticsMetrics()
        setAnalytics(response.data)
      } catch (error) {
        console.error('Failed to load analytics:', error)
      } finally {
        setLoading(false)
      }
    }

    loadAnalytics()
  }, [])

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-dark-950 to-dark-900 py-12 px-4 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-neon-500/20 border-t-neon-500 rounded-full animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading analytics...</p>
        </div>
      </div>
    )
  }

  if (!analytics) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-dark-950 to-dark-900 py-12 px-4 flex items-center justify-center">
        <p className="text-white/60">Failed to load analytics data</p>
      </div>
    )
  }

  // Prepare data for charts
  const lossData = analytics.train_loss.map((loss, idx) => ({
    epoch: idx + 1,
    loss: loss.toFixed(4),
  }))

  const rmseData = analytics.epochs_eval.map((epoch, idx) => ({
    epoch,
    'Train RMSE': analytics.train_rmse[idx]?.toFixed(4),
    'Test RMSE': analytics.test_rmse[idx]?.toFixed(4),
  }))

  const recallData = analytics.epochs_eval.map((epoch, idx) => ({
    epoch,
    'Top-10 Recall': analytics.test_topk[idx]?.toFixed(4),
  }))

  return (
    <div className="min-h-screen bg-gradient-to-b from-dark-950 to-dark-900 py-12 px-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-12">
          <h1 className="text-4xl font-bold text-white mb-3">Model Analytics</h1>
          <p className="text-white/60">Training metrics and performance insights</p>
        </div>

        {/* Key Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-12">
          <StatCard
            label="Best Test RMSE"
            value={analytics.best_test_rmse?.toFixed(4)}
            icon={<TrendingDown className="w-8 h-8" />}
          />
          <StatCard
            label="Final Test RMSE"
            value={analytics.final_test_rmse?.toFixed(4)}
            icon={<Zap className="w-8 h-8" />}
          />
          <StatCard
            label="Final Train RMSE"
            value={analytics.final_train_rmse?.toFixed(4)}
          />
          <StatCard
            label="Evaluation Points"
            value={analytics.epochs_eval.length}
          />
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* Training Loss Chart */}
          <div className="glass p-6">
            <h2 className="text-xl font-bold text-white mb-6">Training Loss Over Epochs</h2>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={lossData.slice(-50)} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="white/10" />
                <XAxis dataKey="epoch" stroke="white/40" />
                <YAxis stroke="white/40" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#020617',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '8px',
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="loss"
                  stroke="#06b6d4"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* RMSE Comparison Chart */}
          <div className="glass p-6">
            <h2 className="text-xl font-bold text-white mb-6">Train vs Test RMSE</h2>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={rmseData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="white/10" />
                <XAxis dataKey="epoch" stroke="white/40" />
                <YAxis stroke="white/40" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#020617',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '8px',
                  }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="Train RMSE"
                  stroke="#22d3ee"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="Test RMSE"
                  stroke="#06b6d4"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Top-10 Recall Chart */}
          <div className="glass p-6 lg:col-span-2">
            <h2 className="text-xl font-bold text-white mb-6">Top-10 Recall@K Over Epochs</h2>
            <ResponsiveContainer width="100%" height={300}>
              <ComposedChart data={recallData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="white/10" />
                <XAxis dataKey="epoch" stroke="white/40" />
                <YAxis stroke="white/40" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#020617',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '8px',
                  }}
                />
                <Bar dataKey="Top-10 Recall" fill="#06b6d4" radius={8} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Info Section */}
        <div className="glass p-8">
          <h2 className="text-xl font-bold text-white mb-4">Model Metrics Explained</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-sm">
            <div>
              <h3 className="text-neon-300 font-semibold mb-2">RMSE</h3>
              <p className="text-white/60">Root Mean Squared Error measures prediction accuracy. Lower values indicate better performance.</p>
            </div>
            <div>
              <h3 className="text-neon-300 font-semibold mb-2">Recall@K</h3>
              <p className="text-white/60">Fraction of relevant movies found in top-K recommendations. Higher values show better recommendation quality.</p>
            </div>
            <div>
              <h3 className="text-neon-300 font-semibold mb-2">Training Loss</h3>
              <p className="text-white/60">Mean Squared Error during training. Should generally decrease over epochs.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
