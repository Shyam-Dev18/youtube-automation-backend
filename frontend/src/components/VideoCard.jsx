import { Link } from 'react-router-dom'
import StatusBadge from './StatusBadge'

function fmtDate(dateStr) {
  if (!dateStr) return '—'
  try {
    return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
  } catch {
    return dateStr
  }
}

export default function VideoCard({ video }) {
  return (
    <Link
      to={`/video/${video.id}`}
      className="block p-5 rounded-2xl bg-gradient-to-br from-[#1a2236] to-[#161b27] border border-slate-700/40 hover:border-indigo-500/60 hover:shadow-xl hover:shadow-indigo-500/10 transition-all duration-300 group overflow-hidden relative"
    >
      {/* Gradient overlay on hover */}
      <div className="absolute inset-0 bg-gradient-to-br from-indigo-500/0 to-purple-500/0 group-hover:from-indigo-500/5 group-hover:to-purple-500/5 transition-all duration-300 pointer-events-none"></div>
      <div className="relative z-10">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <h3 className="text-slate-100 font-medium truncate group-hover:text-indigo-300 transition-colors">
            {video.title || <span className="italic text-slate-400">No title</span>}
          </h3>
          <p className="text-slate-500 text-xs mt-1">{fmtDate(video.created_at)}</p>
        </div>
        <StatusBadge status={video.status} />
      </div>

      {video.description && (
        <p className="text-slate-400 text-sm mt-2 line-clamp-2">{video.description}</p>
      )}

      {video.tags?.length > 0 && (
        <div className="flex flex-wrap gap-1 mt-3">
          {video.tags.slice(0, 5).map((tag) => (
            <span key={tag} className="px-2 py-0.5 rounded bg-slate-800 text-slate-400 text-xs">#{tag}</span>
          ))}
          {video.tags.length > 5 && (
            <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-500 text-xs">+{video.tags.length - 5} more</span>
          )}
        </div>
      )}

      {video.last_error && (
        <p className="mt-2 text-xs text-red-400 truncate">⚠ {video.last_error}</p>
      )}
      {video.youtube_video_id && (
        <p className="mt-2 text-xs text-emerald-400 font-semibold">▶ Published to YouTube</p>
      )}
      </div>
    </Link>
  )
}
