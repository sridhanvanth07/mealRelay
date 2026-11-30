import { Link } from 'react-router-dom'
import { ArrowRight, ChevronRight, HandHeart, LayoutDashboard, Mic, Play, Rss, ShieldCheck, Sparkles, Split, Truck, Users, Zap } from 'lucide-react'

export function LandingMenu() {
  const portals = [
    {
      to: '/relay',
      title: 'Rescue Relay Engine',
      subtitle: 'The Central Coordination Engine',
      description: 'Live real-time feed of declared donations, intelligent capacity-aware matching, and end-to-end allocation tracking.',
      icon: Rss,
      badge: 'Core Differentiator',
      color: 'border-emerald-200 bg-emerald-50/50 hover:bg-emerald-50 text-emerald-900',
      iconColor: 'bg-emerald-700 text-white',
    },
    {
      to: '/provider',
      title: 'Provider Workspace',
      subtitle: 'Voice-First Declaration',
      description: 'Hotels, caterers & banquet halls declare surplus food in seconds using natural voice in Tamil, Hindi, or English.',
      icon: LayoutDashboard,
      badge: 'Donation Portal',
      color: 'border-slate-200 bg-white hover:bg-slate-50 text-slate-900',
      iconColor: 'bg-emerald-100 text-emerald-800',
    },
    {
      to: '/ngo',
      title: 'NGO & Community Kitchens',
      subtitle: 'Multi-Recipient Allocation',
      description: 'Receive split offers matched to real-time capacity and accept or decline before the offer timer runs out.',
      icon: HandHeart,
      badge: 'Recipient Portal',
      color: 'border-slate-200 bg-white hover:bg-slate-50 text-slate-900',
      iconColor: 'bg-blue-100 text-blue-800',
    },
    {
      to: '/volunteer',
      title: 'Volunteer Workspace',
      subtitle: 'Decentralized Coordination',
      description: 'Nearby volunteers claim accepted pickups and execute dual-code cryptographic handovers from caterer to kitchen.',
      icon: Truck,
      badge: 'Logistics Portal',
      color: 'border-slate-200 bg-white hover:bg-slate-50 text-slate-900',
      iconColor: 'bg-violet-100 text-violet-800',
    },
    {
      to: '/admin',
      title: 'Operations & Analytics',
      subtitle: 'Verified Impact Metrics',
      description: 'Live network diagnostics, volunteer response latency, food rescue volume, and environmental impact reporting.',
      icon: Users,
      badge: 'Analytics Portal',
      color: 'border-slate-200 bg-white hover:bg-slate-50 text-slate-900',
      iconColor: 'bg-amber-100 text-amber-800',
    },
  ]

  const pillars = [
    {
      icon: Mic,
      title: 'Voice-Based Food Declaration',
      desc: 'Providers speak quantities, preparation times, and deadlines naturally in their native language.',
    },
    {
      icon: Zap,
      title: 'Capacity-Aware Matching',
      desc: 'Matches surplus against recipient storage limits, geographic distance, and food preferences.',
    },
    {
      icon: Split,
      title: 'Automatic Batch Splitting',
      desc: 'Divides large surplus (e.g. 60 meals) across multiple local kitchens so no food is turned away.',
    },
    {
      icon: Truck,
      title: 'On-Demand Pickup Routing',
      desc: 'Alerts nearby registered volunteers to claim pickups and navigate directly to handover points.',
    },
    {
      icon: ShieldCheck,
      title: 'Dual-Code Handover Verification',
      desc: 'Unique 6-digit codes at pickup and delivery prove custody without physical paperwork.',
    },
  ]

  return (
    <div className="mx-auto max-w-6xl pb-12">
      {/* Hero Welcome Banner */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-950 via-emerald-900 to-slate-950 p-7 text-white shadow-xl sm:p-10">
        <div className="relative z-10 max-w-3xl">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-emerald-400/30 bg-emerald-500/10 px-3.5 py-1.5 text-xs font-bold uppercase tracking-wider text-emerald-300 backdrop-blur-sm">
            <Sparkles size={14} className="text-emerald-400" />
            Voice-First Food Rescue Coordination Platform · India
          </div>
          
          <h1 className="text-3xl font-extrabold tracking-tight sm:text-5xl">
            MealRelay
          </h1>
          
          <p className="mt-4 text-base font-normal leading-relaxed text-emerald-100/80 sm:text-lg">
            Bridging banquet halls, community kitchens, and volunteers through automated real-time food rescue coordination before safe distribution windows close.
          </p>

          <div className="mt-7 flex flex-wrap items-center gap-4">
            <Link
              to="/relay"
              className="inline-flex min-h-12 items-center justify-center gap-2.5 rounded-2xl bg-white px-6 py-3.5 text-sm font-bold text-emerald-950 shadow-md transition hover:bg-emerald-50 hover:shadow-lg"
            >
              <Play size={16} className="fill-emerald-950" />
              Enter Rescue Relay System
              <ArrowRight size={16} />
            </Link>
          </div>
        </div>

        {/* Ambient background glow */}
        <div className="pointer-events-none absolute -bottom-10 -right-10 size-72 rounded-full bg-emerald-600/20 blur-3xl" />
        <div className="pointer-events-none absolute -top-10 -left-10 size-60 rounded-full bg-teal-500/10 blur-2xl" />
      </section>

      {/* System Status Banner */}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-3.5 shadow-sm">
        <div className="flex items-center gap-2.5 text-xs font-semibold text-slate-700">
          <span className="size-2.5 animate-pulse rounded-full bg-emerald-500" />
          <span>Local Engine: <strong>Active & Healthy</strong> (FastAPI on :8000 · Vite on :5173)</span>
        </div>
        <div className="flex items-center gap-3 text-xs text-slate-500">
          <span>Demo Data: <strong>Seeded & Ready</strong></span>
          <span>·</span>
          <span>Dual Codes: <strong>Verified</strong></span>
        </div>
      </div>

      {/* Workspace Portals Grid */}
      <section className="mt-8">
        <div className="mb-4">
          <p className="text-xs font-bold uppercase tracking-wider text-emerald-700">Explore Workspaces</p>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">Select a Role to Enter</h2>
        </div>

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {portals.map((portal) => {
            const Icon = portal.icon
            return (
              <Link
                key={portal.to}
                to={portal.to}
                className={`group flex flex-col justify-between rounded-2xl border p-5 transition-all hover:scale-[1.01] hover:shadow-md ${portal.color}`}
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <span className={`grid size-11 place-items-center rounded-xl shadow-sm ${portal.iconColor}`}>
                      <Icon size={22} />
                    </span>
                    <span className="rounded-full bg-white/80 px-2.5 py-1 text-[11px] font-bold text-slate-700 shadow-xs backdrop-blur-sm">
                      {portal.badge}
                    </span>
                  </div>

                  <h3 className="mt-4 text-lg font-bold text-slate-900 group-hover:text-emerald-800">
                    {portal.title}
                  </h3>
                  <p className="text-xs font-semibold text-slate-500">{portal.subtitle}</p>
                  
                  <p className="mt-2.5 text-xs leading-relaxed text-slate-600">
                    {portal.description}
                  </p>
                </div>

                <div className="mt-5 flex items-center gap-1.5 text-xs font-bold text-emerald-800">
                  Open Workspace <ChevronRight size={14} className="transition group-hover:translate-x-1" />
                </div>
              </Link>
            )
          })}
        </div>
      </section>

      {/* 5 Core Pillars (Presentation Highlights) */}
      <section className="mt-10 rounded-3xl border border-slate-200/80 bg-white p-6 sm:p-8">
        <div className="mb-6">
          <p className="text-xs font-bold uppercase tracking-wider text-emerald-700">Technical Differentiators</p>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">The 5 Core Mechanisms</h2>
          <p className="mt-1 text-sm text-slate-500">Why MealRelay solves the critical food rescue bottleneck.</p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {pillars.map((pillar, idx) => {
            const Icon = pillar.icon
            return (
              <div key={idx} className="rounded-2xl border border-slate-100 bg-slate-50/60 p-4">
                <span className="grid size-9 place-items-center rounded-xl bg-emerald-100 text-emerald-800">
                  <Icon size={18} />
                </span>
                <h4 className="mt-3 text-sm font-bold text-slate-900">{pillar.title}</h4>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">{pillar.desc}</p>
              </div>
            )
          })}
        </div>
      </section>
    </div>
  )
}
