import type { NamedCount, Point } from '../../services/admin'

export function TrendChart({title,points,suffix=''}:{title:string;points:Point[];suffix?:string}){
 const values=points.map(p=>p.value),max=Math.max(...values,1),w=620,h=220,pad=24
 const line=points.map((p,i)=>`${pad+(points.length<=1?0:i*(w-pad*2)/(points.length-1))},${h-pad-(p.value/max)*(h-pad*2)}`).join(' ')
 return <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-5"><div className="mb-2 flex items-center justify-between"><h3 className="font-bold text-slate-900">{title}</h3><span className="text-xs text-slate-400">{suffix}</span></div>{points.length?<><svg role="img" aria-label={title} viewBox={`0 0 ${w} ${h}`} className="h-52 w-full overflow-visible"><line x1={pad} y1={h-pad} x2={w-pad} y2={h-pad} stroke="#dbe3dd"/>{[.25,.5,.75,1].map(f=><line key={f} x1={pad} y1={h-pad-f*(h-pad*2)} x2={w-pad} y2={h-pad-f*(h-pad*2)} stroke="#edf1ed"/>)}<polyline points={line} fill="none" stroke="#047857" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round"/>{points.map((p,i)=>{const x=pad+(points.length<=1?0:i*(w-pad*2)/(points.length-1)),y=h-pad-(p.value/max)*(h-pad*2);return <g key={p.date}><circle cx={x} cy={y} r="4" fill="#047857"><title>{p.date}: {p.value.toLocaleString()}{suffix}</title></circle></g>})}</svg><div className="flex justify-between text-[10px] text-slate-400"><span>{points[0].date}</span><span>{points.at(-1)?.date}</span></div></>:<ChartEmpty/>}</section>
}

export function DistributionChart({title,items}:{title:string;items:NamedCount[]}){
 const max=Math.max(...items.map(i=>i.count),1),colors=['bg-emerald-700','bg-teal-600','bg-lime-600','bg-amber-500','bg-orange-500','bg-rose-600','bg-slate-500']
 return <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-5"><h3 className="mb-4 font-bold text-slate-900">{title}</h3>{items.length?<div className="space-y-3">{items.map((item,index)=><div key={item.status}><div className="mb-1 flex justify-between gap-3 text-xs"><span className="capitalize text-slate-600">{item.status.replaceAll('_',' ')}</span><span className="font-bold text-slate-800">{item.count.toLocaleString()}</span></div><div className="h-2 overflow-hidden rounded-full bg-slate-100"><div className={`h-full rounded-full ${colors[index%colors.length]}`} style={{width:`${Math.max(item.count/max*100,item.count?2:0)}%`}}/></div></div>)}</div>:<ChartEmpty/>}</section>
}
function ChartEmpty(){return <div className="grid h-40 place-items-center rounded-xl bg-slate-50 text-sm text-slate-400">No records for this period</div>}
