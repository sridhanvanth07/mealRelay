import type { Allocation } from '../../services/recipients'
import { distanceKm } from './ngoData'

const showDate = (value:string) => new Date(value).toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'short'})
export function OfferDetails({ allocation, recipient }: { allocation:Allocation; recipient:{latitude:number|null;longitude:number|null} }) {
  const donation=allocation.donation, distance=distanceKm(recipient.latitude,recipient.longitude,donation.latitude,donation.longitude)
  return <div className="mt-4 grid gap-3 rounded-xl bg-slate-50 p-4 text-sm sm:grid-cols-2"><p><span className="text-slate-500">Prepared:</span> {showDate(donation.preparation_at)}</p><p><span className="text-slate-500">Collection deadline:</span> {showDate(donation.collection_deadline)}</p><p><span className="text-slate-500">Offer expires:</span> {showDate(allocation.response_deadline)}</p><p><span className="text-slate-500">Distance:</span> {Number.isFinite(distance)?`${distance.toFixed(1)} km`:'Not available'}</p><p><span className="text-slate-500">Donation reference:</span> {allocation.donation_id.slice(0,8)}</p><p><span className="text-slate-500">Offer cycle:</span> {allocation.cycle_number}</p></div>
}
