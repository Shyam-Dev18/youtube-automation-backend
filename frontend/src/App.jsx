import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { supabase } from './lib/supabase'
import { useAutoUpload } from './hooks/useAutoUpload'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import VideoDetail from './pages/VideoDetail'
import Settings from './pages/Settings'
import Spinner from './components/Spinner'

const hasApiKeyMode = () => {
  const envKey = import.meta.env.VITE_BACKEND_API_KEY
  try {
    const localKey = window.localStorage.getItem('yt_backend_api_key')
    return Boolean((envKey || localKey || '').trim())
  } catch {
    return Boolean((envKey || '').trim())
  }
}

function AuthGate({ children }) {
  const [session, setSession] = useState(undefined) // undefined = loading

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session)
    })
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session)
    })
    return () => subscription.unsubscribe()
  }, [])

  if (session === undefined) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0f1117]">
        <Spinner size="lg" />
      </div>
    )
  }

  if (!session && hasApiKeyMode()) return children
  if (!session) return <Navigate to="/login" replace />
  return children
}

function AutoUploadRunner() {
  useAutoUpload()
  return null
}

export default function App() {
  return (
    <BrowserRouter>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: '#1a2236',
            color: '#f1f5f9',
            border: '1px solid #2a3448',
            borderRadius: '12px',
            fontSize: '0.875rem',
          },
          success: { iconTheme: { primary: '#10b981', secondary: '#fff' } },
          error: { iconTheme: { primary: '#ef4444', secondary: '#fff' } },
        }}
      />

      <Routes>
        <Route path="/login" element={<Login />} />

        <Route
          path="/*"
          element={
            <AuthGate>
              <AutoUploadRunner />
              <Routes>
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/video/:id" element={<VideoDetail />} />
                <Route path="/settings" element={<Settings />} />
                <Route path="*" element={<Navigate to="/dashboard" replace />} />
              </Routes>
            </AuthGate>
          }
        />
      </Routes>
    </BrowserRouter>
  )
}
