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
  const { videos, loading, error, reload } = useVideos(statusFilter, includeUploaded)

  const filtered = useMemo(() => {
    if (!search.trim()) return videos
    const q = search.toLowerCase()
    return videos.filter((v) =>
      v.title?.toLowerCase().includes(q) ||
      v.description?.toLowerCase().includes(q) ||
      v.tags?.some((t) => t.toLowerCase().includes(q))
    )
  }, [videos, search])

  const paginated = filtered.slice((page - 1) * PER_PAGE, page * PER_PAGE)

  const handleStatusChange = (key) => {
    setStatusFilter(key)
    setPage(1)
    setSearch('')
  }

  const handleCreateVideo = async (e) => {
    e.preventDefault()
    if (!newDriveFileId.trim() || !newTitle.trim() || !newDescription.trim()) {
      toast.error('Drive File ID, title, and description are required')
      return
    }

    setCreating(true)
    try {
      const tags = newTags
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean)

      await createVideo({
        drive_file_id: newDriveFileId.trim(),
        title: newTitle.trim(),
        description: newDescription.trim(),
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
      <div className="mb-6 bg-[#1a2236] border border-[#2a3448] rounded-xl p-5">
        <h3 className="text-slate-100 font-semibold text-sm uppercase tracking-wider mb-3">Add New Video</h3>
        <form onSubmit={handleCreateVideo} className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <input
            type="text"
            value={newDriveFileId}
            onChange={(e) => setNewDriveFileId(e.target.value)}
            placeholder="Google Drive File ID"
            className="bg-[#0f1117] border border-[#2a3448] focus:border-indigo-500 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none"
          />
          <input
            type="text"
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            maxLength={100}
            placeholder="Video title"
            className="bg-[#0f1117] border border-[#2a3448] focus:border-indigo-500 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none"
          />
          <textarea
            value={newDescription}
            onChange={(e) => setNewDescription(e.target.value)}
            maxLength={5000}
            rows={3}
            placeholder="Description"
            className="md:col-span-2 bg-[#0f1117] border border-[#2a3448] focus:border-indigo-500 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none resize-y"
          />
          <input
            type="text"
            value={newTags}
            onChange={(e) => setNewTags(e.target.value)}
            placeholder="Tags (comma-separated)"
            className="md:col-span-2 bg-[#0f1117] border border-[#2a3448] focus:border-indigo-500 text-slate-200 rounded-lg px-3 py-2 text-sm outline-none"
          />
          <button
            type="submit"
            disabled={creating}
            className="md:col-span-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg py-2 text-sm font-medium"
          >
            {creating ? 'Adding…' : 'Add Video To Queue'}
          </button>
        </form>
      </div>

      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-100">Video Queue</h2>
          <p className="text-slate-400 text-sm mt-1">{filtered.length} video{filtered.length !== 1 ? 's' : ''} {statusFilter !== 'all' ? `• ${statusFilter.replace('_', ' ')}` : ''}</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setIncludeUploaded((v) => !v)}
            className={`px-3 py-2 rounded-lg text-sm transition-colors ${includeUploaded ? 'bg-indigo-700 text-indigo-100' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'}`}
          >
            {includeUploaded ? 'Hide Uploaded' : 'Load Uploaded Too'}
          </button>
          <button
            onClick={reload}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-sm transition-colors disabled:opacity-50"
          >
            {loading ? <Spinner size="sm" /> : '↻'} Refresh
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2 mb-5">
        {STATUSES.map(({ key, label }) => (
          <button
            key={key}
            onClick={() => handleStatusChange(key)}
            className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors ${statusFilter === key ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-400 hover:text-slate-200'}`}
          >
            {label}
          </button>
        ))}
        <input
          type="search"
          placeholder="Search titles, tags…"
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1) }}
          className="ml-auto bg-[#1a2236] border border-[#2a3448] focus:border-indigo-500 text-slate-200 rounded-lg px-4 py-1.5 text-sm outline-none w-56 placeholder:text-slate-600"
        />
      </div>

      <ErrorBanner message={error} />

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <Spinner size="lg" />
        </div>
      ) : paginated.length === 0 ? (
        <div className="text-center py-20 text-slate-500">
          <p className="text-4xl mb-3">📭</p>
          <p className="text-lg font-medium">No videos found</p>
          <p className="text-sm mt-1">{search ? 'Try a different search' : 'No videos in this status'}</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {paginated.map((video) => (
            <VideoCard key={video.id} video={video} />
          ))}
        </div>
      )}

      <Pagination page={page} total={filtered.length} perPage={PER_PAGE} onPage={setPage} />
    </Layout>
  )
}
