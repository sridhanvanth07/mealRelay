import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import axios from 'axios'
import { ArrowRight, CalendarClock, CheckCircle2, CirclePlus, HandHeart, MapPin, Package, Pencil, Rss, UtensilsCrossed, X, Zap } from 'lucide-react'
import { DonationForm, type EditableDraft } from '../../components/DonationForm'
import { VoiceDonationWizard } from '../../components/VoiceDonationWizard'
import type { Donation, DonationFields, DonationInputMethod, DonationLanguage, Provider } from '../../services/donations'
import { cancelDonation, createDonation, getDemoProvider, getDonationAllocations, getProviderDonations, matchDonation, updateDonation } from '../../services/donations'
import { formatIndiaDateTime, toIndiaInput } from '../../services/indiaTime'
import { getProviderPickups, type StakeholderPickup } from '../../services/pickups'
import type { Allocation } from '../../services/recipients'

type Dialog = { kind: 'create' } | { kind: 'edit'; donation: Donation } | { kind: 'view'; donation: Donation } | null

export function ProviderDashboard() {
  const [provider, setProvider] = useState<Provider | null>(null)
  const [donations, setDonations] = useState<Donation[]>([])
  const [pickups, setPickups] = useState<StakeholderPickup[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [pickupNotifications, setPickupNotifications] = useState<string[]>([])
  const previousPickupStatuses = useRef<Map<string, string> | null>(null)
  const [dialog, setDialog] = useState<Dialog>(null)
  const [busyId, setBusyId] = useState('')
  const [matchingId, setMatchingId] = useState('')
  const [donationAllocations, setDonationAllocations] = useState<Record<string, Allocation[]>>({})
  const [expandedDonation, setExpandedDonation] = useState<string | null>(null)

  const loadDashboard = useCallback(async (quiet = false) => {
    if (quiet) setRefreshing(true)
    else setLoading(true)
    setError('')
    try {
      const currentProvider = await getDemoProvider()
      const [records, pickupRecords] = await Promise.all([getProviderDonations(currentProvider.id), getProviderPickups(currentProvider.id)])
      setProvider(currentProvider)
      setDonations(records)
      setPickups(pickupRecords)
      const currentStatuses = new Map(pickupRecords.map(pickup => [pickup.id, pickup.status]))
      if (previousPickupStatuses.current) {
        const updates = pickupRecords.flatMap(pickup => {
          const old = previousPickupStatuses.current?.get(pickup.id)
          if (old === pickup.status) return []
          if (pickup.status === 'food_collected') return [`${pickup.donation.food_name} was collected by ${pickup.volunteer.name}.`]
          if (pickup.status === 'cancelled') return [`The pickup assignment for ${pickup.donation.food_name} was cancelled.`]
          if (pickup.status === 'issue_reported') return [`A volunteer reported an issue with ${pickup.donation.food_name}.`]
          if (pickup.status === 'delivered') return [`Delivery was confirmed for ${pickup.donation.food_name}.`]
          return []
        })
        if (updates.length) setPickupNotifications(current => [...updates, ...current].slice(0, 6))
      }
      previousPickupStatuses.current = currentStatuses
      // Refresh allocation data for active donations
      const activeRecords = records.filter(d => !['cancelled', 'delivered'].includes(d.status))
      const allocMap: Record<string, Allocation[]> = {}
      await Promise.all(activeRecords.map(async d => {
        try { allocMap[d.id] = await getDonationAllocations(d.id) } catch { allocMap[d.id] = [] }
      }))
      setDonationAllocations(allocMap)
    } catch (loadError) {
      setError(apiError(loadError, 'We could not load the provider dashboard. Check that the API and database are running.'))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useEffect(() => { void loadDashboard(); const timer = window.setInterval(() => void loadDashboard(true), 30000); return () => window.clearInterval(timer) }, [loadDashboard])

  const active = donations.filter((donation) => !['cancelled', 'delivered'].includes(donation.status))
  const history = donations.filter((donation) => ['cancelled', 'delivered'].includes(donation.status))
  const mealsOffered = useMemo(() => donations.filter((donation) => donation.quantity_unit === 'meals').reduce((sum, donation) => sum + donation.quantity, 0), [donations])

  async function saveDonation(fields: DonationFields, method: DonationInputMethod, language: DonationLanguage | null) {
    if (!provider) throw new Error('Provider profile is not ready yet.')
    let newDonation: Donation | null = null
    if (dialog?.kind === 'edit') {
      await updateDonation(dialog.donation.id, fields)
      setNotice('Your donation details have been updated.')
    } else {
      newDonation = await createDonation({ ...fields, provider_id: provider.id, input_method: method, language_code: language })
      setNotice('Your donation is being matched with nearby recipients…')
      if (method === 'voice' && language && 'speechSynthesis' in window) {
        const confirmations: Record<DonationLanguage, string> = {
          'en-IN': 'Your donation is confirmed and we are finding nearby recipients.',
          'ta-IN': 'உங்கள் நன்கொடை உறுதிசெய்யப்பட்டது. அருகிலுள்ள பெறுநர்களை தேடுகிறோம்.',
          'hi-IN': 'आपके दान की पुष्टि हो गई है। हम नज़दीकी प्राप्तकर्ताओं को ढूंढ रहे हैं।',
        }
        const utterance = new SpeechSynthesisUtterance(confirmations[language])
        utterance.lang = language
        window.speechSynthesis.speak(utterance)
      }
    }
    setDialog(null)
    await loadDashboard(true)
    // Auto-trigger matching for new donations
    if (newDonation && fields.latitude && fields.longitude && fields.quantity_unit === 'meals') {
      try {
        const result = await matchDonation(newDonation.id)
        const count = result.allocations.length
        if (count > 0) {
          setNotice(`Donation created and matched! Offers sent to ${count} recipient${count > 1 ? 's' : ''}.`)
        } else {
          setNotice('Donation created. No eligible recipients were found nearby — the system will retry when recipients become available.')
        }
        await loadDashboard(true)
      } catch {
        // Matching failed (e.g. not meals unit), that's ok
      }
    }
  }

  async function runMatch(donation: Donation) {
    setMatchingId(donation.id)
    setError('')
    try {
      const result = await matchDonation(donation.id)
      const count = result.allocations.length
      if (count > 0) {
        setNotice(`Rescue Relay sent offers to ${count} recipient${count > 1 ? 's' : ''} for "${donation.food_name}".`)
      } else {
        setNotice(`No new recipients found for "${donation.food_name}" right now. All eligible recipients may have already received offers.`)
      }
      await loadDashboard(true)
    } catch (e) {
      setError(apiError(e, 'Matching failed. Make sure the donation has coordinates and is measured in meals.'))
    } finally {
      setMatchingId('')
    }
  }

  async function cancel(donation: Donation) {
    if (!window.confirm(`Cancel the donation for ${donation.food_name}?`)) return
    setBusyId(donation.id)
    setError('')
    try {
      await cancelDonation(donation.id)
      setNotice('The donation was cancelled.')
      await loadDashboard(true)
    } catch (cancelError) {
      setError(apiError(cancelError, 'We could not cancel this donation. Please try again.'))
    } finally {
      setBusyId('')
    }
  }

  return <div className="mx-auto max-w-6xl">
    <header className="mb-7 flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
      <div><p className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-emerald-700">Provider workspace{provider ? ` · ${provider.organization_name}` : ''}</p><h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">Good morning{provider ? `, ${provider.contact_name}` : ''}</h1><p className="mt-2 text-sm text-slate-500 sm:text-base">Share what you can. Your community is ready to help.</p>{provider?.demo_identity && <span className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">Prototype workspace · demo provider</span>}</div>
      <button type="button" onClick={() => { setNotice(''); setDialog({ kind: 'create' }) }} className="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-emerald-800 px-5 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-emerald-900"><CirclePlus size={18} />Donate surplus food</button>
    </header>

    {notice && <div role="status" className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-900"><span className="flex items-center gap-2"><CheckCircle2 size={18} />{notice}</span><button type="button" aria-label="Dismiss message" onClick={() => setNotice('')}><X size={17} /></button></div>}
    {error && <div role="alert" className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"><span>{error}</span><button type="button" onClick={() => void loadDashboard(true)} className="shrink-0 font-bold underline">Try again</button></div>}
    {pickupNotifications.length > 0 && <aside aria-label="Pickup notifications" className="mb-5 rounded-xl border border-amber-200 bg-amber-50 p-4"><div className="flex items-center justify-between font-bold text-amber-950"><span>Pickup updates</span><button onClick={() => setPickupNotifications([])} className="text-xs underline">Clear</button></div><ul className="mt-2 space-y-1 text-sm text-amber-900">{pickupNotifications.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul></aside>}

    <section className="mb-7 grid gap-4 sm:grid-cols-3">
      <SummaryCard icon={Package} label="Active donations" value={loading ? '—' : String(active.length)} detail="Currently available for collection" />
      <SummaryCard icon={UtensilsCrossed} label="Meals offered" value={loading ? '—' : mealsOffered.toLocaleString('en-IN')} detail="Meal portions listed so far" />
      <SummaryCard icon={HandHeart} label="Past donations" value={loading ? '—' : String(history.length)} detail="Cancelled or completed records" />
    </section>

    <section className="mb-8 rounded-3xl bg-emerald-950 p-5 text-white sm:p-7"><div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between"><div className="max-w-xl"><p className="mb-2 text-xs font-bold uppercase tracking-[0.15em] text-emerald-300">Make a difference today</p><h2 className="text-2xl font-bold tracking-tight">Have good food to share?</h2><p className="mt-2 text-sm leading-relaxed text-emerald-100/75">Tell us about it in your own words. We'll help you organize the details and instantly match it with nearby recipients.</p></div><button type="button" onClick={() => { setNotice(''); setDialog({ kind: 'create' }) }} className="inline-flex min-h-12 shrink-0 items-center justify-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-emerald-950 transition hover:bg-emerald-50"><span className="grid size-7 place-items-center rounded-full bg-emerald-100 text-emerald-800"><CirclePlus size={17} /></span>Start a donation <ArrowRight size={16} /></button></div></section>

    <section className="mb-9">
      <div className="mb-4 flex items-end justify-between gap-3">
        <div><p className="text-xs font-bold uppercase tracking-[0.15em] text-emerald-700">Your current offers</p><h2 className="mt-1 text-xl font-bold text-slate-900">Active donations</h2></div>
        <button type="button" disabled={refreshing} onClick={() => void loadDashboard(true)} className="text-sm font-semibold text-emerald-800 hover:underline disabled:opacity-50">{refreshing ? 'Refreshing…' : 'Refresh list'}</button>
      </div>
      {loading ? <LoadingCards /> : active.length ? <div className="space-y-4">{active.map((donation) => <DonationCard
        key={donation.id}
        donation={donation}
        allocations={donationAllocations[donation.id] ?? []}
        expanded={expandedDonation === donation.id}
        onToggleExpand={() => setExpandedDonation(expandedDonation === donation.id ? null : donation.id)}
        onView={() => setDialog({ kind: 'view', donation })}
        onEdit={() => setDialog({ kind: 'edit', donation })}
        onCancel={() => void cancel(donation)}
        onMatch={() => void runMatch(donation)}
        busy={busyId === donation.id}
        matching={matchingId === donation.id}
      />)}</div> : <EmptyState title="No active donations yet" message="When you share surplus food, it will appear here with its collection deadline." onAction={() => { setNotice(''); setDialog({ kind: 'create' }) }} />}
    </section>

    <section className="mb-9"><div className="mb-4"><p className="text-xs font-bold uppercase tracking-[0.15em] text-emerald-700">Volunteer handovers</p><h2 className="mt-1 text-xl font-bold text-slate-900">Pickup coordination</h2><p className="mt-1 text-sm text-slate-500">Share the pickup code with your assigned volunteer. It is hidden after collection is verified.</p></div>{pickups.length?<div className="grid gap-3 md:grid-cols-2">{pickups.map(p=><article key={p.id} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="flex items-start justify-between gap-2"><div><h3 className="font-bold text-slate-900">{p.donation.food_name} · {p.allocated_quantity} meals</h3><p className="mt-1 text-sm text-slate-600">Volunteer: {p.volunteer.name}</p><p className="mt-1 text-xs text-slate-500">Assigned {formatIndiaDateTime(p.assigned_at)}</p></div><span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold capitalize text-emerald-800">{p.status.replaceAll('_',' ')}</span></div>{p.provider_handover_code&&<div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3"><p className="text-xs font-bold uppercase tracking-wide text-amber-900">Provider handover code</p><p className="mt-1 font-mono text-2xl font-bold tracking-[.2em] text-amber-950">{p.provider_handover_code}</p><p className="mt-1 text-xs text-amber-900">Read this code to the volunteer at pickup. This is a prototype handover check, not food-safety certification.</p></div>}{p.collected_at&&<p className="mt-3 text-sm text-slate-600">Collected {formatIndiaDateTime(p.collected_at)}</p>}{p.delivered_at&&<p className="mt-1 text-sm font-semibold text-emerald-800">Delivery confirmed {formatIndiaDateTime(p.delivered_at)}</p>}</article>)}</div>:<p className="rounded-2xl border border-dashed border-slate-300 bg-white px-5 py-7 text-center text-sm text-slate-500">A pickup assignment will appear after an NGO accepts a donation and a volunteer claims it.</p>}</section>

    <section><div className="mb-4"><p className="text-xs font-bold uppercase tracking-[0.15em] text-emerald-700">Your record</p><h2 className="mt-1 text-xl font-bold text-slate-900">Previous donations</h2></div>{loading ? <LoadingCards /> : history.length ? <div className="grid gap-3">{history.map((donation) => <DonationCard key={donation.id} donation={donation} allocations={donationAllocations[donation.id] ?? []} expanded={false} onToggleExpand={() => undefined} onView={() => setDialog({ kind: 'view', donation })} onEdit={() => setDialog({ kind: 'view', donation })} onCancel={() => undefined} onMatch={() => undefined} busy={false} matching={false} compact />)}</div> : <p className="rounded-2xl border border-dashed border-slate-300 bg-white/60 px-5 py-7 text-center text-sm text-slate-500">Your previous donations will show here.</p>}</section>

    {dialog && <DialogShell title={dialog.kind === 'create' ? 'Donate surplus food' : dialog.kind === 'edit' ? 'Edit donation' : 'Donation details'} onClose={() => setDialog(null)}>
      {dialog.kind === 'create' ? <VoiceDonationWizard onSave={async (fields, method, language) => {
        try { await saveDonation(fields, method, language) } catch (saveError) { throw new Error(apiError(saveError, 'We could not save this donation. Please try again.')) }
      }} /> : dialog.kind === 'edit' ? <DonationForm initial={toEditableDraft(dialog.donation)} mode="edit" onSave={async (fields) => {
        try { await saveDonation(fields, 'manual', null) } catch (saveError) { throw new Error(apiError(saveError, 'We could not save these changes. Please try again.')) }
      }} /> : <DonationDetails donation={dialog.donation} onEdit={() => setDialog({ kind: 'edit', donation: dialog.donation })} />}
    </DialogShell>}
  </div>
}

function SummaryCard({ icon: Icon, label, value, detail }: { icon: typeof Package; label: string; value: string; detail: string }) {
  return <article className="rounded-2xl border border-slate-200/80 bg-white p-5"><div className="flex items-start justify-between"><div><p className="text-sm font-semibold text-slate-500">{label}</p><p className="mt-2 text-3xl font-bold tracking-tight text-slate-900">{value}</p></div><span className="grid size-10 place-items-center rounded-xl bg-emerald-50 text-emerald-800"><Icon size={19} /></span></div><p className="mt-2 text-xs text-slate-400">{detail}</p></article>
}

const statusClass: Record<string, string> = {
  offered: 'bg-amber-50 text-amber-800 border-amber-200',
  accepted: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  rejected: 'bg-rose-50 text-rose-700 border-rose-200',
  expired: 'bg-slate-100 text-slate-500 border-slate-200',
  delivered: 'bg-teal-50 text-teal-800 border-teal-200',
  cancelled: 'bg-slate-100 text-slate-500 border-slate-200',
  pickup_in_progress: 'bg-blue-50 text-blue-800 border-blue-200',
}

function AllocationTracker({ donation, allocations }: { donation: Donation; allocations: Allocation[] }) {
  if (!allocations.length) {
    const needsCoords = !donation.latitude || !donation.longitude
    const notMeals = donation.quantity_unit !== 'meals'
    return <div className="mt-4 rounded-xl border border-dashed border-slate-200 bg-slate-50 p-4 text-center text-sm text-slate-500">
      <Rss size={18} className="mx-auto mb-2 text-slate-400" />
      {needsCoords ? 'Add pickup coordinates to enable automatic recipient matching.' : notMeals ? 'Rescue Relay matches donations measured in meals.' : 'No offers sent yet. Click "Find Recipients" to run the Rescue Relay Engine.'}
    </div>
  }

  const totalAllocated = allocations.reduce((s, a) => s + a.allocated_quantity, 0)
  const accepted = allocations.filter(a => ['accepted', 'pickup_in_progress', 'delivered'].includes(a.status))
  const offered = allocations.filter(a => a.status === 'offered')
  const rejected = allocations.filter(a => ['rejected', 'expired', 'cancelled'].includes(a.status))

  return <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
    <div className="mb-3 flex items-center gap-2">
      <Rss size={15} className="text-emerald-700" />
      <p className="text-xs font-bold uppercase tracking-wider text-slate-600">Rescue Relay — Allocation tracker</p>
    </div>
    {/* Progress bar */}
    <div className="mb-3">
      <div className="mb-1.5 flex justify-between text-xs text-slate-500">
        <span>{totalAllocated.toFixed(0)} / {donation.quantity} {donation.quantity_unit} allocated</span>
        <span>{Math.round((totalAllocated / donation.quantity) * 100)}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-slate-200">
        <div className="h-full rounded-full bg-emerald-500 transition-all" style={{ width: `${Math.min(100, (totalAllocated / donation.quantity) * 100)}%` }} />
      </div>
    </div>
    {/* Per-recipient rows */}
    <div className="space-y-2">
      {allocations.map(a => <div key={a.id} className={`flex items-center justify-between gap-2 rounded-lg border px-3 py-2 text-xs ${statusClass[a.status] ?? 'bg-white border-slate-200'}`}>
        <span className="font-semibold">{a.recipient?.organization_name ?? 'Recipient'} · {a.allocated_quantity} meals</span>
        <span className="capitalize">{a.status.replaceAll('_', ' ')}</span>
      </div>)}
    </div>
    <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-500">
      {accepted.length > 0 && <span className="text-emerald-700 font-semibold">✓ {accepted.length} accepted</span>}
      {offered.length > 0 && <span className="text-amber-700 font-semibold">⏳ {offered.length} pending response</span>}
      {rejected.length > 0 && <span className="text-slate-500">✗ {rejected.length} declined / expired</span>}
    </div>
  </div>
}

function DonationCard({ donation, allocations, expanded, onToggleExpand, onView, onEdit, onCancel, onMatch, busy, matching, compact = false }: {
  donation: Donation; allocations: Allocation[]; expanded: boolean; onToggleExpand: () => void
  onView: () => void; onEdit: () => void; onCancel: () => void; onMatch: () => void
  busy: boolean; matching: boolean; compact?: boolean
}) {
  const isActive = !['cancelled', 'delivered'].includes(donation.status)
  const canMatch = isActive && donation.quantity_unit === 'meals' && donation.latitude && donation.longitude
  const hasAllocations = allocations.length > 0

  return <article className={`rounded-2xl border border-slate-200/80 bg-white p-5 ${compact ? 'sm:flex sm:items-center sm:justify-between sm:gap-5' : ''}`}>
    <div className="min-w-0">
      <div className="flex flex-wrap items-center gap-2"><h3 className="text-base font-bold text-slate-900">{donation.food_name}</h3><StatusPill status={donation.status} /></div>
      <p className="mt-1 text-sm font-medium text-slate-600">{donation.quantity} {donation.quantity_unit} · {categoryName(donation.food_category)}</p>
      <div className="mt-3 flex flex-col gap-2 text-xs text-slate-500 sm:flex-row sm:flex-wrap sm:gap-x-5">
        <span className="inline-flex items-center gap-1.5"><CalendarClock size={14} />Collect by {formatIndiaDateTime(donation.collection_deadline)}</span>
        <span className="inline-flex items-center gap-1.5"><MapPin size={14} />{donation.pickup_address}</span>
        {hasAllocations && <span className="inline-flex items-center gap-1.5 text-emerald-700 font-semibold"><Rss size={14} />{allocations.length} recipient{allocations.length > 1 ? 's' : ''} in relay</span>}
      </div>
    </div>
    <div className="mt-4 flex shrink-0 flex-wrap gap-2 sm:mt-0">
      <button type="button" onClick={onView} className="rounded-lg px-3 py-2 text-xs font-bold text-slate-600 hover:bg-slate-50">View</button>
      {isActive && <>
        <button type="button" onClick={onEdit} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"><Pencil size={13} />Edit</button>
        {canMatch && <button type="button" disabled={matching} onClick={onMatch} className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-700 px-3 py-2 text-xs font-bold text-white hover:bg-emerald-800 disabled:opacity-60">
          <Zap size={13} />{matching ? 'Finding…' : hasAllocations ? 'Re-match' : 'Find Recipients'}
        </button>}
        {hasAllocations && <button type="button" onClick={onToggleExpand} className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-bold text-slate-600 hover:bg-slate-50">{expanded ? 'Hide relay' : 'Show relay'}</button>}
        {donation.status === 'available' && <button type="button" disabled={busy} onClick={onCancel} className="rounded-lg px-3 py-2 text-xs font-bold text-rose-700 hover:bg-rose-50 disabled:opacity-50">{busy ? 'Cancelling…' : 'Cancel'}</button>}
      </>}
    </div>
    {isActive && (expanded || (hasAllocations && allocations.some(a => a.status === 'offered'))) && <AllocationTracker donation={donation} allocations={allocations} />}
    {isActive && !hasAllocations && <AllocationTracker donation={donation} allocations={[]} />}
  </article>
}

function StatusPill({ status }: { status: Donation['status'] }) {
  const labels: Record<Donation['status'], string> = { available: 'Available', matched: 'Offers sent', partially_allocated: 'Partially allocated', accepted: 'Accepted', pickup_in_progress: 'Pickup in progress', delivered: 'Delivered', cancelled: 'Cancelled' }
  const positive = ['available', 'matched', 'accepted', 'delivered'].includes(status)
  return <span className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${positive ? 'bg-emerald-50 text-emerald-800' : status === 'cancelled' ? 'bg-slate-100 text-slate-600' : 'bg-amber-50 text-amber-800'}`}>{labels[status]}</span>
}

function EmptyState({ title, message, onAction }: { title: string; message: string; onAction: () => void }) {
  return <div className="rounded-2xl border border-dashed border-slate-300 bg-white/60 px-5 py-9 text-center"><span className="mx-auto grid size-11 place-items-center rounded-2xl bg-emerald-50 text-emerald-800"><Package size={20} /></span><h3 className="mt-3 font-bold text-slate-800">{title}</h3><p className="mx-auto mt-1 max-w-md text-sm text-slate-500">{message}</p><button type="button" onClick={onAction} className="mt-4 text-sm font-bold text-emerald-800 hover:underline">Create a donation</button></div>
}

function LoadingCards() {
  return <div className="grid gap-3 lg:grid-cols-2" aria-label="Loading donations"><div className="h-36 animate-pulse rounded-2xl bg-slate-200/70" /><div className="h-36 animate-pulse rounded-2xl bg-slate-200/70" /></div>
}

function DialogShell({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/45 p-0 backdrop-blur-sm sm:items-center sm:p-5" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}><section role="dialog" aria-modal="true" aria-label={title} className="max-h-[94vh] w-full max-w-3xl overflow-y-auto rounded-t-3xl bg-[#fbfcfa] p-5 shadow-2xl sm:rounded-3xl sm:p-7"><div className="mb-5 flex items-center justify-between gap-3 border-b border-slate-200 pb-4"><div><p className="text-xs font-bold uppercase tracking-wider text-emerald-700">MealRelay · provider</p><h2 className="mt-1 text-xl font-bold text-slate-900">{title}</h2></div><button type="button" onClick={onClose} aria-label="Close dialog" className="grid size-10 place-items-center rounded-full text-slate-500 hover:bg-slate-100"><X size={19} /></button></div>{children}</section></div>
}

function DonationDetails({ donation, onEdit }: { donation: Donation; onEdit: () => void }) {
  return <div><div className="mb-5 flex flex-wrap items-center gap-2"><h3 className="text-lg font-bold text-slate-900">{donation.food_name}</h3><StatusPill status={donation.status} /></div><dl className="grid gap-x-5 gap-y-4 sm:grid-cols-2">{[
    ['Quantity', `${donation.quantity} ${donation.quantity_unit}`], ['Food category', categoryName(donation.food_category)],
    ['Prepared', formatIndiaDateTime(donation.preparation_at)], ['Collect by', formatIndiaDateTime(donation.collection_deadline)],
    ['Pickup address', donation.pickup_address], ['Added via', donation.input_method === 'voice' ? `Voice · ${donation.language_code}` : 'Manual entry'],
    ['Coordinates', donation.latitude ? `${donation.latitude}, ${donation.longitude}` : 'Not set'],
    ['Notes', donation.additional_notes || 'No additional notes'],
  ].map(([label, value]) => <div key={label}><dt className="text-xs font-semibold uppercase tracking-wider text-slate-400">{label}</dt><dd className="mt-1 text-sm font-medium leading-relaxed text-slate-700">{value}</dd></div>)}</dl>{donation.status === 'available' && <div className="mt-6 flex justify-end border-t border-slate-100 pt-4"><button type="button" onClick={onEdit} className="inline-flex items-center gap-2 rounded-xl bg-emerald-800 px-4 py-2.5 text-sm font-bold text-white"><Pencil size={15} />Edit donation</button></div>}</div>
}

function toEditableDraft(donation: Donation): EditableDraft {
  return { food_name: donation.food_name, food_category: donation.food_category, quantity: String(donation.quantity), quantity_unit: donation.quantity_unit, preparation_at: toIndiaInput(donation.preparation_at), pickup_address: donation.pickup_address, collection_deadline: toIndiaInput(donation.collection_deadline), additional_notes: donation.additional_notes ?? '', latitude: donation.latitude === null ? '' : String(donation.latitude), longitude: donation.longitude === null ? '' : String(donation.longitude) }
}

function categoryName(category: Donation['food_category']) {
  return ({ cooked_meal: 'Cooked meals', rice_grains: 'Rice & grains', curry: 'Curry & sides', bakery: 'Bakery', produce: 'Fruit & vegetables', other: 'Other' })[category]
}

function apiError(error: unknown, fallback: string) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join(' ')
  }
  return error instanceof Error ? error.message : fallback
}
