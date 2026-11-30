import { useState } from 'react'
import { MapPin, Clock3, Check, X, LoaderCircle, ChevronDown } from 'lucide-react'
import type { Allocation } from '../../services/recipients'
import { distanceKm } from './ngoData'
import { OfferDetails } from './OfferDetails'

const toUtcMs = (value: string) => {
  const normalized = value.endsWith('Z') || value.includes('+') ? value : `${value}Z`
  return new Date(normalized).getTime()
}
const date = (value: string) => {
  const normalized = value.endsWith('Z') || value.includes('+') ? value : `${value}Z`
  return new Date(normalized).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
}
const categoryName = (value: string) => value.replaceAll('_', ' ')

export function OfferCard({ allocation, recipient, onAccept, onReject }: { allocation: Allocation; recipient: { latitude: number | null; longitude: number | null }; onAccept: (id: string) => Promise<void>; onReject: (id: string, reason?: string) => Promise<void> }) {
  const [expanded, setExpanded] = useState(false), [busy, setBusy] = useState(false), [confirming, setConfirming] = useState(false), [reason, setReason] = useState('')
  const donation = allocation.donation
  const distanceValue = distanceKm(recipient.latitude, recipient.longitude, donation.latitude, donation.longitude)
  const distance = Number.isFinite(distanceValue) ? distanceValue : null
  const actionable = allocation.status === 'offered' && toUtcMs(allocation.response_deadline) > Date.now()
  const statusClass: Record<string, string> = { offered: 'bg-amber-50 text-amber-800', accepted: 'bg-emerald-50 text-emerald-800', rejected: 'bg-rose-50 text-rose-700', expired: 'bg-slate-100 text-slate-600', delivered: 'bg-teal-50 text-teal-800', cancelled: 'bg-slate-100 text-slate-600', pickup_in_progress: 'bg-blue-50 text-blue-800' }
  async function act(action: 'accept' | 'reject') { setBusy(true); try { if (action === 'accept') await onAccept(allocation.id); else await onReject(allocation.id, reason); setConfirming(false) } finally { setBusy(false) } }
  return <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
    <div className="flex flex-wrap items-start justify-between gap-3"><div><div className="flex flex-wrap items-center gap-2"><h3 className="text-lg font-bold text-slate-900">{donation.food_name}</h3><span className={`rounded-full px-2.5 py-1 text-xs font-bold capitalize ${statusClass[allocation.status]}`}>{allocation.status.replaceAll('_', ' ')}</span></div><p className="mt-1 text-sm capitalize text-slate-500">{categoryName(donation.food_category)} · {allocation.allocated_quantity.toLocaleString()} meals offered</p></div><button aria-expanded={expanded} onClick={() => setExpanded(!expanded)} className="grid size-9 place-items-center rounded-xl border border-slate-200 text-slate-500 hover:bg-slate-50"><ChevronDown className={`transition ${expanded ? 'rotate-180' : ''}`} size={17} /><span className="sr-only">Offer details</span></button></div>
    <div className="mt-4 grid gap-3 text-sm text-slate-600 sm:grid-cols-2"><p className="flex gap-2"><MapPin size={17} className="shrink-0 text-emerald-700" />{donation.pickup_address}{distance !== null && <span className="whitespace-nowrap">· {distance.toFixed(1)} km</span>}</p><p className="flex gap-2"><Clock3 size={17} className="shrink-0 text-emerald-700" />Respond by {date(allocation.response_deadline)}</p></div>
    {expanded && <OfferDetails allocation={allocation} recipient={recipient}/>}
    {actionable && <div className="mt-5 flex flex-wrap gap-2"><button onClick={() => setConfirming(true)} className="inline-flex items-center gap-2 rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800"><Check size={16} />Accept {allocation.allocated_quantity.toLocaleString()} meals</button><button onClick={() => setConfirming(true)} className="inline-flex items-center gap-2 rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"><X size={16} />Reject</button></div>}
    {confirming && <div role="dialog" aria-modal="true" aria-label="Respond to food offer" className="fixed inset-0 z-50 grid place-items-center bg-slate-950/40 p-4"><div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl"><h3 className="text-xl font-bold text-slate-900">Respond to offer</h3><p className="mt-2 text-sm text-slate-600">Accept {allocation.allocated_quantity.toLocaleString()} meals from {donation.food_name}, or decline this offer.</p><label className="mt-4 block text-sm font-medium text-slate-700">Optional reason if declining<textarea value={reason} onChange={e => setReason(e.target.value)} maxLength={500} rows={3} className="form-control form-control-textarea mt-1" placeholder="Share a short reason" /></label><div className="mt-5 flex justify-end gap-2"><button onClick={() => setConfirming(false)} className="rounded-xl px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100">Go back</button><button disabled={busy} onClick={() => act('reject')} className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-semibold text-slate-700 disabled:opacity-50">{busy ? <LoaderCircle className="animate-spin" size={16} /> : 'Reject offer'}</button><button disabled={busy} onClick={() => act('accept')} className="rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{busy ? <LoaderCircle className="animate-spin" size={16} /> : 'Accept offer'}</button></div></div></div>}
  </article>
}
