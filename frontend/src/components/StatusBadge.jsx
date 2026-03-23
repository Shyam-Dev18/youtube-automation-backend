const STATUS_CONFIG = {
  pending_review: { label: 'Pending Review', bg: 'bg-yellow-900/40', text: 'text-yellow-300', dot: 'bg-yellow-400' },
  ready_to_upload: { label: 'Ready to Upload', bg: 'bg-blue-900/40', text: 'text-blue-300', dot: 'bg-blue-400' },
  uploading: { label: 'Uploading', bg: 'bg-indigo-900/40', text: 'text-indigo-300', dot: 'bg-indigo-400 animate-pulse' },
  uploaded: { label: 'Uploaded ✓', bg: 'bg-green-900/40', text: 'text-green-300', dot: 'bg-green-400' },
  failed: { label: 'Failed', bg: 'bg-red-900/40', text: 'text-red-300', dot: 'bg-red-400' },
  cancelled: { label: 'Cancelled', bg: 'bg-slate-800/70', text: 'text-slate-300', dot: 'bg-slate-400' },
}

export default function StatusBadge({ status }) {
  const config = STATUS_CONFIG[status] || { label: status, bg: 'bg-slate-800', text: 'text-slate-300', dot: 'bg-slate-400' }

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${config.bg} ${config.text}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${config.dot}`} />
      {config.label}
    </span>
  )
}
