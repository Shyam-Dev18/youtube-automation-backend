export default function Spinner({ size = 'md' }) {
  const sizes = { sm: 'w-4 h-4', md: 'w-6 h-6', lg: 'w-8 h-8' }
  return (
    <span
      className={`inline-block ${sizes[size]} rounded-full border-2 border-slate-600 border-t-indigo-400 animate-spin`}
      role="status"
    />
  )
}
