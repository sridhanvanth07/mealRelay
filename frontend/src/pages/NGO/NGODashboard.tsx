import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { AlertCircle, Bell, CheckCircle2, Clock3, HandHeart, History, LayoutDashboard, LoaderCircle, Settings2, UtensilsCrossed } from 'lucide-react'
import { PageHeader } from '../../components/PageHeader'
import { acceptAllocation, getRecipientAllocations, getRecipients, rejectAllocation, updateRecipient, type Allocation, type Availability, type Recipient } from '../../services/recipients'
import { AllocationHistory } from './AllocationHistory'
import { AvailabilityToggle } from './AvailabilityToggle'
import { CapacityIndicator } from './CapacityIndicator'
import { OfferCard } from './OfferCard'
import { OrganisationProfile } from './OrganisationProfile'
import { allocationsForRecipient, reservedMealCapacity, sortOffers } from './ngoData'
import { getRecipientPickups, type StakeholderPickup } from '../../services/pickups'

const tabs = [{to:'/ngo',label:'Overview',icon:LayoutDashboard},{to:'/ngo/offers',label:'Food offers',icon:HandHeart},{to:'/ngo/history',label:'History',icon:History},{to:'/ngo/profile',label:'Organisation profile',icon:Settings2}]
const stamp = (value:string) => new Date(value).toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'short'})
const messageOf = (error:unknown) => {
  if (typeof error === 'object' && error && 'response' in error) { const response=(error as {response?:{data?:{detail?:string}}}).response; if (response?.data?.detail) return response.data.detail }
  return 'We could not reach the MealRelay service. Check your connection and try again.'
}

const toUtcMs = (value: string) => {
  const normalized = value.endsWith('Z') || value.includes('+') ? value : `${value}Z`
  return new Date(normalized).getTime()
}

export function NGODashboard() {
  const location=useLocation(), page=location.pathname.split('/')[2] || 'overview'
  const [recipients,setRecipients]=useState<Recipient[]>([]),[recipient,setRecipient]=useState<Recipient|null>(null),[allocations,setAllocations]=useState<Allocation[]>([])
  const [pickups,setPickups]=useState<StakeholderPickup[]>([])
  const [loading,setLoading]=useState(true),[refreshing,setRefreshing]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState(''),[notifications,setNotifications]=useState<string[]>([]),[category,setCategory]=useState('all'),[sort,setSort]=useState('deadline')
  const previous=useRef<Map<string,string>|null>(null), previousPickups=useRef<Map<string,string>|null>(null), alertedSoon=useRef<Set<string>>(new Set())

  const load=useCallback(async (quiet=false) => {
    if (quiet) setRefreshing(true); else setLoading(true)
    setError('')
    try {
      const recipientList=await getRecipients(); setRecipients(recipientList)
      if (!recipientList.length) { setRecipient(null);setAllocations([]);return }
      const stored=localStorage.getItem('mealrelay_demo_recipient'), chosen=recipientList.find(r=>r.id===stored) ?? recipientList.find(r=>r.demo_identity) ?? recipientList[0]
      if (chosen.id!==stored) localStorage.setItem('mealrelay_demo_recipient',chosen.id)
      setRecipient(chosen)
      const [allocationRecords,pickupRecords]=await Promise.all([getRecipientAllocations(chosen.id),getRecipientPickups(chosen.id)])
      const records=allocationsForRecipient(allocationRecords,chosen.id); setAllocations(records);setPickups(pickupRecords)
      const current=new Map(records.map(a=>[a.id,a.status]))
      if (previous.current) {
        const newNotes:string[]=[]
        for (const a of records) {
          const before=previous.current.get(a.id)
          if (!before && a.status==='offered') newNotes.push(`New offer: ${a.donation.food_name}, ${a.allocated_quantity} meals.`)
          else if (before==='offered' && a.status==='expired') newNotes.push(`Offer expired: ${a.donation.food_name}.`)
          else if (before==='offered' && a.status==='cancelled') newNotes.push(`Offer cancelled: ${a.donation.food_name}.`)
          const remains=toUtcMs(a.response_deadline)-Date.now()
          if (a.status==='offered' && remains>0 && remains<=60*60*1000 && !alertedSoon.current.has(a.id)) {newNotes.push(`Offer deadline approaching: ${a.donation.food_name}.`);alertedSoon.current.add(a.id)}
        }
        if (newNotes.length) setNotifications(old=>[...newNotes,...old].slice(0,8))
      } else {
        const initialNotes=records.filter(a=>a.status==='offered').map(a=>`New offer: ${a.donation.food_name}, ${a.allocated_quantity} meals.`)
        const soon=records.filter(a=>a.status==='offered' && toUtcMs(a.response_deadline)-Date.now()<=60*60*1000)
        for (const a of soon) alertedSoon.current.add(a.id)
        if (initialNotes.length) setNotifications(old=>[...initialNotes,...old].slice(0,8))
      }
      const pickupStatuses=new Map(pickupRecords.map(p=>[p.id,p.status]))
      if(previousPickups.current){const pickupNotes:string[]=[];for(const p of pickupRecords){const old=previousPickups.current.get(p.id);if(old&&old!==p.status){if(p.status==='food_collected')pickupNotes.push(`Volunteer collected ${p.donation.food_name}.`);if(p.status==='delivered')pickupNotes.push(`Delivery confirmed for ${p.donation.food_name}.`);if(p.status==='cancelled')pickupNotes.push(`Pickup assignment cancelled for ${p.donation.food_name}.`);if(p.status==='issue_reported')pickupNotes.push(`Volunteer reported a pickup issue for ${p.donation.food_name}.`)}}if(pickupNotes.length)setNotifications(old=>[...pickupNotes,...old].slice(0,8))}
      previousPickups.current=pickupStatuses
      previous.current=current
    } catch (e) { setError(messageOf(e)) } finally {setLoading(false);setRefreshing(false)}
  },[])
  useEffect(()=>{void load();const interval=window.setInterval(()=>void load(true),30_000);return()=>window.clearInterval(interval)},[load])
  async function selectRecipient(id:string) {localStorage.setItem('mealrelay_demo_recipient',id);previous.current=null;previousPickups.current=null;alertedSoon.current.clear();setNotifications([]);await load()}
  async function changeAvailability(value:Availability) { if(!recipient)return;try{const updated=await updateRecipient(recipient.id,{availability_status:value});setRecipient(updated);setRecipients(rs=>rs.map(r=>r.id===updated.id?updated:r));setNotice(value==='accepting'?'Your organisation is accepting offers.':'New offers are paused.')}catch(e){setError(messageOf(e))} }
  async function saveProfile(changes:Partial<Recipient>) {if(!recipient)return;const updated=await updateRecipient(recipient.id,changes);setRecipient(updated);setRecipients(rs=>rs.map(r=>r.id===updated.id?updated:r));setNotice('Organisation profile saved.')}
  async function respond(action:'accept'|'reject',id:string,reason?:string) {try{if(action==='accept')await acceptAllocation(id);else await rejectAllocation(id,reason);setNotice(action==='accept'?'Offer accepted. Your reserved capacity has been updated.':'Offer declined. The sender has been notified through allocation status.');await load(true)}catch(e){const text=messageOf(e);setError(text);await load(true)}}
  const reserved=useMemo(()=>reservedMealCapacity(allocations),[allocations])
  const offers=useMemo(()=>allocations.filter(a=>a.status==='offered'),[allocations])
  const visibleOffers=useMemo(()=>sortOffers(offers.filter(a=>category==='all'||a.donation.food_category===category),sort as 'deadline'|'quantity'|'distance'|'food',recipient?.latitude??null,recipient?.longitude??null),[offers,category,sort,recipient])
  const upcoming=allocations.filter(a=>['accepted','pickup_in_progress'].includes(a.status)).sort((a,b)=>new Date(a.donation.collection_deadline).getTime()-new Date(b.donation.collection_deadline).getTime())
  const accepted=allocations.filter(a=>a.status==='accepted'||a.status==='pickup_in_progress'), completed=allocations.filter(a=>a.status==='delivered')

  return <div className="mx-auto max-w-6xl">
    <PageHeader eyebrow="NGO & community kitchens" title={page==='profile'?'Organisation profile':page==='history'?'Donation history':page==='offers'?'Incoming food offers':'Good food, shared'} description={page==='overview'?'Your daily view of offers, collections and receiving capacity.':page==='profile'?'Manage your organisation details, preferences and availability.':page==='history'?'Review your offers and the food your organisation has received.':'Review matched donations and respond before collection deadlines.'}/>
    <div className="mb-6 flex flex-col gap-3 rounded-2xl border border-emerald-100 bg-emerald-50/70 p-4 sm:flex-row sm:items-center sm:justify-between"><div><p className="text-xs font-bold uppercase tracking-wider text-emerald-800">Demo organisation selector</p><p className="mt-1 text-xs text-emerald-900/70">Prototype only · this selector does not provide authentication or access control.</p></div><select aria-label="Select demo organisation" value={recipient?.id??''} onChange={e=>void selectRecipient(e.target.value)} className="form-control max-w-md bg-white" disabled={!recipients.length}>{recipients.map(r=><option key={r.id} value={r.id}>{r.organization_name}{r.demo_identity?' · demo':''}</option>)}</select></div>
    <nav aria-label="NGO portal" className="mb-6 flex gap-2 overflow-x-auto border-b border-slate-200 pb-3">{tabs.map(({to,label,icon:Icon})=><Link key={to} to={to} className={`inline-flex shrink-0 items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold ${location.pathname===to?'bg-emerald-700 text-white':'text-slate-600 hover:bg-white'}`}><Icon size={16}/>{label}{to==='/ngo/offers'&&offers.length>0&&<span className={`rounded-full px-1.5 text-xs ${location.pathname===to?'bg-white/20':'bg-emerald-100 text-emerald-800'}`}>{offers.length}</span>}</Link>)}</nav>
    {notice&&<div role="status" className="mb-5 flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900"><CheckCircle2 size={17}/>{notice}<button className="ml-auto text-xs font-bold" onClick={()=>setNotice('')}>Dismiss</button></div>}
    {error&&<div role="alert" className="mb-5 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"><AlertCircle className="mt-0.5 shrink-0" size={17}/><div className="flex-1">{error}<button className="ml-3 font-bold underline" onClick={()=>void load()}>Retry</button></div></div>}
    {notifications.length>0&&<aside aria-label="In-app notifications" className="mb-5 rounded-2xl border border-amber-200 bg-amber-50 p-4"><div className="flex items-center gap-2 font-bold text-amber-950"><Bell size={17}/>Updates <button className="ml-auto text-xs underline" onClick={()=>setNotifications([])}>Clear</button></div><ul className="mt-2 space-y-1 text-sm text-amber-900">{notifications.map((n,i)=><li key={`${n}-${i}`}>{n}</li>)}</ul></aside>}
    {loading?<div className="grid min-h-64 place-items-center text-emerald-700"><div className="flex items-center gap-3"><LoaderCircle className="animate-spin"/>Loading your organisation data…</div></div>:!recipient?<div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center"><HandHeart className="mx-auto text-emerald-700"/><h2 className="mt-4 font-bold text-slate-900">No recipient organisations yet</h2><p className="mt-2 text-sm text-slate-500">Run the Module 2 database migration to load the demo kitchens.</p></div>:<>
      {pickups.length>0&&<section className="mb-6 rounded-2xl border border-emerald-100 bg-white p-5"><div className="mb-3"><p className="text-xs font-bold uppercase tracking-wider text-emerald-700">Volunteer handovers</p><h2 className="mt-1 text-lg font-bold text-slate-900">Pickup coordination</h2><p className="text-sm text-slate-500">Delivery codes appear after food collection. Share the code only with the assigned volunteer.</p></div><div className="grid gap-3 md:grid-cols-2">{pickups.map(p=><article key={p.id} className="rounded-xl border border-slate-200 p-4"><div className="flex items-start justify-between gap-2"><div><p className="font-bold text-slate-900">{p.donation.food_name} · {p.allocated_quantity} meals</p><p className="mt-1 text-sm text-slate-600">Volunteer: {p.volunteer.name} · {p.volunteer.phone}</p><p className="mt-1 text-xs text-slate-500">Assigned {stamp(p.assigned_at)}</p></div><span className="rounded-full bg-slate-100 px-2 py-1 text-xs font-bold capitalize text-slate-700">{p.status.replaceAll('_',' ')}</span></div>{p.recipient_handover_code&&<div className="mt-3 rounded-lg border border-violet-200 bg-violet-50 p-3"><div className="flex items-center justify-between"><p className="text-xs font-bold uppercase text-violet-900">{p.delivered_at ? 'Recipient handover code · Delivery confirmed ✓' : 'Recipient handover code'}</p>{p.delivered_at&&<span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">Verified</span>}</div><p className="font-mono text-2xl font-bold tracking-[.2em] text-violet-950">{p.recipient_handover_code}</p><p className="text-xs text-violet-900">{p.delivered_at ? 'Delivery confirmed with this code.' : 'Give this code to the volunteer at delivery. This is a prototype handover check.'}</p></div>}{p.collected_at&&<p className="mt-2 text-xs text-slate-500">Collected {stamp(p.collected_at)}</p>}{p.delivered_at&&<p className="mt-1 text-sm font-semibold text-emerald-800">Delivered {stamp(p.delivered_at)}</p>}</article>)}</div></section>}
      {page==='profile'&&<OrganisationProfile recipient={recipient} reserved={reserved} onSave={saveProfile} onAvailability={changeAvailability}/>}
      {page==='history'&&<AllocationHistory allocations={allocations}/>}
      {page==='offers'&&<><div className="mb-5 flex flex-wrap items-end gap-3"><label className="text-sm font-semibold text-slate-700">Food category<select value={category} onChange={e=>setCategory(e.target.value)} className="form-control mt-1"><option value="all">All categories</option>{[...new Set(offers.map(a=>a.donation.food_category))].map(c=><option key={c} value={c}>{c.replaceAll('_',' ')}</option>)}</select></label><label className="text-sm font-semibold text-slate-700">Sort offers<select value={sort} onChange={e=>setSort(e.target.value)} className="form-control mt-1"><option value="deadline">Soonest collection</option><option value="quantity">Largest quantity</option><option value="distance">Nearest pickup</option><option value="food">Food name</option></select></label><button onClick={()=>void load(true)} className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700">{refreshing?'Refreshing…':'Refresh offers'}</button></div>{visibleOffers.length?<div className="space-y-4">{visibleOffers.map(a=><OfferCard key={a.id} allocation={a} recipient={recipient} onAccept={id=>respond('accept',id)} onReject={(id,reason)=>respond('reject',id,reason)}/>)}</div>:<Empty title="No new offers right now" detail="When the Rescue Relay finds a suitable donation, it will appear here. This page checks for updates every 30 seconds."/>}</>}
      {page==='overview'&&<><div className="mb-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-4"><Stat icon={HandHeart} label="New offers" value={offers.length}/><Stat icon={CheckCircle2} label="Accepted donations" value={accepted.length}/><Stat icon={Clock3} label="Upcoming collections" value={upcoming.length}/><Stat icon={UtensilsCrossed} label="Completed donations" value={completed.length}/></div><div className="grid gap-5 lg:grid-cols-[1.2fr_0.8fr]"><section className="space-y-4"><div className="flex items-center justify-between"><div><h2 className="text-lg font-bold text-slate-900">Available food offers</h2><p className="text-sm text-slate-500">Respond before the offer timer runs out.</p></div><Link to="/ngo/offers" className="text-sm font-bold text-emerald-800 hover:underline">View all</Link></div>{offers.length?<div className="space-y-3">{offers.slice(0,3).map(a=><OfferCard key={a.id} allocation={a} recipient={recipient} onAccept={id=>respond('accept',id)} onReject={(id,reason)=>respond('reject',id,reason)}/>)}</div>:<Empty title="No pending offers" detail="New offers for your organisation will show up here."/>}</section><aside className="space-y-4"><CapacityIndicator capacity={recipient.max_receiving_capacity_meals} reserved={reserved}/><AvailabilityToggle value={recipient.availability_status} onChange={changeAvailability}/><section className="rounded-2xl border border-slate-200 bg-white p-5"><h2 className="font-bold text-slate-900">Upcoming collections</h2>{upcoming.length?<ul className="mt-3 divide-y divide-slate-100">{upcoming.slice(0,4).map(a=><li key={a.id} className="py-3"><p className="font-semibold text-slate-800">{a.donation.food_name} · {a.allocated_quantity} meals</p><p className="mt-1 text-xs text-slate-500">By {stamp(a.donation.collection_deadline)}</p></li>)}</ul>:<p className="mt-2 text-sm text-slate-500">Accepted collections will appear here.</p>}</section></aside></div><div className="mt-6 rounded-2xl border border-slate-200 bg-white p-5"><div className="flex items-center justify-between"><div><h2 className="font-bold text-slate-900">Recent completed donations</h2><p className="mt-1 text-sm text-slate-500">Delivered allocations only.</p></div><Link to="/ngo/history" className="text-sm font-bold text-emerald-800 hover:underline">Open history</Link></div>{completed.length?<p className="mt-4 text-sm text-slate-700">{completed.slice(0,3).map(a=>`${a.donation.food_name} (${a.allocated_quantity} meals)`).join(' · ')}</p>:<p className="mt-4 text-sm text-slate-500">No donations have been marked delivered yet.</p>}</div></>}
    </>}
    {refreshing&&<p className="mt-4 text-right text-xs text-slate-400">Updated in background</p>}
  </div>
}

function Stat({icon:Icon,label,value}:{icon:typeof HandHeart;label:string;value:number}) {return <div className="rounded-2xl border border-slate-200 bg-white p-5"><div className="flex items-center justify-between"><p className="text-sm font-semibold text-slate-500">{label}</p><span className="grid size-9 place-items-center rounded-xl bg-emerald-50 text-emerald-800"><Icon size={18}/></span></div><p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">{value}</p></div>}
function Empty({title,detail}:{title:string;detail:string}) {return <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-9 text-center"><HandHeart className="mx-auto text-emerald-700" size={25}/><h3 className="mt-3 font-bold text-slate-900">{title}</h3><p className="mt-1 text-sm text-slate-500">{detail}</p></div>}
