import { useCallback, useEffect, useState } from 'react'
import { dropUnsaved, isUnsaved, keepUnsaved, unsavedDetails, unsavedIds, type Details } from './unsaved'

export type Tone = 'supportive' | 'mixed' | 'challenging' | 'neutral'
export interface Person {
  id: string; name: string; gender: string; birth_local: string; place: string; lat: number; lon: number
  timezone: string; tz_offset: number; notes: string
}
export interface AccountState { accounts: boolean; username: string | null }
export interface PersonRow { person: Person; lagna: string; moon: string; nakshatra: string }
export interface Place { name: string; town: string; area: string; also: string; lat: number; lon: number; timezone: string }
export interface Meta {
  engine: string; ayanamsha: string; node: string; houses: string
  signs: { name: string; english: string; lord: string }[]
  house_topics: Record<string, string>; glossary: Record<string, string>; questions: string[]; timezones: string[]
  first_day: string; last_day: string; years_ahead: number; sav_low: number; sav_high: number
  vargas: { code: string; name: string; purpose: string; in_bphs: boolean }[]
}
export interface Varga { sign: number; house: number; dignity: string | null }
export interface Point {
  name: string; longitude: number; sign: number; degree_text: string; nakshatra: string; nakshatra_lord: string; pada: number
  vargas: Record<string, Varga>  // 'D2' to 'D60'
}
export interface Planet extends Point {
  house: number; rules: number[]; dignity: string | null; retrograde: boolean; combust: boolean
  vargottama: boolean; aspects: number[]
}
export interface Chart {
  ayanamsha_text: string; tithi: number; waxing: boolean; lagna: Point; planets: Planet[]
  karakas: { code: string; name: string; signifies: string; planet: string }[]
  arudhas: { code: string; house: number; lord: string; sign: number; falls_in: number }[]
  bav: Record<string, number[]>; sav: number[]
}
export interface Sensitivity {
  level: 'critical' | 'caution' | 'stable'; window_minutes: number
  changes: { direction: string; seconds: number; what: string; before: string; after: string; effects: string[] }[]
  lagna_holds: Record<string, { earlier: number | null; later: number | null }>
}
export interface Rising { when: 'given' | 'earlier' | 'later'; seconds: number; sign: string; english: string; text: string }
export interface Untimed {
  character: string; chapter: Chapter; hidden: string[]
  places: { planet: string; signs: string[]; dignity: string | null }[]
}
/** Without a birth time the server sends only `untimed`. */
export type AnyChart = ChartView | { person: Person; untimed: Untimed }
export interface SkyBody { name: string; longitude: number; sign: number; retrograde: boolean }
export interface Entry {
  start: string; end: string; age_from: number; age_to: number; stage: string; kind: string; title: string
  areas: string[]; statement: Statement; running: boolean; moments: Entry[]
}
export interface Row { id: string; label: string; spans: { start: string; end: string; label: string }[] }
export interface Portrait { character: string; shadow: string }
export interface Life {
  as_of: string; born: string; past: Entry[]; ahead: Entry[]
  summary: { label: string; text: string; tone: Tone; to: string }[]; picture: Row[]; questions: Statement[]
}
export interface ChartView {
  person: Person; chart: Chart; portrait: Portrait; rising: Rising[]; sensitivity: Sensitivity; vargas: Chapter[]; vimsopaka: Strength[]
}
export interface Strength { planet: string; scores: Record<string, number>; grade: string; effect: string }
export interface Statement {
  title: string; text: string; tone: Tone; evidence: string[]; counter: string[]
  source: { ref: string; status: string }
}
export interface Chapter {
  id: string; title: string; intro: string; statements: Statement[]
  verdict: { tone: Tone; text: string; supports: number; strains: number } | null
}
export interface Reading { as_of: string; headline: string[]; chapters: Chapter[] }
export interface LayerView {
  id: 'birth' | 'varga' | 'gochara'; title: string; intro: string; first: number; focus: number
  bodies: { name: string; sign: number; retrograde: boolean }[]
  links: { planet: string; kind: 'inside' | 'aspect' | 'conjunction'; sign: number; tone: Tone }[]
  statements: Statement[]; verdict: { tone: Tone; text: string; supports: number; strains: number }
}
export interface Bhava {
  house: number; title: string; covers: string; lord: string; layers: LayerView[]
  outcome: { answer: 'yes' | 'later' | 'unclear' | 'effort'; title: string; text: string; timing: Statement }
}
export interface LayersView { as_of: string; bhavas: Bhava[] }
export interface Period { lord: string; start: string; end: string; sub: Period[] }
export interface TransitWindow { start: string; end: string; targets: string[]; houses: number[] }
export interface Timeline {
  as_of: string; dasha: { lord_at_birth: string; balance_years: number; periods: Period[] }
  active: string[]; windows: { relationship: TransitWindow[]; career: TransitWindow[] }
}
export interface Reply {
  question: string; understood: string; title: string; text: string; rule: string; about: string; on: string
  steps: { why: string; found: string; rule: string }[]; statements: Statement[]; next: string[]
}
export interface Day {
  as_of: string; moment: string; chapter: Chapter
  moves: { body: string; kind: 'sign' | 'nakshatra'; enters: string; at: string }[]
  bodies: { name: string; sign: number; degree_text: string; retrograde: boolean; house: number }[]
}
export interface MatchView {
  bride: Person; groom: Person
  match: {
    total: number; maximum: number; cautions: string[]
    kootas: { name: string; meaning: string; score: number; maximum: number; note: string }[]
    windows: { start: string; end: string; bride: string[]; groom: string[] }[]
  }
}

export const timeKnown = (p: Person) => p.birth_local.includes('T')
export const bornAt = (p: Person) => timeKnown(p) ? `${day(p.birth_local)} at ${clock(p.birth_local)}` : `${day(p.birth_local)}, time not known`

/** Sign of a body in any chart, the birth chart (D1) included. */
export const signIn = (p: Point, code: string) => code === 'D1' ? p.sign : p.vargas[code].sign
export const clock = (iso: string) => iso.slice(11, 16)
export const duration = (seconds: number) =>
  [seconds >= 60 && `${Math.floor(seconds / 60)} min`, seconds % 60 && `${seconds % 60} s`].filter(Boolean).join(' ')

export class ApiError extends Error {
  status: number
  fields: Record<string, string>
  constructor(message: string, status: number, fields: Record<string, string> = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

interface Options { method?: string; body?: unknown; signal?: AbortSignal }

async function send<T>(path: string, { method, body, signal }: Options = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api/v1${path}`, {
      method, signal,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch (error) {
    if (signal?.aborted) throw error
    const atHome = ['127.0.0.1', 'localhost'].includes(location.hostname)
    throw new ApiError(atHome ? 'Jyotish is not running. Start it again with start.ps1, then retry.'
      : 'Jyotish cannot be reached. Check your connection, then retry.', 0)
  }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const message = typeof data?.detail === 'string' ? data.detail : 'Something went wrong on the server.'
    throw new ApiError(message, response.status, data?.fields)
  }
  return data as T
}

/** Sends a request. Unsaved charts use the same paths as saved people and are answered from this tab's details. */
export async function api<T>(path: string, options: Options = {}): Promise<T> {
  const { method = 'GET', body, signal } = options
  if (path === '/unsaved') {
    if (method === 'POST') {
      await send('/analyse/person', { method: 'POST', body })
      return { id: keepUnsaved(body as Details) } as T
    }
    return await Promise.all(unsavedIds().map(async id => {
      const row = await send<PersonRow>('/analyse/row', { method: 'POST', body: unsavedDetails(id), signal })
      return { ...row, person: { ...row.person, id } }
    })) as T
  }
  const [route, query = ''] = path.split('?')
  const [, area, id, view = 'person'] = route.split('/')
  if (area === 'people' && isUnsaved(id)) {
    if (method === 'DELETE') return dropUnsaved(id) as T
    const details = method === 'PUT' ? body : unsavedDetails(id)
    if (!details) throw new ApiError('This chart was not saved, and its details are no longer in this browser tab.', 404)
    const data = await send<Person & { person?: Person }>(`/analyse/${view}?${query}`,
      { method: 'POST', body: view === 'ask' ? { ...body as object, person: details } : details, signal })
    if (method === 'PUT') keepUnsaved(details as Details, id)
    return (view === 'person' ? { ...data, id } : data.person ? { ...data, person: { ...data.person, id } } : data) as T
  }
  if (area === 'match') {
    const pair = new URLSearchParams(query), sides = [pair.get('bride') ?? '', pair.get('groom') ?? '']
    if (sides.some(isUnsaved)) {
      const [bride, groom] = sides.map(side => isUnsaved(side) ? unsavedDetails(side) : side)
      if (!bride || !groom) throw new ApiError('One of these charts was not saved and is no longer in this browser tab.', 404)
      return send('/analyse/match', { method: 'POST', body: { bride, groom }, signal })
    }
  }
  return send(path, options)
}

export function useApi<T>(path: string | null) {
  const [state, setState] = useState<{ path: string | null; data?: T; error?: ApiError }>({ path: null })
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    if (!path) return
    const control = new AbortController()
    api<T>(path, { signal: control.signal })
      .then(data => { if (!control.signal.aborted) setState({ path, data }) })
      .catch(error => { if (!control.signal.aborted) setState({ path, error }) })
    return () => control.abort()
  }, [path, attempt])
  const reload = useCallback(() => { setState({ path: null }); setAttempt(n => n + 1) }, [])
  // Never show one person's data under another's address
  const current = state.path === path
  return { data: current ? state.data : undefined, error: current ? state.error : undefined, reload }
}

const format = (iso: string, options: Intl.DateTimeFormatOptions) =>
  new Date(`${iso.slice(0, 10)}T00:00:00`).toLocaleDateString('en-GB', options)
export const day = (iso: string) => format(iso, { day: 'numeric', month: 'short', year: 'numeric' })
export const month = (iso: string) => format(iso, { month: 'short', year: 'numeric' })
export const monthSpan = (w: { start: string; end: string }) =>
  month(w.start) === month(w.end) ? month(w.start) : `${month(w.start)} to ${month(w.end)}`
export const ordinal = (n: number) => n + (['', 'st', 'nd', 'rd'][n] || 'th')
export const offset = (hours: number) => {
  const minutes = Math.round(Math.abs(hours) * 60)
  return `UTC${hours < 0 ? '−' : '+'}${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, '0')}`
}
export const coordinates = (lat: number, lon: number) =>
  `${Math.abs(lat).toFixed(2)}° ${lat < 0 ? 'S' : 'N'}, ${Math.abs(lon).toFixed(2)}° ${lon < 0 ? 'W' : 'E'}`
/** The nodes always move backwards, so saying so tells the reader nothing. */
export const notablyRetrograde = (p: { name: string; retrograde?: boolean }) =>
  Boolean(p.retrograde) && p.name !== 'Rahu' && p.name !== 'Ketu'
