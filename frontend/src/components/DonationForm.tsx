import { useState, type FormEvent, type ReactNode } from 'react'
import type { DonationFields, DonationInputMethod, DonationLanguage, FoodCategory, QuantityUnit } from '../services/donations'
import { indiaLocalTimestamp } from '../services/indiaTime'
import type { VoiceDraft } from '../services/voiceExtraction'

export type EditableDraft = {
  food_name: string
  food_category: FoodCategory | ''
  quantity: string
  quantity_unit: QuantityUnit | ''
  preparation_at: string
  pickup_address: string
  collection_deadline: string
  additional_notes: string
  latitude: string
  longitude: string
}

type Props = {
  initial: EditableDraft | VoiceDraft
  mode: 'create' | 'edit'
  inputMethod?: DonationInputMethod
  languageCode?: DonationLanguage | null
  onSave: (fields: DonationFields, inputMethod: DonationInputMethod, languageCode: DonationLanguage | null) => Promise<void>
}

const categories: Array<[FoodCategory, string]> = [
  ['cooked_meal', 'Cooked meals'], ['rice_grains', 'Rice & grains'], ['curry', 'Curry & sides'],
  ['bakery', 'Bakery'], ['produce', 'Fruit & vegetables'], ['other', 'Other'],
]
const units: Array<[QuantityUnit, string]> = [['meals', 'Meals'], ['kg', 'Kilograms'], ['litres', 'Litres'], ['packs', 'Packs'], ['boxes', 'Boxes'], ['items', 'Items']]

export function emptyEditableDraft(): EditableDraft {
  return { food_name: '', food_category: '', quantity: '', quantity_unit: 'meals', preparation_at: '', pickup_address: '12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018', collection_deadline: '', additional_notes: '', latitude: '13.0418', longitude: '80.2341' }
}

export function DonationForm({ initial, mode, inputMethod = 'manual', languageCode = null, onSave }: Props) {
  const [draft, setDraft] = useState<EditableDraft>({ ...emptyEditableDraft(), ...initial })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  function change<K extends keyof EditableDraft>(key: K, value: EditableDraft[K]) {
    setDraft((current) => ({ ...current, [key]: value }))
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (indiaLocalTimestamp(draft.collection_deadline) <= indiaLocalTimestamp(draft.preparation_at)) {
      setError('The collection deadline must be later than the preparation time.')
      return
    }
    if (indiaLocalTimestamp(draft.collection_deadline) <= Date.now()) {
      setError('Choose a collection deadline in the future.')
      return
    }
    if ((draft.latitude.trim() === '') !== (draft.longitude.trim() === '')) {
      setError('Enter both pickup coordinates, or leave both blank.')
      return
    }
    const fields: DonationFields = {
      food_name: draft.food_name.trim(),
      food_category: draft.food_category as FoodCategory,
      quantity: Number(draft.quantity),
      quantity_unit: draft.quantity_unit as QuantityUnit,
      preparation_at: draft.preparation_at,
      pickup_address: draft.pickup_address.trim(),
      collection_deadline: draft.collection_deadline,
      additional_notes: draft.additional_notes.trim() || null,
      latitude: draft.latitude ? Number(draft.latitude) : null,
      longitude: draft.longitude ? Number(draft.longitude) : null,
    }
    setSaving(true)
    try {
      await onSave(fields, inputMethod, languageCode)
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : 'We could not save this donation. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return <form className="space-y-4" onSubmit={submit}>
    <div className="grid gap-4 sm:grid-cols-2">
      <Field label="Food name"><input className="form-control" required minLength={2} maxLength={160} value={draft.food_name} onChange={(event) => change('food_name', event.target.value)} placeholder="e.g. Rice and sambar" /></Field>
      <Field label="Food category"><select className="form-control" required value={draft.food_category} onChange={(event) => change('food_category', event.target.value as FoodCategory | '')}><option value="">Choose a category</option>{categories.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></Field>
      <Field label="Quantity"><input className="form-control" required type="number" min="0.01" max="100000" step="any" value={draft.quantity} onChange={(event) => change('quantity', event.target.value)} placeholder="40" /></Field>
      <Field label="Quantity unit"><select className="form-control" required value={draft.quantity_unit} onChange={(event) => change('quantity_unit', event.target.value as QuantityUnit | '')}><option value="">Choose a unit</option>{units.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></Field>
      <Field label="Prepared on"><input className="form-control" required type="datetime-local" value={draft.preparation_at} onChange={(event) => change('preparation_at', event.target.value)} /></Field>
      <Field label="Collect by"><input className="form-control" required type="datetime-local" value={draft.collection_deadline} onChange={(event) => change('collection_deadline', event.target.value)} /></Field>
      <Field label="Pickup address" className="sm:col-span-2"><textarea className="form-control form-control-textarea" required minLength={5} maxLength={500} rows={2} value={draft.pickup_address} onChange={(event) => change('pickup_address', event.target.value)} placeholder="Street, neighbourhood, city" /></Field>
      <Field label="Pickup latitude (optional)"><input className="form-control" type="number" min="-90" max="90" step="any" value={draft.latitude} onChange={(event) => change('latitude', event.target.value)} placeholder="13.0418" /></Field>
      <Field label="Pickup longitude (optional)"><input className="form-control" type="number" min="-180" max="180" step="any" value={draft.longitude} onChange={(event) => change('longitude', event.target.value)} placeholder="80.2341" /></Field>
      <p className="-mt-2 text-xs leading-relaxed text-slate-500 sm:col-span-2">Coordinates let MealRelay calculate safe distance-based offers. Without them, the donation can still be saved but cannot be matched automatically.</p>
      <Field label="Additional notes (optional)" className="sm:col-span-2"><textarea className="form-control form-control-textarea" maxLength={2000} rows={2} value={draft.additional_notes} onChange={(event) => change('additional_notes', event.target.value)} placeholder="Allergens, packing details, or pickup instructions" /></Field>
    </div>
    {error && <p role="alert" className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
    <div className="flex flex-col-reverse gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:justify-end">
      <button disabled={saving} type="submit" className="rounded-xl bg-emerald-800 px-5 py-3 text-sm font-bold text-white transition hover:bg-emerald-900 disabled:cursor-wait disabled:opacity-60">{saving ? 'Saving…' : mode === 'create' ? 'Confirm and publish donation' : 'Save changes'}</button>
    </div>
  </form>
}

function Field({ label, className = '', children }: { label: string; className?: string; children: ReactNode }) {
  return <label className={`block ${className}`}><span className="mb-1.5 block text-sm font-semibold text-slate-700">{label}</span>{children}</label>
}
