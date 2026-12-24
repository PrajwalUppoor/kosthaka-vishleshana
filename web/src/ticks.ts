import { isUnsaved } from './unsaved'

// Ticks for a saved person stay in this browser; those for an unsaved chart go with the tab
const PREFIX = 'jyotish-fits-'
const store = (id: string) => isUnsaved(id) ? sessionStorage : localStorage

export function readTicks(id: string): string[] {
  try { return JSON.parse(store(id).getItem(PREFIX + id) ?? '[]') } catch { return [] }
}
export function saveTicks(id: string, ticks: string[]) {
  try { store(id).setItem(PREFIX + id, JSON.stringify(ticks)) } catch { /* storage is blocked */ }
}
export function forgetTicks(id?: string) {
  try {
    for (const area of [localStorage, sessionStorage]) {
      for (const key of Object.keys(area)) if (id ? key === PREFIX + id : key.startsWith(PREFIX)) area.removeItem(key)
    }
  } catch { /* storage is blocked */ }
}
