import type { Metadata } from 'next'
import './globals.css'
import Navbar from '@/components/Navbar'

export const metadata: Metadata = {
  title: 'NextWatch - AI Movie Recommendations',
  description: 'Discover movies tailored to your taste using advanced AI',
  icons: {
    icon: '/favicon.ico',
  },
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="bg-dark-950 text-white">
        <Navbar />
        <main className="min-h-screen">
          {children}
        </main>
        
        {/* Footer */}
        <footer className="border-t border-white/10 bg-dark-950/50 py-8">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex flex-col sm:flex-row items-center justify-between">
              <p className="text-white/50 text-sm">
                © 2026 NextWatch. Powered by AI & Matrix Factorization.
              </p>
              <div className="flex items-center gap-4 mt-4 sm:mt-0">
                <a href="#" className="text-white/50 hover:text-white text-sm transition-colors">
                  Docs
                </a>
                <a href="#" className="text-white/50 hover:text-white text-sm transition-colors">
                  GitHub
                </a>
                <a href="#" className="text-white/50 hover:text-white text-sm transition-colors">
                  Contact
                </a>
              </div>
            </div>
          </div>
        </footer>
      </body>
    </html>
  )
}
