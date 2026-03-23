export default function Pagination({ page, total, perPage, hasNext, onPage }) {
  const hasKnownTotal = Number.isFinite(total)
  const totalPages = hasKnownTotal ? Math.ceil(total / perPage) : null
  const canPrev = page > 1
  const canNext = hasKnownTotal ? page < totalPages : Boolean(hasNext)
  if (!canPrev && !canNext) return null

  return (
    <div className="flex items-center justify-center gap-3 mt-8">
      <button
        disabled={!canPrev}
        onClick={() => onPage(page - 1)}
        className="px-4 py-2 rounded-lg bg-slate-800/60 text-slate-300 text-sm disabled:opacity-40 hover:bg-slate-700/60 transition-all duration-200 border border-slate-700/30 hover:border-slate-600 font-medium"
      >
        ← Previous
      </button>
      <div className="px-4 py-2 rounded-lg bg-linear-to-r from-slate-800/40 to-slate-700/40 border border-slate-700/20">
        <span className="text-slate-300 text-sm font-semibold">
          Page <span className="text-indigo-400">{page}</span>
          {hasKnownTotal ? (
            <>
              <span className="text-slate-500"> of </span>
              <span className="text-indigo-400">{totalPages}</span>
            </>
          ) : null}
        </span>
      </div>
      <button
        disabled={!canNext}
        onClick={() => onPage(page + 1)}
        className="px-4 py-2 rounded-lg bg-slate-800/60 text-slate-300 text-sm disabled:opacity-40 hover:bg-slate-700/60 transition-all duration-200 border border-slate-700/30 hover:border-slate-600 font-medium"
      >
        Next →
      </button>
    </div>
  )
}
