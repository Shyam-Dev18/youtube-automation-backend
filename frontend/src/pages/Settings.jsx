import { useState } from 'react'
import toast from 'react-hot-toast'
import { getSettings, saveSettings } from '../lib/settings'
import Layout from '../components/Layout'

export default function Settings() {
  const [form, setForm] = useState(() => getSettings())

  const handleChange = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  const handleToggleAutoUpload = () => {
    const next = { ...form, autoUploadEnabled: !form.autoUploadEnabled }
    setForm(next)
    saveSettings(next)
    toast.success(`Auto-upload ${next.autoUploadEnabled ? 'enabled' : 'disabled'}`)
  }

  const handleSave = (e) => {
    e.preventDefault()
    saveSettings(form)
    toast.success('Settings saved')
  }

  return (
    <Layout>
      <div className="max-w-xl">
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-slate-100">Settings</h2>
          <p className="text-slate-400 text-sm mt-1">Stored locally in your browser</p>
        </div>

        <form onSubmit={handleSave} className="space-y-5">
          {/* Auto Upload */}
          <div className="bg-[#1a2236] border border-[#2a3448] rounded-xl p-6 space-y-4">
            <h3 className="text-slate-200 font-semibold text-sm uppercase tracking-wider">Upload Mode</h3>

            <label className="flex items-center justify-between cursor-pointer">
              <div>
                <p className="text-slate-200 text-sm font-medium">Auto-Upload Mode</p>
                <p className="text-slate-500 text-xs mt-0.5">
                  Automatically trigger upload when a video reaches <code className="text-slate-400">ready_to_upload</code>
                </p>
              </div>
              <div
                onClick={handleToggleAutoUpload}
                className={`relative w-11 h-6 rounded-full transition-colors cursor-pointer ${form.autoUploadEnabled ? 'bg-indigo-600' : 'bg-slate-700'}`}
              >
                <span
                  className={`absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transform transition-transform ${form.autoUploadEnabled ? 'translate-x-5' : 'translate-x-0.5'}`}
                />
              </div>
            </label>

            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-medium">
                Poll Interval (seconds)
              </label>
              <input
                type="number"
                min={5}
                max={300}
                value={form.pollIntervalSeconds}
                onChange={(e) => handleChange('pollIntervalSeconds', parseInt(e.target.value) || 10)}
                className="bg-[#0f1117] border border-[#2a3448] focus:border-indigo-500 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none w-32"
              />
            </div>
          </div>

          {/* Default Metadata */}
          <div className="bg-[#1a2236] border border-[#2a3448] rounded-xl p-6 space-y-4">
            <h3 className="text-slate-200 font-semibold text-sm uppercase tracking-wider">Default Append Metadata</h3>
            <p className="text-slate-500 text-xs">Used automatically when clicking "Sanitize &amp; Append" in the video editor.</p>

            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-medium">Default Extra Tags</label>
              <input
                type="text"
                placeholder="tag1, tag2, tutorial"
                value={form.defaultExtraTags}
                onChange={(e) => handleChange('defaultExtraTags', e.target.value)}
                className="w-full bg-[#0f1117] border border-[#2a3448] focus:border-indigo-500 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none placeholder:text-slate-600"
              />
            </div>

            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-medium">Default Extra Description</label>
              <textarea
                rows={4}
                placeholder="Follow me on socials…&#10;📸 Instagram: @handle"
                value={form.defaultExtraDescription}
                onChange={(e) => handleChange('defaultExtraDescription', e.target.value)}
                className="w-full bg-[#0f1117] border border-[#2a3448] focus:border-indigo-500 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none resize-y placeholder:text-slate-600"
              />
            </div>
          </div>

          <button
            type="submit"
            className="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-medium py-2.5 rounded-lg transition-colors"
          >
            💾 Save Settings
          </button>
        </form>
      </div>
    </Layout>
  )
}
