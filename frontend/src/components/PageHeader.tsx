import { Bell } from 'lucide-react'

type Props = { eyebrow: string; title: string; description: string }
export function PageHeader({ eyebrow, title, description }: Props) {
  return <header className="mb-8 flex items-start justify-between gap-4"><div><p className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-emerald-700">{eyebrow}</p><h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">{title}</h1><p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-500 sm:text-base">{description}</p></div><button aria-label="Notifications" className="grid size-11 shrink-0 place-items-center rounded-full border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"><Bell size={18} /></button></header>
}
