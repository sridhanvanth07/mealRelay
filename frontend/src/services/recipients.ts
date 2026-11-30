import { api } from './api'
import type { FoodCategory } from './donations'

export type Availability = 'accepting' | 'unavailable'
export type Recipient = {
  id: string; organization_name: string; contact_name: string; email: string; phone: string; address: string
  latitude: number | null; longitude: number | null; accepted_food_categories: FoodCategory[]
  max_receiving_capacity_meals: number; max_pickup_distance_km: number; availability_status: Availability
  is_active: boolean; demo_identity: boolean; created_at: string; updated_at: string
}
export type AllocationStatus = 'offered' | 'accepted' | 'rejected' | 'expired' | 'pickup_in_progress' | 'delivered' | 'cancelled'
export type RecipientSummary = {
  id: string; organization_name: string; address: string; latitude: number | null; longitude: number | null
}
export type Allocation = {
  id: string; donation_id: string; recipient_id: string; allocated_quantity: number; status: AllocationStatus
  offered_at: string; response_deadline: string; responded_at: string | null; additional_notes: string | null
  cycle_number: number; donation: import('./donations').Donation; recipient?: RecipientSummary | null
}

export async function getRecipients() { return (await api.get<Recipient[]>('/recipients')).data }
export async function getRecipient(id: string) { return (await api.get<Recipient>(`/recipients/${id}`)).data }
export async function updateRecipient(id: string, changes: Partial<Recipient>) { return (await api.patch<Recipient>(`/recipients/${id}`, changes)).data }
export async function getRecipientAllocations(id: string) { return (await api.get<Allocation[]>(`/recipients/${id}/allocations`)).data }
export async function acceptAllocation(id: string) { return (await api.post<Allocation>(`/allocations/${id}/accept`)).data }
export async function rejectAllocation(id: string, reason?: string) {
  return (await api.post<Allocation>(`/allocations/${id}/reject`, reason?.trim() ? { reason: reason.trim() } : {})).data
}
