export default function ErrorBanner({ message, onDismiss }) {
  if (!message) return null
  return (
    <div className="flex items-start gap-3 p-4 rounded-lg bg-red-900/30 border border-red-700/50 text-red-200 text-sm">
      <span className="text-lg leading-none">⚠</span>
      <p className="flex-1">{message}</p>
      {onDismiss && (
        <button onClick={onDismiss} className="text-red-400 hover:text-red-200 transition-colors text-lg leading-none">×</button>
      )}
    </div>
  )
}
