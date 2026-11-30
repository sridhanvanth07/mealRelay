import { describe, expect, it } from 'vitest'
import type { Allocation } from '../../services/recipients'
import { allocationsForRecipient, distanceKm, reservedMealCapacity, sortOffers } from './ngoData'

function allocation(id: string, recipient: string, status: Allocation['status'], quantity: number, food: string, deadline: string, latitude = 13.04): Allocation {
  return { id, recipient_id: recipient, donation_id: `donation-${id}`, allocated_quantity: quantity, status, offered_at: deadline, response_deadline: deadline, responded_at: null, additional_notes: null, cycle_number: 1,
    donation: { id: `donation-${id}`, provider_id: 'provider', food_name: food, food_category: 'cooked_meal', quantity, quantity_unit: 'meals', preparation_at: deadline, pickup_address: 'Chennai', latitude, longitude: 80.23, collection_deadline: deadline, additional_notes: null, input_method: 'manual', language_code: null, status: 'matched', allocation_cycle: 1, created_at: deadline, updated_at: deadline }, recipient: null }
}

describe('NGO portal data helpers', () => {
  const records = [allocation('a', 'one', 'offered', 20, 'Rice', '2026-12-01T12:00:00Z'), allocation('b', 'one', 'accepted', 15, 'Idli', '2026-12-01T10:00:00Z'), allocation('c', 'one', 'delivered', 30, 'Bread', '2026-12-01T11:00:00Z'), allocation('d', 'two', 'offered', 50, 'Soup', '2026-12-01T09:00:00Z',13.06)]
  it('counts only allocations that reserve receiving capacity', () => expect(reservedMealCapacity(records)).toBe(85))
  it('keeps the selected demo organisation isolated in the portal view', () => expect(allocationsForRecipient(records, 'one').map(a => a.id)).toEqual(['a', 'b', 'c']))
  it('computes geographic distance and excludes missing coordinates from distance ranking', () => {
    expect(distanceKm(13.04, 80.23, 13.04, 80.23)).toBe(0)
    expect(distanceKm(null, null, 13.04, 80.23)).toBe(Number.POSITIVE_INFINITY)
  })
  it('sorts offers by deadline, quantity, and proximity', () => {
    const offers = records.filter(a => a.status === 'offered')
    expect(sortOffers(offers, 'deadline', 13.04, 80.23).map(a => a.id)).toEqual(['d', 'a'])
    expect(sortOffers(offers, 'quantity', 13.04, 80.23).map(a => a.id)).toEqual(['d', 'a'])
    expect(sortOffers(offers, 'distance', 13.04, 80.23).map(a => a.id)).toEqual(['a', 'd'])
  })
})
