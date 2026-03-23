import { useState, useMemo } from 'react'
import toast from 'react-hot-toast'
import { useVideos } from '../hooks/useVideos'
import { createVideo } from '../lib/api'
import VideoCard from '../components/VideoCard'
import Spinner from '../components/Spinner'
import ErrorBanner from '../components/ErrorBanner'
import Pagination from '../components/Pagination'
import Layout from '../components/Layout'

const STATUSES = [
  { key: 'all', label: 'All' },
  { key: 'pending_review', label: 'Pending' },
  { key: 'ready_to_upload', label: 'Ready' },
  { key: 'uploading', label: 'Uploading' },
  { key: 'uploaded', label: 'Uploaded' },
  { key: 'failed', label: 'Failed' },
]

const PER_PAGE = 25

export default function Dashboard() {
  const [statusFilter, setStatusFilter] = useState('all')
  const [includeUploaded, setIncludeUploaded] = useState(false)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [creating, setCreating] = useState(false)
  const [newDriveFileId, setNewDriveFileId] = useState('')
  const [newTitle, setNewTitle] = useState('')
  const [newDescription, setNewDescription] = useState('')
  const [newTags, setNewTags] = useState('')
  const { videos, meta, loading, error, reload } = useVideos(statusFilter, includeUploaded, page, PER_PAGE)

  const filtered = useMemo(() => {
    if (!search.trim()) return videos
    const q = search.toLowerCase()
    return videos.filter((v) =>
      v.title?.toLowerCase().includes(q) ||
      v.description?.toLowerCase().includes(q) ||
      v.tags?.some((t) => t.toLowerCase().includes(q))
    )
  }, [videos, search])

  const paginated = filtered
  const hasNextPage = (meta?.count || 0) >= PER_PAGE && !search.trim()

  const handleStatusChange = (key) => {
    setStatusFilter(key)
    setPage(1)
    setSearch('')
  }

  const handleCreateVideo = async (e) => {
    e.preventDefault()
    const driveFileId = newDriveFileId.trim()
    const title = newTitle.trim()
    const description = newDescription.trim()

    if (!driveFileId || !title || !description) {
      toast.error('Drive File ID, title, and description are required')
      return
    }

    if (driveFileId.length < 10) {
      toast.error('Drive File ID appears invalid')
      return
    }
    if (title.length > 100) {
      toast.error('Title must be 100 characters or less')
      return
    }
    if (description.length > 5000) {
      toast.error('Description must be 5000 characters or less')
      return
    }

    setCreating(true)
    try {
      const tags = newTags
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean)

      await createVideo({
        drive_file_id: driveFileId,
        title,
        description,
        tags,
      })

      toast.success('Video added to queue')
      setNewDriveFileId('')
      setNewTitle('')
      setNewDescription('')
      setNewTags('')
      await reload()
    } catch (err) {
      toast.error(err.message || 'Failed to add video')
    } finally {
      setCreating(false)
    }
  }

  return (
    <Layout>
      <div className="mb-6 bg-linear-to-br from-[#1a2236] to-[#161b27] border border-indigo-500/20 rounded-2xl p-6 space-y-4 shadow-lg shadow-indigo-500/5 hover:border-indigo-500/30 transition-all duration-300">
        <h3 className="text-slate-100 font-semibold text-sm uppercase tracking-wider">Add New Video</h3>
        <form onSubmit={handleCreateVideo} className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <input
            type="text"
            value={newDriveFileId}
            onChange={(e) => setNewDriveFileId(e.target.value)}
            placeholder="Google Drive File ID"
            className="bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none transition-colors"
          />
          <input
            type="text"
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            maxLength={100}
            placeholder="Video title"
            className="bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none transition-colors"
          />
          <textarea
            value={newDescription}
            onChange={(e) => setNewDescription(e.target.value)}
            maxLength={5000}
            rows={3}
            placeholder="Description"
            className="md:col-span-2 bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none resize-y transition-colors"
          />
          <input
            type="text"
            value={newTags}
            onChange={(e) => setNewTags(e.target.value)}
            placeholder="Tags (comma-separated)"
            className="md:col-span-2 bg-[#0f1117]/60 border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none transition-colors"
          />
          <button
            type="submit"
            disabled={creating}
            className="md:col-span-2 bg-linear-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 disabled:opacity-50 text-white rounded-lg py-2 text-sm font-semibold shadow-lg shadow-indigo-500/30 transition-all duration-200"
          >
            {creating ? 'Adding…' : '+ Add Video To Queue'}
          </button>
        </form>
      </div>

      <div className="mb-6 flex items-center justify-between bg-linear-to-r from-[#1a2236]/50 to-[#161b27]/30 rounded-xl px-5 py-4 border border-indigo-500/10">
        <div>
          <h2 className="text-2xl font-bold bg-linear-to-r from-slate-100 to-slate-300 bg-clip-text text-transparent">Video Queue</h2>
          <p className="text-slate-400 text-sm mt-1">{filtered.length} video{filtered.length !== 1 ? 's' : ''} on this page {statusFilter !== 'all' ? `• ${statusFilter.replace('_', ' ')}` : ''}</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setIncludeUploaded((v) => !v)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${includeUploaded ? 'bg-linear-to-r from-indigo-600 to-purple-600 text-white shadow-lg shadow-indigo-500/30 border border-indigo-400/50' : 'bg-slate-800/60 text-slate-300 border border-slate-700/30 hover:border-slate-600 hover:text-slate-200 hover:bg-slate-700/40'}`}
          >
            {includeUploaded ? 'Hide Uploaded' : 'Load Uploaded Too'}
          </button>
          <button
            onClick={reload}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-slate-800/60 hover:bg-slate-700/60 text-slate-300 rounded-lg text-sm font-medium transition-all duration-200 disabled:opacity-50 border border-slate-700/30 hover:border-slate-600"
          >
            {loading ? <Spinner size="sm" /> : '↻'} Refresh
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3 mb-5">
        <div className="flex flex-wrap gap-2 bg-[#0f1117]/40 rounded-lg p-3 border border-slate-700/20 flex-1">
          {STATUSES.map(({ key, label }) => (
            <button
              key={key}
              onClick={() => handleStatusChange(key)}
              className={`px-4 py-2 rounded-lg text-xs font-semibold transition-all duration-200 ${statusFilter === key ? 'bg-linear-to-r from-indigo-600 to-purple-600 text-white shadow-lg shadow-indigo-500/30 border border-indigo-400/50' : 'bg-slate-800/60 text-slate-400 border border-slate-700/30 hover:border-slate-600 hover:text-slate-200 hover:bg-slate-700/40'}`}
            >
              {label}
            </button>
          ))}
        </div>
        <input
          type="search"
          placeholder="Search titles, tags…"
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1) }}
          className="bg-linear-to-r from-[#1a2236] to-[#161b27] border border-slate-700/40 focus:border-indigo-500/60 text-slate-200 rounded-lg px-4 py-2 text-sm outline-none w-56 placeholder:text-slate-600 transition-all duration-200"
        />
      </div>

      <ErrorBanner message={error} />

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <Spinner size="lg" />
        </div>
      ) : paginated.length === 0 ? (
        <div className="text-center py-20 text-slate-500 bg-linear-to-br from-[#1a2236]/30 to-[#161b27]/20 rounded-2xl border border-slate-700/20 px-6">
          <p className="text-5xl mb-3">📭</p>
          <p className="text-lg font-semibold text-slate-300">No videos found</p>
          <p className="text-sm mt-1">{search ? 'Try a different search' : 'No videos in this status'}</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {paginated.map((video) => (
            <VideoCard key={video.id} video={video} />
          ))}
        </div>
      )}

      <Pagination
        page={page}
        total={search.trim() ? filtered.length : undefined}
        hasNext={hasNextPage}
        perPage={PER_PAGE}
        onPage={setPage}
      />
    </Layout>
  )
}
