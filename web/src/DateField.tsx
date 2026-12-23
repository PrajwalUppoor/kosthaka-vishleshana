import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { day } from './api'

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
const WEEKDAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
const YEARS = 20 // shown on one page

// Calendar days are handled in UTC so that no local clock change can shift them
const utc = (y: number, m: number, d: number) => new Date(Date.UTC(y, m, d))
const iso = (date: Date) => date.toISOString().slice(0, 10)
const longDate = (date: Date) => `${WEEKDAYS[date.getUTCDay()]}, ${date.getUTCDate()} ${MONTHS[date.getUTCMonth()]} ${date.getUTCFullYear()}`
export const today = () => { const n = new Date(); return iso(utc(n.getFullYear(), n.getMonth(), n.getDate())) }

/** Reads 15/8/1995, 15-08-1995, 15 Aug 1995, August 15 1995, 15081995 or 1995-08-15. Returns '' for anything else. */
export function readDate(text: string): string {
  const t = text.trim().toLowerCase().replace(/(\d)(st|nd|rd|th)\b/, '$1')
  let y = 0, m = 0, d = 0
  let found = /^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/.exec(t)
  if (found) [y, m, d] = found.slice(1).map(Number)
  else if ((found = /^(\d{1,2})[-/.\s]+(\d{1,2})[-/.\s]+(\d{4})$/.exec(t) ?? /^(\d\d)(\d\d)(\d{4})$/.exec(t))) [d, m, y] = found.slice(1).map(Number)
  else {
    const word = /[a-z]{3,}/.exec(t)?.[0]
    const numbers = t.match(/\d+/g) ?? []
    if (!word || numbers.length !== 2 || numbers[0].length > 2 || numbers[1].length !== 4) return ''
    m = MONTHS.findIndex(name => name.toLowerCase().startsWith(word)) + 1
    ;[d, y] = numbers.map(Number)
  }
  if (y < 1000 || m < 1) return ''
  const date = utc(y, m - 1, d)
  return date.getUTCMonth() === m - 1 && date.getUTCDate() === d ? iso(date) : ''
}

interface Props {
  id: string; value: string; min: string; max: string; onChange: (iso: string) => void
  /** Repeat the date in full below the box, so a swapped day and month is noticed */
  confirm?: boolean
  'aria-invalid'?: true; 'aria-describedby'?: string
}

export function DateField({ id, value, min, max, onChange, confirm, ...aria }: Props) {
  const [text, setText] = useState(value && day(value))
  const [open, setOpen] = useState(false)
  const typing = useRef(false)
  const box = useRef<HTMLDivElement>(null)
  const button = useRef<HTMLButtonElement>(null)

  useEffect(() => { if (!typing.current) setText(value && day(value)) }, [value])
  useEffect(() => {
    if (!open) return
    const outside = (e: Event) => { if (!box.current?.contains(e.target as Node)) setOpen(false) }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('focusin', outside)
    return () => { document.removeEventListener('pointerdown', outside); document.removeEventListener('focusin', outside) }
  }, [open])

  function close() { setOpen(false); button.current?.focus() }
  function type(next: string) {
    typing.current = true
    setText(next)
    onChange(readDate(next))
  }
  function finishTyping() {
    typing.current = false
    if (value && readDate(text) === value) setText(day(value))
  }

  return <div className="date-field" ref={box} onKeyDown={e => {
    if (e.key === 'Escape' && open) { e.stopPropagation(); close() }
  }}>
    <div className="joined">
      <input id={id} {...aria} value={text} placeholder="15 Aug 1995" autoComplete="off" spellCheck={false}
        onChange={e => type(e.target.value)} onBlur={finishTyping} />
      <button type="button" ref={button} aria-label="Open calendar" aria-expanded={open} onClick={() => setOpen(o => !o)}>
        <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.75">
          <path d="M4 6h16v14H4zM4 10.5h16M8.5 3.5V8M15.5 3.5V8" /></svg>
      </button>
    </div>
    {confirm && value && <p className="chosen" role="status">{longDate(utc(...parts(value)))}</p>}
    {open && <Calendar value={value} min={min} max={max} pick={v => { typing.current = false; onChange(v); setText(day(v)); close() }} />}
  </div>
}

const parts = (v: string) => { const [y, m, d] = v.split('-').map(Number); return [y, m - 1, d] as const }

type View = 'years' | 'months' | 'days'
const COLUMNS: Record<View, number> = { years: 4, months: 3, days: 7 }

/** Year, then month, then day: three taps reach any birth date. The arrow keys move within each step. */
function Calendar({ value, min, max, pick }: { value: string; min: string; max: string; pick: (iso: string) => void }) {
  const now = today()
  const inside = (v: string) => (v < min ? min : v > max ? max : v)
  const [view, setView] = useState<View>(value ? 'days' : 'years')
  const [cursor, setCursor] = useState(() => inside(value || '1990-01-01'))
  const grid = useRef<HTMLDivElement>(null)
  const follow = useRef(true) // move focus to the cursor after a key press or a change of step, not after paging by mouse
  const [y, m, d] = parts(cursor)

  useEffect(() => { grid.current?.parentElement?.scrollIntoView({ block: 'nearest' }) }, [view])
  useEffect(() => {
    if (follow.current) grid.current?.querySelector<HTMLElement>('[tabindex="0"]')?.focus()
    follow.current = false
  }, [cursor, view])

  const lastDay = (year: number, month: number) => utc(year, month + 1, 0).getUTCDate()
  function move(steps: number, unit: View) {
    if (unit === 'days') return setCursor(inside(iso(utc(y, m, d + steps))))
    const total = y * 12 + m + steps * (unit === 'years' ? 12 : 1)
    const year = Math.floor(total / 12), month = total - year * 12
    setCursor(inside(iso(utc(year, month, Math.min(d, lastDay(year, month))))))
  }
  const page = (direction: number) =>
    view === 'days' ? move(direction, 'months') : view === 'months' ? move(direction, 'years') : move(direction * YEARS, 'years')
  function show(next: View) { follow.current = true; setView(next) }

  function onKeyDown(e: KeyboardEvent) {
    const row = COLUMNS[view]
    const steps = ({ ArrowLeft: -1, ArrowRight: 1, ArrowUp: -row, ArrowDown: row } as Record<string, number>)[e.key]
    if (!steps && e.key !== 'PageUp' && e.key !== 'PageDown') return
    e.preventDefault()
    follow.current = true
    if (steps) move(steps, view)
    else page(e.key === 'PageUp' ? -1 : 1)
  }

  const firstYear = Math.floor(y / YEARS) * YEARS
  const cell = (key: string, label: string | number, first: string, last: string, isCursor: boolean, chosen: boolean, current: boolean, choose: () => void, name?: string) =>
    <button key={key} type="button" tabIndex={isCursor ? 0 : -1} disabled={last < min || first > max} aria-label={name}
      aria-pressed={chosen} aria-current={current ? 'date' : undefined} onClick={choose}>{label}</button>
  const pad = (n: number) => String(n).padStart(2, '0')
  const go = (year: number, month: number, next: View) => {
    setCursor(inside(iso(utc(year, month, Math.min(d, lastDay(year, month))))))
    show(next)
  }

  return <div className="calendar" role="dialog" aria-label="Calendar">
    <div className="calendar-head">
      <button type="button" className="step" aria-label="Earlier" onClick={() => page(-1)}><Chevron left /></button>
      <div>
        {view === 'years' && <strong>{firstYear} to {firstYear + YEARS - 1}</strong>}
        {view === 'days' && <button type="button" className="jump" onClick={() => show('months')} aria-label={`${MONTHS[m]}, change month`}>{MONTHS[m]}</button>}
        {view !== 'years' && <button type="button" className="jump" onClick={() => show('years')} aria-label={`${y}, change year`}>{y}</button>}
      </div>
      <button type="button" className="step" aria-label="Later" onClick={() => page(1)}><Chevron /></button>
    </div>
    {view === 'days' && <div className="weekdays" aria-hidden="true">{WEEKDAYS.map(w => <span key={w}>{w.slice(0, 2)}</span>)}</div>}
    <div className={`calendar-grid ${view}`} ref={grid} onKeyDown={onKeyDown}>
      {view === 'years' && Array.from({ length: YEARS }, (_, i) => firstYear + i).map(year =>
        cell(`${year}`, year, `${year}-01-01`, `${year}-12-31`, year === y, value.startsWith(`${year}-`), now.startsWith(`${year}-`), () => go(year, m, 'months')))}
      {view === 'months' && MONTHS.map((month, i) => {
        const key = `${y}-${pad(i + 1)}`
        return cell(key, month.slice(0, 3), `${key}-01`, `${key}-31`, i === m, value.startsWith(key), now.startsWith(key), () => go(y, i, 'days'), `${month} ${y}`)
      })}
      {view === 'days' && <>
        {Array.from({ length: utc(y, m, 1).getUTCDay() }, (_, i) => <span key={`gap${i}`} />)}
        {Array.from({ length: lastDay(y, m) }, (_, i) => {
          const date = utc(y, m, i + 1), key = iso(date)
          return cell(key, i + 1, key, key, i + 1 === d, key === value, key === now, () => pick(key), longDate(date))
        })}
      </>}
    </div>
  </div>
}

const Chevron = ({ left }: { left?: boolean }) =>
  <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2">
    <path d={left ? 'M15 5l-7 7 7 7' : 'M9 5l7 7-7 7'} /></svg>
