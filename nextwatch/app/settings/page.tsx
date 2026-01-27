'use client'

import { Code2, Database, Zap } from 'lucide-react'

export default function SettingsPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-dark-950 to-dark-900 py-12 px-4">
      <div className="max-w-2xl mx-auto">
        <div className="mb-12">
          <h1 className="text-4xl font-bold text-white mb-3">Settings</h1>
          <p className="text-white/60">Learn more about NextWatch</p>
        </div>

        <div className="space-y-6">
          {/* About Section */}
          <div className="glass p-8">
            <h2 className="text-2xl font-bold text-white mb-4">About NextWatch</h2>
            <p className="text-white/60 mb-4">
              NextWatch is an AI-powered movie recommendation system that uses collaborative filtering and matrix factorization to provide personalized movie suggestions based on your viewing patterns and preferences.
            </p>
            <div className="space-y-3 text-sm">
              <div className="flex items-start gap-3">
                <span className="text-neon-300 font-semibold min-w-24">Version:</span>
                <span className="text-white/60">1.0.0</span>
              </div>
              <div className="flex items-start gap-3">
                <span className="text-neon-300 font-semibold min-w-24">Model:</span>
                <span className="text-white/60">PyTorch Matrix Factorization</span>
              </div>
              <div className="flex items-start gap-3">
                <span className="text-neon-300 font-semibold min-w-24">Dataset:</span>
                <span className="text-white/60">MovieLens 100K (943 users, 1,682 movies)</span>
              </div>
            </div>
          </div>

          {/* Technical Details */}
          <div className="glass p-8">
            <h2 className="text-2xl font-bold text-white mb-6">Features & Technology</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="space-y-3">
                <div className="flex items-center gap-3">
                  <Code2 className="w-5 h-5 text-neon-400" />
                  <h3 className="text-neon-300 font-semibold">Smart Recommendations</h3>
                </div>
                <p className="text-white/60 text-sm">Collaborative filtering powered by neural embeddings</p>
              </div>
              <div className="space-y-3">
                <div className="flex items-center gap-3">
                  <Database className="w-5 h-5 text-neon-400" />
                  <h3 className="text-neon-300 font-semibold">Similarity Search</h3>
                </div>
                <p className="text-white/60 text-sm">Embedding-based semantic search for users and movies</p>
              </div>
              <div className="space-y-3">
                <div className="flex items-center gap-3">
                  <Zap className="w-5 h-5 text-neon-400" />
                  <h3 className="text-neon-300 font-semibold">Real-time Analytics</h3>
                </div>
                <p className="text-white/60 text-sm">Interactive dashboards with training metrics</p>
              </div>
            </div>
          </div>

          {/* ML Details */}
          <div className="glass p-8">
            <h2 className="text-2xl font-bold text-white mb-4">Machine Learning Details</h2>
            <ul className="space-y-2 text-white/60 text-sm">
              <li>✓ 50-dimensional embedding space for users and movies</li>
              <li>✓ Early stopping to prevent overfitting</li>
              <li>✓ Dropout regularization (20%)</li>
              <li>✓ Adam optimizer with learning rate decay</li>
              <li>✓ Test RMSE: 0.23 (excellent)</li>
            </ul>
          </div>

          {/* Stack */}
          <div className="glass p-8">
            <h2 className="text-2xl font-bold text-white mb-4">Tech Stack</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
              <div>
                <h3 className="text-neon-300 font-semibold mb-2">Backend</h3>
                <ul className="space-y-1 text-white/60">
                  <li>• Python 3.11+</li>
                  <li>• PyTorch 2.0+</li>
                  <li>• Flask 3.0</li>
                  <li>• Pandas & NumPy</li>
                </ul>
              </div>
              <div>
                <h3 className="text-neon-300 font-semibold mb-2">Frontend</h3>
                <ul className="space-y-1 text-white/60">
                  <li>• Next.js 14</li>
                  <li>• React 18</li>
                  <li>• Tailwind CSS</li>
                  <li>• Recharts</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
