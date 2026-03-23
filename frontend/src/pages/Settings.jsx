import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { fetchAppSettings, updateAppSettings } from '../lib/api'
import {
  fromBackendSettings,
  getSettings,
  saveSettings,
  toBackendSettings,
} from '../lib/settings'
import Layout from '../components/Layout'

export default function Settings() {
  const [form, setForm] = useState(() => getSettings())
  const [loadingRemote, setLoadingRemote] = useState(true)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let mounted = true

    const load = async () => {
      setLoadingRemote(true)
      try {
        const remote = await fetchAppSettings()
        const normalized = fromBackendSettings(remote)
        if (mounted) {
          setForm(normalized)
          saveSettings(normalized)
        }
      } catch (err) {
        if (mounted) {
          toast.error(err.message || 'Failed to load backend settings, using local cache')
        }
      } finally {
        if (mounted) {
          setLoadingRemote(false)
        }
      }
    }

    load()
    return () => {
      mounted = false
    }
  }, [])

  const handleChange = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  const handleToggleAutoUpload = () => {
    const next = { ...form, autoUploadEnabled: !form.autoUploadEnabled }
    setForm(next)
    saveSettings(next)
    toast.success(`Auto-upload ${next.autoUploadEnabled ? 'enabled' : 'disabled'}`)
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = toBackendSettings(form)
      const updated = await updateAppSettings(payload)
      const normalized = fromBackendSettings(updated)
      setForm(normalized)
      saveSettings(normalized)
      toast.success('Settings saved to backend')
    } catch (err) {
      saveSettings(form)
      toast.error(err.message || 'Failed to save backend settings; local cache updated')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Layout>
      <div className="max-w-2xl">
        <div className="mb-6 bg-linear-to-r from-[#1a2236]/50 to-[#161b27]/30 rounded-xl px-5 py-4 border border-indigo-500/10">
          <h2 className="text-2xl font-bold bg-linear-to-r from-slate-100 to-slate-300 bg-clip-text text-transparent">Settings</h2>
          <p className="text-slate-400 text-sm mt-1">
            {loadingRemote ? 'Syncing from backend…' : 'Synced with backend settings API (local cache fallback)'}
          </p>
        </div>

        <form onSubmit={handleSave} className="space-y-5">
          {/* Auto Upload */}
          <div className="bg-linear-to-br from-[#1a2236] to-[#161b27] border border-indigo-500/20 rounded-2xl p-6 space-y-4 shadow-lg shadow-indigo-500/5">
            <h3 className="text-slate-200 font-semibold text-sm uppercase tracking-wider">Upload Mode</h3>

            <label className="flex items-center justify-between cursor-pointer">
              <div>
                <p className="text-slate-200 text-sm font-medium">Auto-Upload Mode</p>
                <p className="text-slate-500 text-xs mt-0.5">
                  Automatically process and upload new videos. Applies metadata (sanitize, append, Gemini rewrite), then uploads to YouTube.
                </p>
              </div>
              <div
                onClick={handleToggleAutoUpload}
                className={`relative w-11 h-6 rounded-full transition-all duration-200 cursor-pointer shadow-md ${form.autoUploadEnabled ? 'bg-linear-to-r from-indigo-600 to-purple-600 shadow-indigo-500/30' : 'bg-slate-700 shadow-slate-800'}`}
              >
                <span
                  className={`absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transform transition-transform duration-200 ${form.autoUploadEnabled ? 'translate-x-5' : 'translate-x-0.5'}`}
                />
              </div>
            </label>

            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-semibold">
                Poll Interval (seconds) — 5 min default
              </label>
              <input
                type="number"
                min={60}
                max={3600}
                value={form.pollIntervalSeconds}
                onChange={(e) => handleChange('pollIntervalSeconds', parseInt(e.target.value) || 300)}
                className="bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none w-32 transition-colors"
              />
              <p className="text-xs text-slate-500 mt-1">60 seconds (1 min) to 3600 seconds (1 hour)</p>
            </div>
          </div>

          {/* Video Privacy */}
          <div className="bg-linear-to-br from-[#1a2236] to-[#161b27] border border-indigo-500/20 rounded-2xl p-6 space-y-4 shadow-lg shadow-indigo-500/5">
            <h3 className="text-slate-200 font-semibold text-sm uppercase tracking-wider">YouTube Video Privacy</h3>
            <p className="text-slate-500 text-xs">Default privacy level for all uploaded videos</p>

            <div className="space-y-3">
              {[
                { value: 'private', label: '🔒 Private', desc: 'Only you can view on YouTube (recommendation: watch time builds faster as private)' },
                { value: 'unlisted', label: '🔗 Unlisted', desc: 'Anyone with the link can view, but not discoverable' },
                { value: 'public', label: '🌍 Public', desc: 'Anyone can find and view on YouTube' },
              ].map((option) => (
                <label key={option.value} className="flex items-start gap-3 cursor-pointer p-3 rounded-lg border border-slate-700/30 hover:border-slate-600/50 hover:bg-slate-800/20 transition-all">
                  <input
                    type="radio"
                    name="videoPrivacy"
                    value={option.value}
                    checked={form.videoPrivacy === option.value}
                    onChange={(e) => handleChange('videoPrivacy', e.target.value)}
                    className="mt-1"
                  />
                  <div>
                    <p className="text-slate-200 text-sm font-medium">{option.label}</p>
                    <p className="text-slate-500 text-xs">{option.desc}</p>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {/* Default Metadata */}
          <div className="bg-linear-to-br from-[#1a2236] to-[#161b27] border border-indigo-500/20 rounded-2xl p-6 space-y-4 shadow-lg shadow-indigo-500/5">
            <h3 className="text-slate-200 font-semibold text-sm uppercase tracking-wider">Auto-Metadata Processing</h3>
            <p className="text-slate-500 text-xs">Applied automatically during auto-upload. Used for sanitize, append, and Gemini rewrite operations.</p>

            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-semibold">Default Extra Tags</label>
              <input
                type="text"
                placeholder="tag1, tag2, tutorial"
                value={form.defaultExtraTags}
                onChange={(e) => handleChange('defaultExtraTags', e.target.value)}
                className="w-full bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none placeholder:text-slate-600 transition-colors"
              />
            </div>

            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-semibold">Default Extra Description</label>
              <textarea
                rows={4}
                placeholder="Follow me on socials…&#10;📸 Instagram: @handle"
                value={form.defaultExtraDescription}
                onChange={(e) => handleChange('defaultExtraDescription', e.target.value)}
                className="w-full bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none resize-y placeholder:text-slate-600 transition-colors"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="w-full bg-linear-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white font-semibold py-2.5 rounded-lg transition-all duration-200 shadow-lg shadow-indigo-500/30"
          >
            {saving ? 'Saving…' : '💾 Save Settings'}
          </button>
        </form>
      </div>
    </Layout>
  )
}
