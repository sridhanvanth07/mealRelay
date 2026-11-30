import { useApiHealth } from '../hooks/useApiHealth'

export function ConnectionStatus() {
  const state = useApiHealth()
  const connected = state === 'connected'
  const label = state === 'checking' ? 'Checking API' : connected ? 'API connected' : 'API unavailable'

  return <span className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600" role="status"><span className={`size-2 rounded-full ${state === 'checking' ? 'animate-pulse bg-amber-400' : connected ? 'bg-emerald-500' : 'bg-rose-400'}`} />{label}</span>
}
