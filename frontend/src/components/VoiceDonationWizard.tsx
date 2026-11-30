import { useEffect, useRef, useState } from 'react'
import { Mic, MicOff, PenLine, RotateCcw, Volume2 } from 'lucide-react'
import { DonationForm } from './DonationForm'
import { missingVoiceFields, promptFor, extractDonationDetails, emptyVoiceDraft } from '../services/voiceExtraction'
import type { VoiceDraft } from '../services/voiceExtraction'
import type { DonationFields, DonationLanguage } from '../services/donations'

type SpeechAlternative = { transcript: string; confidence: number }
type SpeechResult = { isFinal: boolean; 0: SpeechAlternative }
type SpeechEvent = { resultIndex: number; results: ArrayLike<SpeechResult> }
type SpeechFailure = { error: string }
type Recognition = {
  lang: string
  interimResults: boolean
  continuous: boolean
  onresult: ((event: SpeechEvent) => void) | null
  onerror: ((event: SpeechFailure) => void) | null
  onend: (() => void) | null
  onstart: (() => void) | null
  start(): void
  stop(): void
}
type RecognitionConstructor = new () => Recognition
type SpeechWindow = Window & { SpeechRecognition?: RecognitionConstructor; webkitSpeechRecognition?: RecognitionConstructor }

const languages: Array<[DonationLanguage, string]> = [['en-IN', 'English (India)'], ['ta-IN', 'தமிழ்'], ['hi-IN', 'हिन्दी']]
const initialPrompt: Record<DonationLanguage, string> = {
  'en-IN': 'Tell me what food is available, how much you have, and when it should be collected.',
  'ta-IN': 'என்ன உணவு உள்ளது, எவ்வளவு உள்ளது, எப்போது பெற்றுச் செல்ல வேண்டும் என்று சொல்லுங்கள்.',
  'hi-IN': 'बताइए कौन सा खाना उपलब्ध है, कितना है और इसे कब तक लेना चाहिए।',
}

export function VoiceDonationWizard({ onSave }: { onSave: (fields: DonationFields, method: 'voice' | 'manual', language: DonationLanguage | null) => Promise<void> }) {
  const [language, setLanguage] = useState<DonationLanguage>('en-IN')
  const [draft, setDraft] = useState<VoiceDraft>(emptyVoiceDraft)
  const [transcript, setTranscript] = useState('')
  const [interim, setInterim] = useState('')
  const [state, setState] = useState<'ready' | 'listening' | 'processing'>('ready')
  const [error, setError] = useState('')
  const [manual, setManual] = useState(false)
  const draftRef = useRef(draft)
  const recognitionRef = useRef<Recognition | null>(null)
  const timeoutRef = useRef<number | null>(null)
  const constructor = typeof window === 'undefined' ? undefined : (window as SpeechWindow).SpeechRecognition ?? (window as SpeechWindow).webkitSpeechRecognition
  const missing = missingVoiceFields(draft)

  useEffect(() => () => {
    if (timeoutRef.current !== null) window.clearTimeout(timeoutRef.current)
    recognitionRef.current?.stop()
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
  }, [])

  function speak(text: string) {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = language
    window.speechSynthesis.speak(utterance)
  }

  function startListening() {
    if (!constructor) return
    setError('')
    setInterim('')
    setState('listening')
    const recognition = new constructor()
    recognition.lang = language
    recognition.continuous = false
    recognition.interimResults = true
    let finalText = ''
    let recognitionFailed = false
    let recognitionTimedOut = false
    recognition.onstart = () => speak(missing.length ? promptFor(missing[0], language) : initialPrompt[language])
    recognition.onresult = (event) => {
      let inProgress = ''
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const phrase = event.results[index][0].transcript
        if (event.results[index].isFinal) finalText += `${phrase} `
        else inProgress += phrase
      }
      setInterim(inProgress)
    }
    recognition.onerror = (event) => {
      if (recognitionTimedOut) return
      recognitionFailed = true
      const messages: Record<string, string> = {
        'not-allowed': 'Microphone access was denied. Allow microphone access in your browser, or continue with manual entry.',
        'service-not-allowed': 'Speech recognition is blocked by this browser. You can continue with manual entry.',
        'language-not-supported': 'This browser does not support recognition for that language. Choose another language or enter details manually.',
        'no-speech': 'We did not hear anything. Try speaking again, or enter the details manually.',
        network: 'Speech recognition could not connect. Please try again or use manual entry.',
      }
      setError(messages[event.error] ?? 'We could not understand that recording. Please repeat it or use manual entry.')
      setState('ready')
    }
    recognition.onend = () => {
      if (timeoutRef.current !== null) window.clearTimeout(timeoutRef.current)
      timeoutRef.current = null
      recognitionRef.current = null
      if (recognitionTimedOut) {
        setState('ready')
        setInterim('')
        return
      }
      setState('processing')
      const captured = finalText.trim()
      if (captured) {
        setTranscript((current) => current ? `${current}\n${captured}` : captured)
        const askedField = transcript ? missing[0] : undefined
        const next = extractDonationDetails(captured, language, draftRef.current, askedField)
        draftRef.current = next
        setDraft(next)
        const stillMissing = missingVoiceFields(next)
        speak(stillMissing.length ? promptFor(stillMissing[0], language) : language === 'ta-IN' ? 'விவரங்கள் தயாராக உள்ளன. சரிபார்த்து உறுதிப்படுத்துங்கள்.' : language === 'hi-IN' ? 'विवरण तैयार हैं। कृपया जाँचकर पुष्टि करें।' : 'The details are ready. Please review and confirm them.')
        setError('')
      } else if (!recognitionFailed) {
        setError('We did not receive a clear answer. Please repeat it or fill in the details below.')
      }
      setInterim('')
      window.setTimeout(() => setState('ready'), 350)
    }
    recognitionRef.current = recognition
    try {
      recognition.start()
      timeoutRef.current = window.setTimeout(() => {
        if (recognitionRef.current !== recognition) return
        recognitionTimedOut = true
        setError('Listening timed out. Try again, or enter the details manually.')
        setState('ready')
        recognitionRef.current = null
        recognition.stop()
      }, 15000)
    } catch {
      if (timeoutRef.current !== null) window.clearTimeout(timeoutRef.current)
      timeoutRef.current = null
      recognitionRef.current = null
      setState('ready')
      setError('The microphone could not start. Please try again or switch to manual entry.')
    }
  }

  function resetVoice() {
    if (timeoutRef.current !== null) window.clearTimeout(timeoutRef.current)
    timeoutRef.current = null
    recognitionRef.current?.stop()
    recognitionRef.current = null
    const fresh = emptyVoiceDraft()
    draftRef.current = fresh
    setDraft(fresh)
    setTranscript('')
    setInterim('')
    setError('')
    setState('ready')
  }

  if (manual || !constructor) {
    return <div className="space-y-4">{!constructor && <p role="status" className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-900">Voice entry is not available in this browser. You can still register the donation manually.</p>}<div className="flex items-center justify-between gap-3"><p className="text-sm text-slate-600">Enter the donation details below. Nothing is shared until you confirm.</p>{constructor && <button type="button" onClick={() => setManual(false)} className="shrink-0 text-sm font-semibold text-emerald-800">Back to voice</button>}</div><DonationForm initial={draft} mode="create" inputMethod="manual" onSave={(fields) => onSave(fields, 'manual', null)} /></div>
  }

  return <div className="space-y-5">
    <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end"><label className="block"><span className="mb-1.5 block text-sm font-semibold text-slate-700">Choose your language</span><select className="form-control" value={language} onChange={(event) => setLanguage(event.target.value as DonationLanguage)} disabled={state !== 'ready'}>{languages.map(([code, label]) => <option value={code} key={code}>{label}</option>)}</select></label><button type="button" onClick={resetVoice} className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 px-4 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50"><RotateCcw size={16} />Start over</button></div>
    <div className="rounded-2xl bg-emerald-50/80 p-5 sm:p-6"><p className="mb-1 text-xs font-bold uppercase tracking-wider text-emerald-800">A quick voice note</p><p className="text-sm leading-relaxed text-emerald-950">{missing.length ? promptFor(missing[0], language) : 'Review what you shared, then confirm the details below.'}</p><p className="mt-2 text-xs leading-relaxed text-emerald-900/70">Recognition varies by browser and language. You can repeat any answer or switch to typing at any time.</p><div className="mt-5 flex flex-wrap items-center gap-3"><button type="button" disabled={state === 'processing'} onClick={state === 'listening' ? () => recognitionRef.current?.stop() : startListening} className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-xl px-5 py-3 text-sm font-bold text-white ${state === 'listening' ? 'bg-rose-600 hover:bg-rose-700' : 'bg-emerald-800 hover:bg-emerald-900'} disabled:cursor-wait disabled:opacity-70`}>{state === 'listening' ? <><MicOff size={18} />Stop listening</> : state === 'processing' ? <><Volume2 size={18} />Processing your answer…</> : <><Mic size={18} />{missing.length ? 'Answer this question' : 'Speak again'}</>}</button><button type="button" onClick={() => setManual(true)} className="inline-flex items-center gap-2 px-3 py-2 text-sm font-semibold text-emerald-900 hover:underline"><PenLine size={16} />Enter details manually</button></div></div>
    {(transcript || interim) && <div className="rounded-2xl border border-slate-200 bg-white p-4"><p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-400">What I heard</p><p className="whitespace-pre-line text-sm leading-relaxed text-slate-700">{transcript}{interim && <span className="text-slate-400">{transcript ? '\n' : ''}{interim}</span>}</p></div>}
    {state === 'listening' && <div className="flex items-center gap-2 text-sm font-medium text-emerald-800"><span className="size-2.5 animate-pulse rounded-full bg-rose-500" />Listening… speak naturally, then pause.</div>}
    {state === 'processing' && <p className="text-sm text-slate-500">Putting your details together…</p>}
    {error && <p role="alert" className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-900">{error}</p>}
    {missing.length === 0 && <div className="border-t border-slate-100 pt-5"><div className="mb-4"><h3 className="text-lg font-bold text-slate-900">Review your donation</h3><p className="mt-1 text-sm text-slate-500">You can edit any detail. We only publish after you confirm.</p></div><DonationForm initial={draft} mode="create" inputMethod="voice" languageCode={language} onSave={(fields) => onSave(fields, 'voice', language)} /></div>}
  </div>
}
