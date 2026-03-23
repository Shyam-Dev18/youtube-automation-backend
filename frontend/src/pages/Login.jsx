import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import Spinner from '../components/Spinner'

export default function Login() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [apiKeyInput, setApiKeyInput] = useState('')

  const hasEnvApiKey = Boolean((import.meta.env.VITE_BACKEND_API_KEY || '').trim())

  useEffect(() => {
    let mounted = true

    supabase.auth.getSession().then(({ data }) => {
      if (!mounted) return
      if (data.session) {
        navigate('/dashboard', { replace: true })
      }
    })

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      if (session) {
        navigate('/dashboard', { replace: true })
      }
    })

    return () => {
      mounted = false
      subscription.unsubscribe()
    }
  }, [navigate])

  const handleLogin = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const { error: authError } = await supabase.auth.signInWithPassword({ email, password })
      if (authError) throw authError
      navigate('/dashboard', { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleApiKeyMode = () => {
    const value = apiKeyInput.trim()
    if (!value && !hasEnvApiKey) {
      setError('Please enter a backend API key')
      return
    }
    if (value) {
      window.localStorage.setItem('yt_backend_api_key', value)
    }
    navigate('/dashboard', { replace: true })
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-linear-to-br from-[#0f1117] via-[#1a1f2e] to-[#0f1117] px-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="relative inline-block mb-4">
            <div className="absolute inset-0 bg-linear-to-r from-indigo-500 to-purple-500 rounded-2xl blur-md opacity-75 w-14 h-14"></div>
            <div className="relative bg-[#0f1117] rounded-2xl p-3 w-14 h-14 flex items-center justify-center mx-auto">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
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
          <h1 className="text-2xl font-bold bg-linear-to-r from-indigo-300 via-purple-300 to-indigo-400 bg-clip-text text-transparent">YouTube AI</h1>
          <p className="text-slate-400 text-sm mt-1">Sign in to manage your uploads</p>
        </div>

        {/* Card */}
        <div className="bg-linear-to-br from-[#1a2236] to-[#161b27] border border-indigo-500/20 rounded-2xl p-8 shadow-2xl shadow-indigo-500/20">
          <form onSubmit={handleLogin} className="space-y-5">
            <div>
              <label className="block text-slate-300 text-sm font-semibold mb-2" htmlFor="email">Email Address</label>
              <input
                id="email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-100 rounded-lg px-4 py-2.5 text-sm outline-none transition-colors placeholder:text-slate-600"
                placeholder="you@example.com"
              />
            </div>
            <div>
              <label className="block text-slate-300 text-sm font-semibold mb-2" htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-100 rounded-lg px-4 py-2.5 text-sm outline-none transition-colors placeholder:text-slate-600"
                placeholder="••••••••"
              />
            </div>

            {error && (
              <div className="text-red-400 text-sm bg-linear-to-r from-red-500/10 to-orange-500/10 border border-red-500/30 rounded-lg px-4 py-3 font-medium">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-linear-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-2.5 rounded-lg transition-all duration-200 flex items-center justify-center gap-2 shadow-lg shadow-indigo-500/30"
            >
              {loading ? <><Spinner size="sm" /> Signing in…</> : '🚀 Sign In'}
            </button>
          </form>

          <div className="my-5 border-t border-slate-700/40" />

          <div className="space-y-3">
            <p className="text-slate-400 text-xs">Standalone backend mode (API key)</p>
            {!hasEnvApiKey && (
              <input
                type="password"
                value={apiKeyInput}
                onChange={(e) => setApiKeyInput(e.target.value)}
                className="w-full bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-100 rounded-lg px-4 py-2.5 text-sm outline-none transition-colors placeholder:text-slate-600"
                placeholder="Enter backend API key"
              />
            )}
            <button
              type="button"
              onClick={handleApiKeyMode}
              className="w-full bg-slate-700/50 hover:bg-slate-600/60 text-slate-100 font-semibold py-2.5 rounded-lg transition-all duration-200"
            >
              Continue With Backend API Key
            </button>
          </div>
        </div>

        <p className="text-center text-slate-600 text-xs mt-6">
          Personal automation tool — contact your admin to reset passwords
        </p>
      </div>
    </div>
  )
}
