import { useCallback, useEffect, useState } from 'react'
import { AlertCircle, ArrowRight, CheckCircle2, Clock3, HandHeart, LoaderCircle, RefreshCw, Rss, Truck, Zap } from 'lucide-react'
import { getDemoProvider, getProviderDonations, getDonationAllocations, matchDonation, type Donation } from '../../services/donations'
import { getRecipients, type Allocation, type Recipient } from '../../services/recipients'
import { getVolunteers, getAvailablePickups, getAllPickups, type Volunteer, type AvailablePickup, type StakeholderPickup } from '../../services/pickups'
import axios from 'axios'

function apiError(e: unknown, fallback: string) {
  if (axios.isAxiosError(e)) {
    const d = e.response?.data?.detail
    if (typeof d === 'string') return d
  }
  return e instanceof Error ? e.message : fallback
}

type RelayDonation = Donation & { allocations: Allocation[] }

const statusColors: Record<string, string> = {
  available: 'bg-slate-100 text-slate-700',
  matched: 'bg-amber-50 text-amber-800',
  partially_allocated: 'bg-orange-50 text-orange-800',
  accepted: 'bg-emerald-50 text-emerald-800',
  pickup_in_progress: 'bg-blue-50 text-blue-800',
  delivered: 'bg-teal-50 text-teal-800',
  cancelled: 'bg-slate-100 text-slate-500',
}

const allocColors: Record<string, string> = {
  offered: 'border-amber-300 bg-amber-50 text-amber-900',
  accepted: 'border-emerald-300 bg-emerald-50 text-emerald-900',
  pickup_in_progress: 'border-blue-300 bg-blue-50 text-blue-900',
  delivered: 'border-teal-300 bg-teal-50 text-teal-900',
  rejected: 'border-rose-200 bg-rose-50 text-rose-700',
  expired: 'border-slate-200 bg-slate-50 text-slate-500',
  cancelled: 'border-slate-200 bg-slate-50 text-slate-500',
}

function RelayLifecycle({ donation, allocations }: { donation: Donation; allocations: Allocation[] }) {
  const total = donation.quantity
  const offered = allocations.filter(a => a.status === 'offered')
  const accepted = allocations.filter(a => ['accepted', 'pickup_in_progress', 'delivered'].includes(a.status))
  const inPickup = allocations.filter(a => a.status === 'pickup_in_progress')
  const delivered = allocations.filter(a => a.status === 'delivered')
  const rejected = allocations.filter(a => ['rejected', 'expired', 'cancelled'].includes(a.status))

  const allocatedQty = allocations
    .filter(a => ['offered', 'accepted', 'pickup_in_progress', 'delivered'].includes(a.status))
    .reduce((s, a) => s + a.allocated_quantity, 0)
  const pct = Math.min(100, (allocatedQty / total) * 100)

  const steps = [
    { label: 'Declared', done: true, icon: '📢' },
    { label: 'Matching', done: allocations.length > 0, icon: '🔍' },
    { label: 'Offers sent', done: allocations.length > 0, icon: '📨', count: offered.length },
    { label: 'Accepted', done: accepted.length > 0, icon: '✅', count: accepted.length },
    { label: 'Pickup', done: inPickup.length > 0 || delivered.length > 0, icon: '🚗', count: inPickup.length },
    { label: 'Delivered', done: delivered.length > 0, icon: '🤝', count: delivered.length },
  ]

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className="text-base font-bold text-slate-900">{donation.food_name}</h3>
            <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${statusColors[donation.status] ?? 'bg-slate-100 text-slate-600'}`}>
              {donation.status.replaceAll('_', ' ')}
            </span>
          </div>
          <p className="mt-1 text-sm text-slate-500">{donation.quantity} {donation.quantity_unit} · deadline {new Date(donation.collection_deadline).toLocaleString('en-IN', { timeStyle: 'short', dateStyle: 'short' })}</p>
        </div>
        <div className="text-right text-xs text-slate-500">
          <p className="font-bold text-slate-800">{allocatedQty.toFixed(0)} / {total} {donation.quantity_unit}</p>
          <p>allocated</p>
        </div>
      </div>

      {/* Progress bar */}
      <div className="mb-4">
        <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
          <div className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-emerald-600 transition-all duration-500" style={{ width: `${pct}%` }} />
        </div>
        <p className="mt-1 text-right text-xs text-slate-400">{pct.toFixed(0)}% matched</p>
      </div>

      {/* Lifecycle steps */}
      <div className="mb-4 flex items-center gap-1 overflow-x-auto pb-1">
        {steps.map((step, i) => (
          <div key={step.label} className="flex items-center gap-1">
            <div className={`flex flex-col items-center rounded-xl px-2.5 py-2 text-center transition-all ${step.done ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-50 text-slate-400'}`} style={{ minWidth: 64 }}>
              <span className="text-base">{step.icon}</span>
              <span className="mt-0.5 text-[10px] font-bold leading-tight">{step.label}</span>
              {step.count !== undefined && step.count > 0 && <span className="mt-0.5 rounded-full bg-white/70 px-1.5 text-[10px] font-bold">{step.count}</span>}
            </div>
            {i < steps.length - 1 && <ArrowRight size={12} className={step.done ? 'text-emerald-400' : 'text-slate-200'} />}
          </div>
        ))}
      </div>

      {/* Allocation breakdown */}
      {allocations.length > 0 && (
        <div className="space-y-1.5">
          <p className="text-xs font-bold uppercase tracking-wider text-slate-400">Recipient allocations</p>
          {allocations.map(a => (
            <div key={a.id} className={`flex items-center justify-between gap-2 rounded-lg border px-3 py-2 text-xs font-medium ${allocColors[a.status] ?? 'border-slate-200 bg-white text-slate-700'}`}>
              <span>{a.recipient?.organization_name ?? 'Recipient'} · {a.allocated_quantity} meals</span>
              <span className="capitalize shrink-0">{a.status.replaceAll('_', ' ')}</span>
            </div>
          ))}
          {rejected.length > 0 && <p className="text-xs text-slate-400 pl-1">{rejected.length} offer{rejected.length > 1 ? 's' : ''} declined or expired — fallback escalation will run next cycle.</p>}
        </div>
      )}

      {allocations.length === 0 && (
        <div className="rounded-xl bg-slate-50 p-3 text-center text-xs text-slate-500">
          {!donation.latitude ? '⚠️ No pickup coordinates — matching requires lat/lng.' : donation.quantity_unit !== 'meals' ? '⚠️ Matching only runs for donations measured in meals.' : 'No offers sent yet. Click "Find Recipients" on the Provider dashboard to run the Rescue Relay Engine.'}
        </div>
      )}
    </div>
  )
}

export function RescueRelayDashboard() {
  const [donations, setDonations] = useState<RelayDonation[]>([])
  const [recipients, setRecipients] = useState<Recipient[]>([])
  const [volunteers, setVolunteers] = useState<Volunteer[]>([])
  const [opportunities, setOpportunities] = useState<AvailablePickup[]>([])
  const [allPickups, setAllPickups] = useState<StakeholderPickup[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')
  const [matchingId, setMatchingId] = useState('')
  const [notice, setNotice] = useState('')

  const load = useCallback(async (quiet = false) => {
    if (quiet) setRefreshing(true); else setLoading(true)
    setError('')
    try {
      const [provider, recipientList, volunteerList] = await Promise.all([getDemoProvider(), getRecipients(), getVolunteers()])
      setRecipients(recipientList)
      setVolunteers(volunteerList)

      const rawDonations = await getProviderDonations(provider.id)
      const activeDonations = rawDonations.filter(d => !['cancelled'].includes(d.status))

      // Load allocations for each donation in parallel
      const withAllocations: RelayDonation[] = await Promise.all(
        activeDonations.map(async d => {
          try {
            const allocs = await getDonationAllocations(d.id)
            return { ...d, allocations: Array.isArray(allocs) ? allocs : [] }
          } catch {
            return { ...d, allocations: [] }
          }
        })
      )
      setDonations(withAllocations)

      // Load volunteer pickup opportunities for one volunteer and all active pickups
      const [pickupList] = await Promise.all([
        getAllPickups().catch(() => []),
      ])
      setAllPickups(pickupList)

      if (volunteerList.length > 0) {
        const v = volunteerList[0]
        try {
          const ops = await getAvailablePickups(v.id)
          setOpportunities(ops)
        } catch { setOpportunities([]) }
      }
    } catch (e) {
      setError(apiError(e, 'Could not load relay data. Make sure the backend is running.'))
    } finally {
      setLoading(false); setRefreshing(false)
    }
  }, [])

  useEffect(() => { void load(); const t = window.setInterval(() => void load(true), 20_000); return () => clearInterval(t) }, [load])

  async function runMatch(donation: Donation) {
    setMatchingId(donation.id)
    setError('')
    try {
      const result = await matchDonation(donation.id)
      const count = result.allocations.length
      setNotice(count > 0 ? `✓ Rescue Relay sent offers to ${count} recipient${count > 1 ? 's' : ''} for "${donation.food_name}".` : `No new eligible recipients found for "${donation.food_name}" right now.`)
      await load(true)
    } catch (e) {
      setError(apiError(e, 'Matching failed. Ensure the donation has coordinates and is measured in meals.'))
    } finally {
      setMatchingId('')
    }
  }

  const activeDonations = donations.filter(d => !['delivered'].includes(d.status))
  const completedDonations = donations.filter(d => d.status === 'delivered')
  const acceptingRecipients = recipients.filter(r => r.availability_status === 'accepting' && r.is_active)
  const availableVolunteers = volunteers.filter(v => v.availability_status === 'available' && v.is_active)

  return (
    <div className="mx-auto max-w-6xl">
      <div className="mb-7">
        <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-700">Live coordination</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">Rescue Relay Engine</h1>
        <p className="mt-2 text-sm text-slate-500">Real-time view of all active food rescues — from declaration to doorstep delivery.</p>
      </div>

      {notice && <div role="status" className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
        <span className="flex items-center gap-2"><CheckCircle2 size={16} />{notice}</span>
        <button onClick={() => setNotice('')} className="text-xs font-bold">Dismiss</button>
      </div>}
      {error && <div role="alert" className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
        <span className="flex items-center gap-2"><AlertCircle size={16} />{error}</span>
        <button onClick={() => void load()} className="font-bold underline text-xs">Retry</button>
      </div>}

      {/* Network stats */}
      <div className="mb-7 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          { icon: Rss, label: 'Active rescues', value: activeDonations.length, color: 'text-emerald-700 bg-emerald-50' },
          { icon: HandHeart, label: 'Ready recipients', value: acceptingRecipients.length, color: 'text-blue-700 bg-blue-50' },
          { icon: Truck, label: 'Available volunteers', value: availableVolunteers.length, color: 'text-violet-700 bg-violet-50' },
          { icon: CheckCircle2, label: 'Completed today', value: completedDonations.length, color: 'text-teal-700 bg-teal-50' },
        ].map(({ icon: Icon, label, value, color }) => (
          <div key={label} className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold text-slate-500">{label}</p>
              <span className={`grid size-8 place-items-center rounded-lg ${color}`}><Icon size={16} /></span>
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">{loading ? '—' : value}</p>
          </div>
        ))}
      </div>

      <div className="mb-4 flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-emerald-700">Live rescue feed</p>
          <h2 className="mt-1 text-xl font-bold text-slate-900">Active donations</h2>
        </div>
        <button onClick={() => void load(true)} disabled={refreshing} className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-50">
          <RefreshCw size={14} className={refreshing ? 'animate-spin' : ''} />{refreshing ? 'Refreshing…' : 'Refresh'}
        </button>
      </div>

      {loading ? (
        <div className="grid min-h-64 place-items-center">
          <div className="flex items-center gap-3 text-emerald-700"><LoaderCircle className="animate-spin" />Loading rescue data…</div>
        </div>
      ) : activeDonations.length ? (
        <div className="space-y-4">
          {activeDonations.map(d => (
            <div key={d.id}>
              <RelayLifecycle donation={d} allocations={d.allocations} />
              {d.quantity_unit === 'meals' && d.latitude && (
                <div className="mt-2 flex justify-end">
                  <button
                    disabled={matchingId === d.id}
                    onClick={() => void runMatch(d)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-700 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-800 disabled:opacity-50"
                  >
                    {matchingId === d.id ? <LoaderCircle size={13} className="animate-spin" /> : <Zap size={13} />}
                    {matchingId === d.id ? 'Finding recipients…' : d.allocations.length > 0 ? 'Re-run matching' : 'Find Recipients'}
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <Rss className="mx-auto text-emerald-600" size={28} />
          <h3 className="mt-4 font-bold text-slate-900">No active rescues</h3>
          <p className="mt-2 text-sm text-slate-500">Go to the Provider portal to create a food donation and start a rescue relay.</p>
        </div>
      )}

      {/* Live Handover Codes & Delivery Coordination */}
      {allPickups.length > 0 && (
        <section className="mt-8 rounded-2xl border border-indigo-100 bg-indigo-50/50 p-5">
          <div className="mb-4">
            <p className="text-xs font-bold uppercase tracking-wider text-indigo-900">Live Coordination & Verification</p>
            <h2 className="mt-1 text-xl font-bold text-slate-900">Handover Codes for All Batches</h2>
            <p className="text-xs text-slate-600">Both Provider Pickup Codes and NGO Delivery Codes are visible here for all split portions in real time.</p>
          </div>
          <div className="grid gap-3 md:grid-cols-2">
            {allPickups.map(p => (
              <article key={p.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-bold text-slate-900">{p.donation.food_name} · {p.allocated_quantity} meals</p>
                    <p className="text-xs font-semibold text-emerald-800">➔ {p.recipient.organization_name}</p>
                    <p className="mt-0.5 text-xs text-slate-500">Volunteer: {p.volunteer.name}</p>
                  </div>
                  <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold capitalize ${statusColors[p.status] ?? 'bg-slate-100 text-slate-700'}`}>
                    {p.status.replaceAll('_', ' ')}
                  </span>
                </div>

                <div className="mt-3 grid grid-cols-2 gap-2 text-center">
                  {/* Provider Pickup Code */}
                  <div className="rounded-lg border border-amber-200 bg-amber-50/70 p-2.5">
                    <p className="text-[10px] font-bold uppercase text-amber-900">Provider Pickup Code</p>
                    <p className="font-mono text-xl font-bold tracking-widest text-amber-950">{p.provider_handover_code || '—'}</p>
                    <p className="mt-0.5 text-[10px] text-amber-800 font-medium">
                      {p.collected_at ? '✓ Collected' : 'Give at pickup'}
                    </p>
                  </div>

                  {/* Recipient Delivery Code */}
                  <div className="rounded-lg border border-violet-200 bg-violet-50/70 p-2.5">
                    <p className="text-[10px] font-bold uppercase text-violet-900">NGO Delivery Code</p>
                    <p className="font-mono text-xl font-bold tracking-widest text-violet-950">{p.recipient_handover_code || '—'}</p>
                    <p className="mt-0.5 text-[10px] text-violet-800 font-medium">
                      {p.delivered_at ? '✓ Delivered' : p.collected_at ? 'Ready for handover' : 'Awaiting collection'}
                    </p>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* Available volunteer pickups */}
      {opportunities.length > 0 && (
        <div className="mt-8">
          <p className="text-xs font-bold uppercase tracking-wider text-emerald-700 mb-2">Volunteer opportunities</p>
          <h2 className="mb-4 text-xl font-bold text-slate-900">Unclaimed pickups</h2>
          <div className="grid gap-3 md:grid-cols-2">
            {opportunities.map(op => (
              <div key={op.allocation_id} className="rounded-2xl border border-slate-200 bg-white p-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-bold text-slate-900">{op.donation.food_name} · {op.allocated_quantity} meals</p>
                    <p className="mt-1 text-xs text-slate-500">{op.recipient.organization_name}</p>
                  </div>
                  <span className="rounded-full bg-blue-50 px-2.5 py-1 text-xs font-bold text-blue-800">Needs volunteer</span>
                </div>
                <div className="mt-2 flex items-center gap-3 text-xs text-slate-500">
                  <span className="flex items-center gap-1"><Clock3 size={13} />By {new Date(op.donation.collection_deadline).toLocaleString('en-IN', { timeStyle: 'short', dateStyle: 'short' })}</span>
                  {op.distance_to_provider_km !== null && <span>{op.distance_to_provider_km.toFixed(1)} km</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {completedDonations.length > 0 && (
        <div className="mt-8">
          <p className="text-xs font-bold uppercase tracking-wider text-teal-700 mb-2">Completed</p>
          <h2 className="mb-4 text-xl font-bold text-slate-900">Delivered rescues</h2>
          <div className="grid gap-3 md:grid-cols-2">
            {completedDonations.map(d => (
              <div key={d.id} className="rounded-2xl border border-teal-100 bg-teal-50/50 p-4">
                <div className="flex items-center justify-between">
                  <p className="font-bold text-slate-900">{d.food_name} · {d.quantity} {d.quantity_unit}</p>
                  <CheckCircle2 className="text-teal-600" size={18} />
                </div>
                <p className="mt-1 text-xs text-slate-500">{d.allocations.length} recipient{d.allocations.length !== 1 ? 's' : ''} served</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
