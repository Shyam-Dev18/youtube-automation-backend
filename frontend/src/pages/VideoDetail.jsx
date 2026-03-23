import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { useVideo } from '../hooks/useVideo'
import { getSettings } from '../lib/settings'
import Layout from '../components/Layout'
import StatusBadge from '../components/StatusBadge'
import Spinner from '../components/Spinner'
import ErrorBanner from '../components/ErrorBanner'

function fmtDate(dt) {
  if (!dt) return '—'
  try { return new Date(dt).toLocaleString() } catch { return dt }
}

function TagInput({ value, onChange }) {
  const [input, setInput] = useState('')

  const addTag = (raw) => {
    const newTags = raw.split(',').map((t) => t.trim()).filter(Boolean)
    const merged = [...new Set([...value, ...newTags])]
    onChange(merged)
    setInput('')
  }

  const removeTag = (tag) => onChange(value.filter((t) => t !== tag))

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-1.5 min-h-9">
        {value.map((tag) => (
          <span key={tag} className="inline-flex items-center gap-1 px-2.5 py-1 bg-indigo-900/30 text-indigo-300 rounded text-xs border border-indigo-700/30">
            #{tag}
            <button onClick={() => removeTag(tag)} className="text-indigo-400 hover:text-indigo-200 ml-0.5">×</button>
          </span>
        ))}
      </div>
      <input
        type="text"
        placeholder="Add tags (comma-separated, press Enter)"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); addTag(input) } }}
        onBlur={() => { if (input.trim()) addTag(input) }}
        className="w-full bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none placeholder:text-slate-600 transition-colors"
      />
    </div>
  )
}

export default function VideoDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const settings = getSettings()
  const {
    video,
    loading,
    saving,
    uploading,
    sanitizing,
    rewriting,
    error,
    reload,
    saveVideo,
    triggerUpload,
    cancelUpload,
    retryUpload,
    sanitize,
    rewriteWithAI,
    deleteVideo,
  } = useVideo(id)

  const [draft, setDraft] = useState({
    videoId: null,
    title: '',
    description: '',
    tags: [],
  })
  const [dirty, setDirty] = useState(false)

  if (video && draft.videoId !== video.id) {
    setDraft({
      videoId: video.id,
      title: video.title || '',
      description: video.description || '',
      tags: video.tags || [],
    })
    if (dirty) setDirty(false)
  }

  const handleSave = async () => {
    const updates = {}
    if (draft.title !== video.title) updates.title = draft.title
    if (draft.description !== video.description) updates.description = draft.description
    const tagsChanged = JSON.stringify(draft.tags) !== JSON.stringify(video.tags)
    if (tagsChanged) updates.tags = draft.tags
    if (!Object.keys(updates).length) { toast('No changes to save'); return }
    try {
      await saveVideo(updates)
      toast.success('Metadata saved')
      setDirty(false)
    } catch { toast.error('Failed to save') }
  }

  const handleSanitize = async () => {
    try {
      await sanitize(settings.defaultExtraTags, settings.defaultExtraDescription)
      toast.success('Metadata sanitized and saved')
    } catch (err) { toast.error(err.message) }
  }

  const handleRewrite = async () => {
    try {
      await rewriteWithAI()
      toast.success('Gemini rewrite applied and saved')
    } catch (err) {
      toast.error(err.message)
    }
  }

  const handleUpload = async () => {
    try {
      const result = await triggerUpload()
      const msg = result?.message || 'Upload started!'
      toast.success(msg)
    } catch (err) { toast.error(err.message) }
  }

  const handleCancelUpload = async () => {
    try {
      const result = await cancelUpload()
      toast.success(result?.message || 'Upload cancelled')
    } catch (err) {
      toast.error(err.message)
    }
  }

  const handleRetryUpload = async () => {
    try {
      const result = await retryUpload()
      toast.success(result?.message || 'Upload reset for retry')
    } catch (err) {
      toast.error(err.message)
    }
  }

  const canUpload = video && !video.youtube_video_id && !['uploading', 'uploaded'].includes(video.status)
  const isCompleted = video?.status === 'uploaded'
  const isEditable = video?.status !== 'uploaded'
  const canDelete = video && !['uploading', 'uploaded'].includes(video.status)

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete this video? This action cannot be undone.')) {
      return
    }
    try {
      await deleteVideo()
      toast.success('Video deleted')
      navigate('/')
    } catch (err) {
      toast.error(err.message)
    }
  }

  if (loading) {
    return (
      <Layout>
        <div className="flex items-center justify-center py-20"><Spinner size="lg" /></div>
      </Layout>
    )
  }

  if (!video && !loading) {
    return (
      <Layout>
        <div className="text-center py-20 text-slate-400">
          <p className="text-4xl mb-3">🔍</p>
          <p>Video not found</p>
          <button onClick={() => navigate('/')} className="mt-4 text-indigo-400 hover:underline text-sm">← Back to Dashboard</button>
        </div>
      </Layout>
    )
  }

  return (
    <Layout>
      {/* Header */}
      <div className="flex items-start justify-between gap-4 mb-6 bg-linear-to-r from-[#1a2236]/50 to-[#161b27]/30 rounded-xl px-5 py-4 border border-indigo-500/10">
        <div>
          <button onClick={() => navigate('/')} className="text-slate-500 hover:text-slate-300 text-sm mb-2 block transition-colors">← Dashboard</button>
          <h2 className="text-xl font-bold bg-linear-to-r from-slate-100 to-slate-300 bg-clip-text text-transparent leading-snug">{video?.title || 'Untitled Video'}</h2>
        </div>
        <StatusBadge status={video?.status} />
      </div>

      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Editor */}
        <div className="lg:col-span-2 space-y-5">
          <div className="bg-linear-to-br from-[#1a2236] to-[#161b27] border border-indigo-500/20 rounded-2xl p-6 space-y-5 shadow-lg shadow-indigo-500/5">
            {!isEditable && (
              <div className="bg-linear-to-r from-amber-500/10 to-orange-500/10 border border-amber-500/30 rounded-lg p-3 mb-3">
                <p className="text-amber-400 text-xs font-semibold">⚠ This video has been uploaded and cannot be edited.</p>
              </div>
            )}
            <h3 className="text-slate-200 font-semibold text-sm uppercase tracking-wider">Metadata</h3>

            {/* Title */}
            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-semibold">Title <span className="text-slate-600">(max 100 chars)</span></label>
              <input
                type="text"
                value={draft.title}
                maxLength={100}
                disabled={!isEditable}
                onChange={(e) => {
                  setDraft((prev) => ({ ...prev, title: e.target.value }))
                  setDirty(true)
                }}
                className="w-full bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-100 rounded-lg px-4 py-2.5 text-sm outline-none disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              />
              <p className={`text-xs mt-1 text-right ${draft.title.length > 90 ? 'text-amber-400' : 'text-slate-600'}`}>{draft.title.length}/100</p>
            </div>

            {/* Description */}
            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-semibold">Description <span className="text-slate-600">(max 5000 chars)</span></label>
              <textarea
                rows={8}
                value={draft.description}
                maxLength={5000}
                disabled={!isEditable}
                onChange={(e) => {
                  setDraft((prev) => ({ ...prev, description: e.target.value }))
                  setDirty(true)
                }}
                className="w-full bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-100 rounded-lg px-4 py-2.5 text-sm outline-none resize-y font-mono disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              />
              <p className={`text-xs mt-1 text-right ${draft.description.length > 4800 ? 'text-amber-400' : 'text-slate-600'}`}>{draft.description.length}/5000</p>
            </div>

            {/* Tags */}
            <div>
              <label className="block text-slate-400 text-xs mb-1.5 font-semibold">Tags</label>
              {!isEditable ? (
                <div className="flex flex-wrap gap-1.5">
                  {draft.tags.map((tag) => (
                    <span key={tag} className="inline-flex items-center gap-1 px-2.5 py-1 bg-indigo-900/30 text-indigo-300 rounded text-xs border border-indigo-700/30">
                      #{tag}
                    </span>
                  ))}
                </div>
              ) : (
                <TagInput
                  value={draft.tags}
                  onChange={(t) => {
                    setDraft((prev) => ({ ...prev, tags: t }))
                    setDirty(true)
                  }}
                />
              )}
            </div>

            {/* Action buttons */}
            <div className="flex flex-wrap gap-3 pt-2 border-t border-slate-700/40">
              {isEditable && (
                <>
                  <button
                    onClick={handleSave}
                    disabled={saving || !dirty}
                    className="px-5 py-2 bg-linear-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 disabled:opacity-50 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-lg transition-all duration-200 flex items-center gap-2 shadow-lg shadow-indigo-500/30"
                  >
                    {saving ? <><Spinner size="sm" /> Saving…</> : '💾 Save Changes'}
                  </button>

                  <button
                    onClick={handleSanitize}
                    disabled={sanitizing}
                    className="px-5 py-2 bg-slate-700/60 hover:bg-slate-600/60 disabled:opacity-50 text-slate-200 text-sm font-semibold rounded-lg transition-all duration-200 flex items-center gap-2 border border-slate-600/30"
                  >
                    {sanitizing ? <><Spinner size="sm" /> Sanitizing…</> : '✨ Sanitize & Append'}
                  </button>

                  <button
                    onClick={handleRewrite}
                    disabled={rewriting}
                    className="px-5 py-2 bg-linear-to-r from-violet-600 to-purple-600 hover:from-violet-500 hover:to-purple-500 disabled:opacity-50 text-white text-sm font-semibold rounded-lg transition-all duration-200 flex items-center gap-2 shadow-lg shadow-violet-500/30"
                  >
                    {rewriting ? <><Spinner size="sm" /> Rewriting…</> : '🤖 Rewrite With Gemini'}
                  </button>
                </>
              )}
              {canDelete && (
                <button
                  onClick={handleDelete}
                  disabled={saving}
                  className="px-5 py-2 bg-red-700/60 hover:bg-red-600/60 disabled:opacity-50 text-red-100 text-sm font-semibold rounded-lg transition-all duration-200 flex items-center gap-2 ml-auto border border-red-600/30"
                >
                  {saving ? <><Spinner size="sm" /> Deleting…</> : '🗑 Delete Video'}
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          {/* Upload Control */}
          <div className="bg-linear-to-br from-[#1a2236] to-[#161b27] border border-indigo-500/20 rounded-2xl p-5 shadow-lg shadow-indigo-500/5">
            <h3 className="text-slate-200 font-semibold text-sm uppercase tracking-wider mb-4">Upload Control</h3>
            {isCompleted && video.youtube_video_id ? (
              <div className="space-y-2">
                <p className="text-emerald-400 text-sm font-semibold">✓ Uploaded to YouTube</p>
                <a
                  href={`https://www.youtube.com/watch?v=${video.youtube_video_id}`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 text-indigo-400 hover:text-indigo-300 text-sm font-semibold underline"
                >
                  ▶ View on YouTube ↗
                </a>
              </div>
            ) : video?.status === 'uploading' ? (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-indigo-300 text-sm font-semibold">
                  <Spinner size="sm" /> Upload in progress…
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={reload}
                    disabled={loading}
                    className="flex-1 px-3 py-2 rounded-lg bg-slate-700/60 hover:bg-slate-600/60 text-slate-200 text-sm font-semibold disabled:opacity-50 border border-slate-600/30 transition-all"
                  >
                    Refresh
                  </button>
                  <button
                    onClick={handleCancelUpload}
                    disabled={uploading}
                    className="flex-1 px-3 py-2 rounded-lg bg-red-700/60 hover:bg-red-600/60 text-red-100 text-sm font-semibold disabled:opacity-50 border border-red-600/30 transition-all"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <button
                onClick={handleUpload}
                disabled={!canUpload || uploading}
                className="w-full bg-linear-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-2.5 rounded-lg text-sm transition-all duration-200 flex items-center justify-center gap-2 shadow-lg shadow-emerald-500/30"
              >
                {uploading ? <><Spinner size="sm" /> Queueing…</> : '🚀 Approve & Upload'}
              </button>
            )}
            {video?.status === 'failed' || video?.status === 'cancelled' ? (
              <div className="mt-3 pt-3 border-t border-slate-700/40">
                <button
                  onClick={handleRetryUpload}
                  disabled={uploading}
                  className="w-full bg-linear-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500 disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg text-sm transition-all duration-200 flex items-center justify-center gap-2 shadow-lg shadow-amber-500/30"
                >
                  {uploading ? <><Spinner size="sm" /> Retrying…</> : '🔄 Retry Upload'}
                </button>
              </div>
            ) : null}
            {!canUpload && !isCompleted && video?.status !== 'uploading' && (
              <p className="text-slate-500 text-xs mt-2">Cannot upload in <code className="text-slate-400 font-mono">{video?.status}</code> state.</p>
            )}
          </div>

          {/* Telemetry */}
          <div className="bg-linear-to-br from-[#1a2236] to-[#161b27] border border-indigo-500/20 rounded-2xl p-5 space-y-3 shadow-lg shadow-indigo-500/5">
            <h3 className="text-slate-200 font-semibold text-sm uppercase tracking-wider">Details</h3>
            {[
              ['Drive File ID', video?.drive_file_id],
              ['YouTube ID', video?.youtube_video_id],
              ['Created', fmtDate(video?.created_at)],
              ['Updated', fmtDate(video?.updated_at)],
              ['Upload Started', fmtDate(video?.upload_started_at)],
              ['Upload Completed', fmtDate(video?.upload_completed_at)],
            ].map(([label, val]) => (
              <div key={label}>
                <p className="text-slate-500 text-xs font-semibold">{label}</p>
                <p className="text-slate-300 text-sm font-mono break-all">{val || '—'}</p>
              </div>
            ))}
            {video?.last_error && (
              <div>
                <p className="text-red-400 text-xs font-semibold">Last Error</p>
                <p className="text-red-300 text-xs font-mono mt-1 bg-red-900/20 p-2 rounded border border-red-700/20">{video.last_error}</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </Layout>
  )
}
