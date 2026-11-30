import type { Allocation } from '../../services/recipients'

export function reservedMealCapacity(allocations: Allocation[]) {
  return allocations.filter(a => ['offered', 'accepted', 'pickup_in_progress'].includes(a.status)).reduce((sum, a) => sum + a.allocated_quantity, 0)
}

export function allocationsForRecipient(allocations: Allocation[], recipientId: string) {
  return allocations.filter(a => a.recipient_id === recipientId)
}

export function distanceKm(aLat: number | null, aLon: number | null, bLat: number | null, bLon: number | null) {
  if (aLat === null || aLon === null || bLat === null || bLon === null) return Number.POSITIVE_INFINITY
  const rad = (v: number) => v * Math.PI / 180
  const dLat = rad(bLat - aLat), dLon = rad(bLon - aLon)
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(aLat)) * Math.cos(rad(bLat)) * Math.sin(dLon / 2) ** 2
  return 6371 * 2 * Math.asin(Math.sqrt(h))
}

export function sortOffers(offers: Allocation[], sort: 'deadline' | 'quantity' | 'distance' | 'food', latitude: number | null, longitude: number | null) {
  return [...offers].sort((a, b) => sort === 'quantity'
    ? b.allocated_quantity - a.allocated_quantity
    : sort === 'food'
      ? a.donation.food_name.localeCompare(b.donation.food_name)
      : sort === 'distance'
        ? distanceKm(latitude, longitude, a.donation.latitude, a.donation.longitude) - distanceKm(latitude, longitude, b.donation.latitude, b.donation.longitude)
        : new Date(a.donation.collection_deadline).getTime() - new Date(b.donation.collection_deadline).getTime())
}
