import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { getSettings, SETTINGS_UPDATED_EVENT } from '../lib/settings'
import toast from 'react-hot-toast'

const NAV = [
  { to: '/', label: '⬛ Dashboard' },
  { to: '/settings', label: '⚙ Settings' },
]

export default function Layout({ children }) {
  const location = useLocation()
  const [settings, setSettings] = useState(() => getSettings())

  useEffect(() => {
    const listener = (event) => {
      setSettings(event.detail || getSettings())
    }

    window.addEventListener(SETTINGS_UPDATED_EVENT, listener)
    return () => window.removeEventListener(SETTINGS_UPDATED_EVENT, listener)
  }, [])

  const handleLogout = async () => {
    await supabase.auth.signOut()
    window.localStorage.removeItem('yt_backend_api_key')
    toast.success('Logged out')
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#0f1117]">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-linear-to-r from-[#0f1117] via-[#1a1f2e] to-[#0f1117] backdrop-blur-xl border-b border-indigo-500/20 shadow-lg shadow-indigo-500/10 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2.5 group">
            <div className="relative">
              <div className="absolute inset-0 bg-linear-to-r from-indigo-500 to-purple-500 rounded-lg blur-md opacity-75 group-hover:opacity-100 transition duration-300"></div>
              <div className="relative bg-[#0f1117] rounded-lg p-1.5">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <polygon points="12,4 20,10 20,14 12,20 4,14 4,10" fill="url(#grad1)"/>
                  <defs>
                    <linearGradient id="grad1" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" style={{stopColor:'#fbbf24',stopOpacity:1}} />
                      <stop offset="100%" style={{stopColor:'#f59e0b',stopOpacity:1}} />
                    </linearGradient>
                  </defs>
                </svg>
              </div>
            </div>
            <span className="font-bold bg-linear-to-r from-indigo-300 via-purple-300 to-indigo-400 bg-clip-text text-transparent text-lg tracking-tight">YT AI</span>
          </div>
          <nav className="hidden md:flex gap-1">
            {NAV.map(({ to, label }) => {
              const active = location.pathname === to
              return (
                <Link
                  key={to}
                  to={to}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${active ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-400/30' : 'text-slate-400 hover:text-slate-200 hover:bg-[#1a2236]/50'}`}
                >
                  {label.split(' ').slice(1).join(' ')}
                </Link>
              )
            })}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {settings.autoUploadEnabled && (
            <div className="flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-linear-to-r from-emerald-500/10 to-teal-500/10 border border-emerald-400/40 shadow-lg shadow-emerald-500/5">
              <div className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse"></div>
              <span className="text-xs text-emerald-300 font-semibold tracking-tight">Auto-Upload Active</span>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="px-4 py-2 rounded-lg text-sm font-medium text-slate-300 hover:text-white bg-slate-700/30 hover:bg-slate-600/50 border border-slate-600/30 hover:border-slate-500/50 transition-all duration-200"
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
