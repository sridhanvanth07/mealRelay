import { Activity, HandHeart, LayoutDashboard, Rss, Settings2, Sparkles, Truck, Users } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { Brand } from './Brand'

const navItems = [
  { to: '/', label: 'Overview & Intro', icon: Sparkles },
  { to: '/relay', label: 'Rescue Relay', icon: Rss },
  { to: '/provider', label: 'Provider', icon: LayoutDashboard },
  { to: '/ngo', label: 'NGO & kitchens', icon: HandHeart },
  { to: '/volunteer', label: 'Volunteer', icon: Truck },
  { to: '/admin', label: 'Admin demo', icon: Users },
]

export function Sidebar() {
  return <aside className="flex w-full flex-col border-b border-emerald-950/5 bg-white px-5 py-5 md:min-h-screen md:w-64 md:border-b-0 md:border-r md:px-6 md:py-8">
    <Brand /><p className="mb-3 mt-9 px-3 text-[11px] font-bold uppercase tracking-[0.16em] text-slate-400">Workspace</p>
    <nav className="flex gap-2 overflow-x-auto md:flex-col">{navItems.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to} className={({ isActive }) => `flex shrink-0 items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${isActive ? 'bg-emerald-50 text-emerald-800' : 'text-slate-500 hover:bg-slate-50 hover:text-slate-800'}`}><Icon size={18} />{label}</NavLink>)}</nav>
    <div className="mt-auto hidden rounded-2xl bg-emerald-950 p-4 text-white md:block"><div className="mb-3 grid size-9 place-items-center rounded-xl bg-white/10"><Activity size={18} /></div><p className="text-sm font-semibold">Good food, shared.</p><p className="mt-1 text-xs leading-relaxed text-emerald-100/70">A little coordination can make a big difference.</p><div className="mt-4 flex items-center gap-2 text-xs text-emerald-100/80"><Settings2 size={14} />Built for communities</div></div>
  </aside>
}
