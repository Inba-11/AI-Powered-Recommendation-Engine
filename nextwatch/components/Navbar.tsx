'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { Film, Home, BarChart3, Compass, Settings } from 'lucide-react'
import { ROUTES } from '@/lib/config'

const MENU_ITEMS = [
  { href: ROUTES.home, label: 'Home', icon: Home },
  { href: ROUTES.recommendations, label: 'Recommendations', icon: Film },
  { href: ROUTES.analytics, label: 'Analytics', icon: BarChart3 },
  { href: ROUTES.discovery, label: 'Discovery', icon: Compass },
  { href: ROUTES.settings, label: 'Settings', icon: Settings },
]

export default function Navbar() {
  const pathname = usePathname()

  return (
    <nav className="sticky top-0 z-50 bg-dark-900/80 backdrop-blur-lg border-b border-white/10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link href={ROUTES.home} className="flex items-center gap-2 group">
            <div className="w-8 h-8 bg-gradient-to-br from-neon-400 to-neon-600 rounded-lg flex items-center justify-center">
              <Film className="w-5 h-5 text-dark-900 font-bold" />
            </div>
            <span className="text-xl font-black text-white group-hover:text-neon-300 transition-colors">
              NextWatch
            </span>
          </Link>

          {/* Menu */}
          <div className="hidden md:flex items-center gap-1">
            {MENU_ITEMS.map((item) => {
              const Icon = item.icon
              const isActive = pathname === item.href
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-all ${
                    isActive
                      ? 'bg-neon-500/20 text-neon-300 border border-neon-400/30'
                      : 'text-white/60 hover:text-white hover:bg-white/5'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span className="text-sm font-medium">{item.label}</span>
                </Link>
              )
            })}
          </div>

          {/* Mobile Menu Button */}
          <div className="md:hidden">
            <details className="group">
              <summary className="cursor-pointer p-2 hover:bg-white/5 rounded-lg transition-colors">
                <div className="w-5 h-5 flex flex-col justify-around gap-1">
                  <span className="block w-5 h-0.5 bg-white transition-all group-open:rotate-45 group-open:translate-y-2" />
                  <span className="block w-5 h-0.5 bg-white transition-all group-open:opacity-0" />
                  <span className="block w-5 h-0.5 bg-white transition-all group-open:-rotate-45 group-open:-translate-y-2" />
                </div>
              </summary>
              <div className="absolute right-0 mt-2 w-48 bg-dark-800 border border-white/10 rounded-lg overflow-hidden shadow-xl">
                {MENU_ITEMS.map((item) => {
                  const Icon = item.icon
                  const isActive = pathname === item.href
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={`flex items-center gap-3 px-4 py-3 transition-all ${
                        isActive
                          ? 'bg-neon-500/20 text-neon-300'
                          : 'text-white/60 hover:text-white hover:bg-white/5'
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                      <span className="text-sm font-medium">{item.label}</span>
                    </Link>
                  )
                })}
              </div>
            </details>
          </div>
        </div>
      </div>
    </nav>
  )
}
