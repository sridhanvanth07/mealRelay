import { api } from './api'

export type DonationInputMethod = 'voice' | 'manual'
export type DonationLanguage = 'ta-IN' | 'en-IN' | 'hi-IN'
export type DonationStatus = 'available' | 'matched' | 'partially_allocated' | 'accepted' | 'pickup_in_progress' | 'delivered' | 'cancelled'
export type FoodCategory = 'cooked_meal' | 'rice_grains' | 'curry' | 'bakery' | 'produce' | 'other'
export type QuantityUnit = 'meals' | 'kg' | 'litres' | 'packs' | 'boxes' | 'items'

export type Provider = {
  id: string
  organization_name: string
  contact_name: string
  email: string
  phone: string
  pickup_address: string
  demo_identity: boolean
}

export type Donation = {
  id: string
  provider_id: string
  food_name: string
  food_category: FoodCategory
  quantity: number
  quantity_unit: QuantityUnit
  preparation_at: string
  pickup_address: string
  latitude: number | null
  longitude: number | null
  collection_deadline: string
  additional_notes: string | null
  input_method: DonationInputMethod
  language_code: DonationLanguage | null
  status: DonationStatus
  allocation_cycle: number
  created_at: string
  updated_at: string
}

export type DonationFields = Pick<Donation,
  'food_name' | 'food_category' | 'quantity' | 'quantity_unit' | 'preparation_at' | 'pickup_address' |
  'collection_deadline' | 'additional_notes' | 'latitude' | 'longitude'
>

export async function getDemoProvider() {
  return (await api.get<Provider>('/providers/demo')).data
}

export async function getProviderDonations(providerId: string) {
  return (await api.get<Donation[]>(`/providers/${providerId}/donations`)).data
}

export async function createDonation(payload: DonationFields & { provider_id: string; input_method: DonationInputMethod; language_code: DonationLanguage | null }) {
  return (await api.post<Donation>('/donations', payload)).data
}

export async function updateDonation(id: string, payload: Partial<DonationFields>) {
  return (await api.patch<Donation>(`/donations/${id}`, payload)).data
}

export async function cancelDonation(id: string) {
  return (await api.post<Donation>(`/donations/${id}/cancel`)).data
}

export type AllocationSummary = {
  donation_id: string
  donation_status: DonationStatus
  matching_cycle: number
  allocated_quantity: number
  unallocated_quantity: number
  allocations: import('./recipients').Allocation[]
}

export async function matchDonation(id: string) {
  return (await api.post<AllocationSummary>(`/donations/${id}/match`)).data
}

export async function getDonationAllocations(id: string) {
  return (await api.get<import('./recipients').Allocation[]>(`/donations/${id}/allocations`)).data
}
