import type { DonationLanguage, FoodCategory, QuantityUnit } from './donations'

export type VoiceDraft = {
  food_name: string
  food_category: FoodCategory | ''
  quantity: string
  quantity_unit: QuantityUnit | ''
  preparation_at: string
  pickup_address: string
  collection_deadline: string
  additional_notes: string
}

export type VoiceField = keyof Pick<VoiceDraft,
  'food_name' | 'food_category' | 'quantity' | 'quantity_unit' | 'preparation_at' | 'pickup_address' | 'collection_deadline'
>

export const emptyVoiceDraft = (): VoiceDraft => ({
  food_name: '', food_category: '', quantity: '', quantity_unit: '', preparation_at: '',
  pickup_address: '', collection_deadline: '', additional_notes: '',
})

const units: Array<[RegExp, QuantityUnit]> = [
  [/\b(meals?|servings?|plates?)\b|மீல்ஸ்?|சாப்பாடு|உணவுகள்?|भोजन|मील|खाने/i, 'meals'],
  [/\b(kilograms?|kgs?|kg)\b|கிலோ(?:கிராம்)?|किलो(?:ग्राम)?/i, 'kg'],
  [/\b(lit(?:er|re)s?|ltrs?|l)\b|லிட்டர்|लीटर/i, 'litres'],
  [/\b(packs?|packets?)\b|பேக்குகள்?|पैकेट/i, 'packs'],
  [/\b(box(?:es)?)\b|பெட்டிகள்?|बक्से?/i, 'boxes'],
  [/\b(items?)\b|பொருட்கள்|वस्तुएँ/i, 'items'],
]

const numbers: Record<string, number> = {
  one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10,
  eleven: 11, twelve: 12, fifteen: 15, twenty: 20, twentyfive: 25, thirty: 30, forty: 40,
  fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90, hundred: 100,
}
const spokenNumbers: Record<string, number> = {
  एक: 1, दो: 2, तीन: 3, चार: 4, पाँच: 5, पांच: 5, छह: 6, सात: 7, आठ: 8, नौ: 9, दस: 10,
  बीस: 20, तीस: 30, चालीस: 40, पचास: 50, साठ: 60,
  ஒன்று: 1, இரண்டு: 2, மூன்று: 3, நான்கு: 4, ஐந்து: 5, ஆறு: 6, ஏழு: 7, எட்டு: 8, ஒன்பது: 9, பத்து: 10,
  இருபது: 20, முப்பது: 30, நாற்பது: 40, ஐம்பது: 50,
}

function indiaDate(offsetDays = 0): string {
  const day = new Date(Date.now() + offsetDays * 24 * 60 * 60 * 1000)
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit' }).format(day)
}

function localTime(hour: number, minute: number, marker?: string, date = indiaDate()): string {
  let h = hour
  if (/pm|மாலை|शाम|रात/i.test(marker ?? '') && h < 12) h += 12
  if (/am|காலை|सुबह/i.test(marker ?? '') && h === 12) h = 0
  return `${date}T${String(h).padStart(2, '0')}:${String(minute).padStart(2, '0')}`
}

function parseQuantity(text: string): { quantity: string; unit: QuantityUnit; endIndex: number } | undefined {
  const normalized = text.replace(/[०-९]/g, (digit) => String('०१२३४५६७८९'.indexOf(digit)))
  const numberWords = [...Object.keys(numbers), ...Object.keys(spokenNumbers)].join('|')
  const match = normalized.match(new RegExp(`(?:\\b(\\d+(?:[.,]\\d+)?)|(${numberWords}))\\s*(meals?|servings?|plates?|மீல்ஸ்?|சாப்பாடு|உணவுகள்?|भोजन|मील|खाने|kilograms?|kgs?|kg|கிலோ(?:கிராம்)?|किलो(?:ग्राम)?|lit(?:er|re)s?|ltrs?|l|லிட்டர்|लीटर|packs?|packets?|பேக்குகள்?|पैकेट|boxes?|பெட்டிகள்?|बक्से?|items?|பொருட்கள்|वस्तुएँ)`, 'i'))
  if (!match) return undefined
  const word = match[2]?.toLowerCase()
  const number = match[1] ? match[1].replace(',', '.') : String(numbers[word] ?? spokenNumbers[word])
  const unitText = match[3]
  return { quantity: number, unit: units.find(([pattern]) => pattern.test(unitText))?.[1] ?? 'items', endIndex: (match.index ?? 0) + match[0].length }
}

function parseTime(text: string, pattern: RegExp, date = indiaDate(), requireUnambiguous = true): string {
  const match = text.match(pattern)
  if (!match) return ''
  const hour = Number(match[1])
  const minute = Number(match[2] ?? 0)
  const marker = match[3] ?? ''
  if (hour < 0 || hour > 23 || minute > 59 || (hour > 12 && /am|pm/i.test(marker))) return ''
  if (requireUnambiguous && hour > 0 && hour <= 12 && !marker) return ''
  return localTime(hour, minute, marker, date)
}

function indiaDateFromSpeech(text: string): string | null {
  if (/\b(tomorrow|day after tomorrow)\b|நாளை/i.test(text)) return indiaDate(/day after tomorrow/i.test(text) ? 2 : 1)
  if (/\b(today)\b|இன்று/i.test(text)) return indiaDate()
  if (/\b(yesterday)\b|நேற்று/i.test(text)) return indiaDate(-1)
  if (text.includes('कल')) return null

  const yearNow = Number(indiaDate().slice(0, 4))
  const iso = text.match(/\b(20\d{2})-(\d{1,2})-(\d{1,2})\b/)
  const numeric = iso ?? text.match(/\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b/)
  if (numeric) {
    const year = Number(iso ? numeric[1] : numeric[3] ?? yearNow)
    const month = Number(iso ? numeric[2] : numeric[2])
    const day = Number(iso ? numeric[3] : numeric[1])
    return validIndiaDate(year, month, day)
  }

  const monthNames = 'january february march april may june july august september october november december'.split(' ')
  const monthPattern = monthNames.join('|')
  const monthFirst = text.match(new RegExp(`\\b(${monthPattern})\\s+(\\d{1,2})(?:st|nd|rd|th)?(?:,?\\s+(20\\d{2}))?\\b`, 'i'))
  const dayFirst = text.match(new RegExp(`\\b(\\d{1,2})(?:st|nd|rd|th)?\\s+(?:of\\s+)?(${monthPattern})(?:,?\\s+(20\\d{2}))?\\b`, 'i'))
  const named = monthFirst ?? dayFirst
  if (named) {
    const monthWord = (monthFirst ? named[1] : named[2]).toLowerCase()
    const day = Number(monthFirst ? named[2] : named[1])
    return validIndiaDate(Number(named[3] ?? yearNow), monthNames.indexOf(monthWord) + 1, day)
  }

  if (/\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b|\b\d{1,2}(?:st|nd|rd|th)\b|\b(?:on|date is)\s+\d/i.test(text) || /தேதி|तारीख|दिनांक/.test(text)) return null
  return indiaDate()
}

function validIndiaDate(year: number, month: number, day: number): string | null {
  const value = new Date(Date.UTC(year, month - 1, day))
  if (value.getUTCFullYear() !== year || value.getUTCMonth() !== month - 1 || value.getUTCDate() !== day) return null
  return `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
}

function parseNumber(text: string): string {
  const normalized = text.replace(/[०-९]/g, (digit) => String('०१२३४५६७८९'.indexOf(digit))).trim()
  const numberWords = [...Object.keys(numbers), ...Object.keys(spokenNumbers)].join('|')
  const match = normalized.match(new RegExp(`(?:^|\\s)(\\d+(?:[.,]\\d+)?|${numberWords})(?:\\s|$)`, 'i'))
  if (!match) return ''
  const token = match[1].toLowerCase()
  return String(Number.isNaN(Number(token)) ? numbers[token] ?? spokenNumbers[token] ?? '' : Number(token.replace(',', '.')))
}

function parseCategory(text: string): FoodCategory | '' {
  if (/rice|sambar|idli|meal|cooked|சாதம்|சாம்பார்|இட்லி|भोजन|पका हुआ/i.test(text)) return 'cooked_meal'
  if (/flour|grain|rice bag|wheat|அரிசி|தானியம்|चावल|अनाज/i.test(text)) return 'rice_grains'
  if (/curry|gravy|குழம்பு|கறி|करी|सब्ज़ी|सब्जी/i.test(text)) return 'curry'
  if (/bread|cake|bakery|ரொட்டி|கேக்|बेकरी/i.test(text)) return 'bakery'
  if (/fruit|vegetable|produce|பழம்|காய்கறி|फल|सब्ज़ियां|सब्जियां/i.test(text)) return 'produce'
  return ''
}

function extractFoodName(text: string, quantity: ReturnType<typeof parseQuantity>): string {
  if (!quantity) return ''
  let result = text.slice(quantity.endIndex)
  result = result.replace(/^\s*(?:of|is|are|available|இருக்கு|உள்ளது|है)\s+/i, '')
  result = result.split(/\b(?:available until|until|by|before|pickup|prepared at|cooked at|குள்|வரை|तक|बजे तक)\b/i)[0]
  return result.replace(/[.,;\s]+$/, '').trim().slice(0, 160)
}

export function missingVoiceFields(draft: VoiceDraft): VoiceField[] {
  return (['food_name', 'quantity', 'quantity_unit', 'food_category', 'preparation_at', 'pickup_address', 'collection_deadline'] as VoiceField[])
    .filter((key) => !draft[key])
}

export function promptFor(field: VoiceField, language: DonationLanguage): string {
  const en: Record<VoiceField, string> = {
    food_name: 'What food is available?', food_category: 'Which food category fits best?', quantity: 'How much food is available?',
    quantity_unit: 'What unit should I use, such as meals, kilograms, or boxes?', preparation_at: 'When was the food prepared?',
    pickup_address: 'What is the pickup address?', collection_deadline: 'By what date and time should the food be collected?',
  }
  const ta: Record<VoiceField, string> = {
    food_name: 'எந்த உணவு கிடைக்கிறது?', food_category: 'எந்த உணவு வகையைத் தேர்வு செய்வது?', quantity: 'எவ்வளவு உணவு கிடைக்கிறது?',
    quantity_unit: 'அளவு எது? உதாரணமாக சாப்பாடு அல்லது கிலோ.', preparation_at: 'உணவு எப்போது தயாரிக்கப்பட்டது?',
    pickup_address: 'உணவை எங்கு வந்து பெற வேண்டும்?', collection_deadline: 'எந்த தேதி மற்றும் நேரத்திற்குள் பெற வேண்டும்?',
  }
  const hi: Record<VoiceField, string> = {
    food_name: 'कौन सा खाना उपलब्ध है?', food_category: 'कौन सी भोजन श्रेणी सही है?', quantity: 'कितना खाना उपलब्ध है?',
    quantity_unit: 'मात्रा की इकाई क्या है, जैसे भोजन या किलो?', preparation_at: 'खाना कब तैयार किया गया था?',
    pickup_address: 'खाना कहाँ से लेना है?', collection_deadline: 'किस तारीख और समय तक खाना ले जाना है?',
  }
  return (language === 'ta-IN' ? ta : language === 'hi-IN' ? hi : en)[field]
}

export function extractDonationDetails(transcript: string, _language: DonationLanguage, previous = emptyVoiceDraft(), askedField?: VoiceField): VoiceDraft {
  const text = transcript.trim()
  const draft = { ...previous }
  const quantity = parseQuantity(text)
  if (quantity) {
    draft.quantity = quantity.quantity
    draft.quantity_unit = quantity.unit
  }
  if (askedField === 'quantity' && !quantity) draft.quantity = parseNumber(text)
  if (askedField === 'quantity_unit' && !quantity) {
    const recognizedUnit = units.find(([pattern]) => pattern.test(text))?.[1]
    if (recognizedUnit) draft.quantity_unit = recognizedUnit
  }
  const food = extractFoodName(text, quantity)
  if (food) draft.food_name = food
  const category = parseCategory(text)
  if (category) draft.food_category = category
  if (askedField === 'food_name' && !food) draft.food_name = text.replace(/^(?:it is|it's|we have|food is|இது|यह है)\s+/i, '').replace(/[.,;\s]+$/, '').slice(0, 160)

  const deadlineDate = indiaDateFromSpeech(text)
  const dateCue = '(?:(?:today|tomorrow|day after tomorrow|இன்று|நாளை|(?:january|february|march|april|may|june|july|august|september|october|november|december)\\s+\\d{1,2}(?:st|nd|rd|th)?)\\s*)?'
  const deadlinePattern = askedField === 'collection_deadline'
    ? new RegExp(`(?:until|by|before|collection(?: deadline)?(?: is)?|குள்|வரை|மணிக்குள்|तक|बजे तक)?\\s*${dateCue}(?:at\\s*)?(\\d{1,2})(?::(\\d{2}))?\\s*(am|pm|காலை|மாலை|सुबह|शाम|रात)?`, 'i')
    : new RegExp(`(?:until|by|before|collection(?: deadline)?(?: is)?|குள்|வரை|மணிக்குள்|तक|बजे तक)\\s*${dateCue}(?:at\\s*)?(\\d{1,2})(?::(\\d{2}))?\\s*(am|pm|காலை|மாலை|सुबह|शाम|रात)?`, 'i')
  const deadline = deadlineDate ? parseTime(text, deadlinePattern, deadlineDate) : ''
  if (deadline) draft.collection_deadline = deadline
  const prepPattern = askedField === 'preparation_at'
    ? /(?:prepared at|cooked at|made at|தயாரித்தது|தயார் செய்தது|तैयार(?: किया)?\s*(?:गया)?\s*(?:था|थी)?\s*(?:समय)?|तैयार at|at)?\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm|காலை|மாலை|सुबह|शाम)?/i
    : /(?:prepared at|cooked at|made at|தயாரித்தது|தயார் செய்தது|तैयार(?: किया)?\s*(?:गया)?\s*(?:था|थी)?\s*(?:समय)?|तैयार at)\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm|காலை|மாலை|सुबह|शाम)?/i
  const prepPhrase = text.match(/(?:prepared|cooked|made|தயாரித்தது|தயார் செய்தது|तैयार)[^.;,]*/i)?.[0] ?? text
  const prepDate = indiaDateFromSpeech(prepPhrase)
  const preparation = prepDate ? parseTime(text, prepPattern, prepDate) : ''
  if (preparation) draft.preparation_at = preparation

  const address = text.match(/(?:pickup (?:location|address)(?: is)?|pickup from|address is|இடம்|முகவரி|पिकअप (?:स्थान|पता)(?: है)?)\s*[:,-]?\s*(.+)$/i)
  if (address?.[1]) draft.pickup_address = address[1].split(/\b(?:prepared at|until|collection deadline)\b/i)[0].trim().replace(/[.,;\s]+$/, '').slice(0, 500)
  if (askedField === 'pickup_address' && !address) draft.pickup_address = text.replace(/[.,;\s]+$/, '').slice(0, 500)
  if (askedField === 'food_category' && !category) {
    if (/other|மற்றவை|अन्य/i.test(text)) draft.food_category = 'other'
  }
  return draft
}
