/** Charts opened without saving. The birth details stay in this browser tab and go to the server only to be calculated. */
import { forgetTicks } from './ticks'

export type Details = Record<string, unknown>

const KEY = 'jyotish-unsaved'
let kept: Record<string, Details> = {}
try { kept = JSON.parse(sessionStorage.getItem(KEY) ?? '{}') } catch { /* storage is blocked: memory still works */ }
function store() {
  try { sessionStorage.setItem(KEY, JSON.stringify(kept)) } catch { /* as above */ }
}

export const isUnsaved = (id = '') => id.startsWith('unsaved-')
export const unsavedIds = () => Object.keys(kept)
export const unsavedDetails = (id: string): Details | undefined => kept[id]
export function keepUnsaved(details: Details, id = `unsaved-${Date.now().toString(36)}`) {
  kept[id] = details
  store()
  return id
}
export function dropUnsaved(id: string) {
  delete kept[id]
  store()
}
export function dropAllUnsaved() {
  kept = {}
  store()
  forgetTicks()
}
