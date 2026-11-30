import { describe, expect, it } from 'vitest'
import { extractDonationDetails, missingVoiceFields, emptyVoiceDraft } from './voiceExtraction'

describe('voice donation extraction', () => {
  it('extracts food, quantity, unit, category, and deadline from an English utterance', () => {
    const draft = extractDonationDetails('We have 40 meals of rice and sambar available until 8 PM.', 'en-IN')
    expect(draft.food_name).toBe('rice and sambar')
    expect(draft.quantity).toBe('40')
    expect(draft.quantity_unit).toBe('meals')
    expect(draft.food_category).toBe('cooked_meal')
    expect(draft.collection_deadline).toMatch(/T20:00$/)
    expect(draft.preparation_at).toBe('')
  })

  it('merges follow-up answers and reports fields that still need asking', () => {
    const first = extractDonationDetails('40 meals of rice and sambar until 8 PM', 'en-IN')
    const second = extractDonationDetails('4 PM', 'en-IN', first, 'preparation_at')
    expect(second.preparation_at).toMatch(/T16:00$/)
    const third = extractDonationDetails('12 Anna Salai, Teynampet, Chennai', 'en-IN', second, 'pickup_address')
    expect(third.pickup_address).toBe('12 Anna Salai, Teynampet, Chennai')
    expect(missingVoiceFields(third)).toEqual([])
    expect(missingVoiceFields(emptyVoiceDraft())).toHaveLength(7)
  })

  it('recognizes common Tamil food quantity wording', () => {
    const draft = extractDonationDetails('40 சாப்பாடு சாதம் சாம்பார் 8 மாலை வரை', 'ta-IN')
    expect(draft.quantity).toBe('40')
    expect(draft.quantity_unit).toBe('meals')
    expect(draft.food_category).toBe('cooked_meal')
  })

  it('recognizes Hindi and Tamil spoken number words', () => {
    expect(extractDonationDetails('चालीस भोजन चावल', 'hi-IN').quantity).toBe('40')
    expect(extractDonationDetails('நாற்பது சாப்பாடு சாதம்', 'ta-IN').quantity).toBe('40')
  })

  it('does not turn an invalid time into a deadline', () => {
    const draft = extractDonationDetails('40 meals rice available until 25:70 PM', 'en-IN')
    expect(draft.collection_deadline).toBe('')
    expect(missingVoiceFields(draft)).toContain('collection_deadline')
  })

  it('asks again when a time answer is ambiguous', () => {
    const draft = extractDonationDetails('40 meals rice available until 8', 'en-IN')
    expect(draft.collection_deadline).toBe('')
    const clarified = extractDonationDetails('8 PM', 'en-IN', draft, 'collection_deadline')
    expect(clarified.collection_deadline).toMatch(/T20:00$/)
  })

  it('uses an explicit relative date and rejects dates it cannot parse', () => {
    const tomorrow = extractDonationDetails('40 meals rice until tomorrow 8 PM', 'en-IN')
    const todayDate = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date())
    expect(tomorrow.collection_deadline.slice(0, 10)).not.toBe(todayDate)
    expect(tomorrow.collection_deadline).toMatch(/T20:00$/)
    const unclear = extractDonationDetails('40 meals rice by December, at 8 PM', 'en-IN')
    expect(unclear.collection_deadline).toBe('')
  })
})
