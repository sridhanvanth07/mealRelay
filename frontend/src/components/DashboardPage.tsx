import type { LucideIcon } from 'lucide-react'
import { ArrowUpRight, CircleCheck, Clock3, HeartHandshake, Leaf, Sparkles } from 'lucide-react'
import { PageHeader } from './PageHeader'

type Props = { role: string; title: string; description: string; icon: LucideIcon }
export function DashboardPage({ role, title, description, icon: RoleIcon }: Props) {
  return <div className="mx-auto max-w-6xl"><PageHeader eyebrow={`${role} workspace`} title={title} description={description} />
    <section className="relative overflow-hidden rounded-3xl bg-emerald-900 p-6 text-white shadow-lg shadow-emerald-950/10 sm:p-9"><div className="relative z-10 max-w-xl"><div className="mb-6 grid size-12 place-items-center rounded-2xl bg-white/10"><RoleIcon size={23} /></div><p className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-emerald-200"><Sparkles size={14} />Module 0 foundation</p><h2 className="text-2xl font-bold tracking-tight sm:text-3xl">A better journey for good food.</h2><p className="mt-3 max-w-lg text-sm leading-relaxed text-emerald-100/80">Your {role.toLowerCase()} tools will live here. MealRelay is laying the groundwork to help surplus food reach the people who need it.</p><span className="mt-6 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5 text-xs font-semibold text-emerald-50"><CircleCheck size={14} />Workspace ready for what’s next</span></div><div className="pointer-events-none absolute -right-8 -top-16 hidden size-80 rounded-full border border-white/10 sm:block" /><div className="pointer-events-none absolute -right-8 -top-8 hidden size-64 rounded-full border border-white/10 sm:block" /><Leaf className="pointer-events-none absolute bottom-8 right-14 hidden text-emerald-400/40 sm:block" size={94} strokeWidth={1} /></section>
    <div className="mt-6 grid gap-4 sm:grid-cols-3"><InfoCard icon={HeartHandshake} label="People first" text="Designed around local partners and community needs." /><InfoCard icon={Clock3} label="Ready to grow" text="A clean foundation for the next product modules." /><InfoCard icon={ArrowUpRight} label="Connected" text="Frontend routes are ready to talk to the MealRelay API." /></div><p className="mt-8 text-center text-xs text-slate-400">This dashboard is a placeholder. Operational features arrive in future modules.</p>
  </div>
}
function InfoCard({ icon: Icon, label, text }: { icon: LucideIcon; label: string; text: string }) {
  return <article className="rounded-2xl border border-slate-200/80 bg-white p-5"><div className="mb-4 grid size-10 place-items-center rounded-xl bg-emerald-50 text-emerald-700"><Icon size={19} /></div><h3 className="text-sm font-bold text-slate-800">{label}</h3><p className="mt-1 text-sm leading-relaxed text-slate-500">{text}</p></article>
}
