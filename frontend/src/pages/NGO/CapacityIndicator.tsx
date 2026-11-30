export function CapacityIndicator({ capacity, reserved }: { capacity: number; reserved: number }) {
  const remaining = Math.max(0, capacity - reserved)
  const percent = capacity ? Math.min(100, (reserved / capacity) * 100) : 0
  return <section className="rounded-2xl border border-emerald-100 bg-emerald-50/70 p-5" aria-label="Receiving capacity">
    <div className="flex items-end justify-between gap-3"><div><p className="text-sm font-semibold text-emerald-950">Receiving capacity</p><p className="mt-1 text-xs text-emerald-800">{reserved.toLocaleString()} meals reserved</p></div><p className="text-right text-sm font-bold text-emerald-950">{remaining.toLocaleString()} <span className="font-medium text-emerald-700">available</span></p></div>
    <div className="mt-4 h-2 overflow-hidden rounded-full bg-emerald-200"><div className="h-full rounded-full bg-emerald-700 transition-all" style={{ width: `${percent}%` }} /></div>
    <p className="mt-2 text-xs text-emerald-800">{capacity.toLocaleString()} meal maximum</p>
  </section>
}
