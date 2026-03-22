import { useState, useMemo, useEffect } from 'react'
import { useVideos } from '../hooks/useVideos'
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
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const { videos, loading, error, reload } = useVideos(statusFilter)

  useEffect(() => {
    const interval = setInterval(() => {
      reload()
    }, 10000)
    return () => clearInterval(interval)
  }, [reload])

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

  return (
    <Layout>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-100">Video Queue</h2>
          <p className="text-slate-400 text-sm mt-1">{filtered.length} video{filtered.length !== 1 ? 's' : ''} {statusFilter !== 'all' ? `• ${statusFilter.replace('_', ' ')}` : ''}</p>
        </div>
        <button
          onClick={reload}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-sm transition-colors disabled:opacity-50"
        >
          {loading ? <Spinner size="sm" /> : '↻'} Refresh
        </button>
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
