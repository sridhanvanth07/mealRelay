import { useState } from 'react'
import { LoaderCircle } from 'lucide-react'
import type { Availability } from '../../services/recipients'

export function AvailabilityToggle({ value, onChange }: { value: Availability; onChange: (value: Availability) => Promise<void> }) {
  const [busy, setBusy] = useState(false)
  async function toggle() { setBusy(true); try { await onChange(value === 'accepting' ? 'unavailable' : 'accepting') } finally { setBusy(false) } }
  return <div className="flex items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-4">
    <div><p className="font-semibold text-slate-900">Donation availability</p><p className="mt-1 text-sm text-slate-500">{value === 'accepting' ? 'Your organisation can receive new offers.' : 'New offers are paused for your organisation.'}</p></div>
    <button type="button" onClick={toggle} disabled={busy} aria-pressed={value === 'accepting'} className={`inline-flex min-w-36 items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold disabled:opacity-60 ${value === 'accepting' ? 'bg-emerald-700 text-white hover:bg-emerald-800' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}>
      {busy && <LoaderCircle size={15} className="animate-spin" />}{value === 'accepting' ? 'Accepting' : 'Temporarily unavailable'}
    </button>
  </div>
}
