import { Link, useLocation } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { getSettings } from '../lib/settings'
import toast from 'react-hot-toast'

const NAV = [
  { to: '/', label: '⬛ Dashboard' },
  { to: '/settings', label: '⚙ Settings' },
]

export default function Layout({ children }) {
  const location = useLocation()
  const settings = getSettings()

  const handleLogout = async () => {
    await supabase.auth.signOut()
    toast.success('Logged out')
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#0f1117]">
      {/* Header */}
      <header className="border-b border-[#2a3448] px-6 py-3 flex items-center justify-between sticky top-0 z-50 bg-[#0f1117]/95 backdrop-blur">
        <div className="flex items-center gap-6">
          <span className="text-indigo-400 font-bold text-lg tracking-tight">🎬 YT Automation</span>
          <nav className="flex gap-1">
            {NAV.map(({ to, label }) => {
              const active = location.pathname === to
              return (
                <Link
                  key={to}
                  to={to}
                  className={`px-3 py-1.5 rounded-lg text-sm transition-colors ${active ? 'bg-indigo-600/20 text-indigo-300 font-medium' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'}`}
                >
                  {label}
                </Link>
              )
            })}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {settings.autoUploadEnabled && (
            <span className="flex items-center gap-1.5 text-xs text-green-400 bg-green-900/30 px-2.5 py-1 rounded-full border border-green-700/30">
              <span className="w-1.5 h-1.5 bg-green-400 rounded-full animate-pulse" />
              Auto-Upload On
            </span>
          )}
          <button
            onClick={handleLogout}
            className="text-slate-400 hover:text-slate-200 text-sm transition-colors"
          >
            Sign Out
          </button>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 px-6 py-8 max-w-6xl mx-auto w-full">
        {children}
      </main>
    </div>
  )
}
