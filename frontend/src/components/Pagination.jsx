export default function Pagination({ page, total, perPage, onPage }) {
  const totalPages = Math.ceil(total / perPage)
  if (totalPages <= 1) return null

  return (
    <div className="flex items-center justify-center gap-3 mt-8">
      <button
        disabled={page <= 1}
        onClick={() => onPage(page - 1)}
        className="px-4 py-2 rounded-lg bg-slate-800/60 text-slate-300 text-sm disabled:opacity-40 hover:bg-slate-700/60 transition-all duration-200 border border-slate-700/30 hover:border-slate-600 font-medium"
      >
        ← Previous
      </button>
      <div className="px-4 py-2 rounded-lg bg-gradient-to-r from-slate-800/40 to-slate-700/40 border border-slate-700/20">
        <span className="text-slate-300 text-sm font-semibold">
          Page <span className="text-indigo-400">{page}</span> <span className="text-slate-500">of</span> <span className="text-indigo-400">{totalPages}</span>
        </span>
      </div>
      <button
        disabled={page >= totalPages}
        onClick={() => onPage(page + 1)}
        className="px-4 py-2 rounded-lg bg-slate-800/60 text-slate-300 text-sm disabled:opacity-40 hover:bg-slate-700/60 transition-all duration-200 border border-slate-700/30 hover:border-slate-600 font-medium"
      >
        Next →
      </button>
    </div>
  )
}
