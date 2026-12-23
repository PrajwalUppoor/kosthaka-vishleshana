import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { api, type Place } from './api'

interface Props {
  id: string; value: string
  onType: (text: string) => void; onPick: (place: Place) => void; onManual: () => void
  'aria-invalid'?: true; 'aria-describedby'?: string
}

/** Search box over the offline town list. The last choice always lets the reader enter coordinates instead. */
export function PlaceField({ id, value, onType, onPick, onManual, ...aria }: Props) {
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const [found, setFound] = useState<{ query: string; places: Place[]; problem?: string }>({ query: '', places: [] })
  const list = useRef<HTMLUListElement>(null)
  const query = value.trim()
  const ready = open && query.length > 1 && found.query !== ''

  useEffect(() => {
    if (!open || query.length < 2) return
    const control = new AbortController()
    const show = (places: Place[], problem?: string) => {
      if (control.signal.aborted) return
      setFound({ query, places, problem })
      setActive(0)
    }
    const timer = setTimeout(() => {
      api<Place[]>(`/places?q=${encodeURIComponent(query)}`, { signal: control.signal }).then(p => show(p), e => show([], e.message))
    }, 250)
    return () => { clearTimeout(timer); control.abort() }
  }, [query, open])
  useEffect(() => { if (ready) list.current?.parentElement?.scrollIntoView({ block: 'nearest' }) }, [ready, found])
  useEffect(() => { list.current?.children[active]?.scrollIntoView({ block: 'nearest' }) }, [active])

  function choose(index: number) {
    setOpen(false)
    if (index < found.places.length) onPick(found.places[index])
    else onManual()
  }
  function onKeyDown(e: KeyboardEvent) {
    if (e.key === 'Escape') return setOpen(false)
    if (!ready) return
    const count = found.places.length + 1
    if (e.key === 'ArrowDown') setActive((active + 1) % count)
    else if (e.key === 'ArrowUp') setActive((active + count - 1) % count)
    // Ignore Enter until the list has caught up with the typing, so it never picks a town from an older search
    else if (e.key === 'Enter') { if (found.query === query) choose(active) }
    else return
    e.preventDefault()
  }
  const option = (index: number) => ({
    id: `${id}-option-${index}`, role: 'option', 'aria-selected': index === active,
    onPointerMove: () => setActive(index), onClick: () => choose(index),
  })

  return <div className="place-field">
    <input id={id} {...aria} role="combobox" aria-expanded={ready} aria-controls={`${id}-list`} aria-autocomplete="list"
      aria-activedescendant={ready ? `${id}-option-${active}` : undefined} value={value} maxLength={120}
      autoComplete="off" spellCheck={false} placeholder="Start typing a town"
      onChange={e => { onType(e.target.value); setOpen(true) }} onBlur={() => setOpen(false)} onKeyDown={onKeyDown} />
    {ready && <div className="places" onPointerDown={e => e.preventDefault()}>
      {found.problem ? <p role="alert">{found.problem}</p>
        : found.places.length === 0 && <p role="status">No town matches “{found.query}”. Check the spelling or try the nearest larger town.</p>}
      <ul role="listbox" id={`${id}-list`} aria-label="Matching towns" ref={list}>
        {found.places.map((place, i) => <li key={place.name} {...option(i)}>
          <strong>{place.town}{place.also && <span> (also {place.also})</span>}</strong>
          <span>{place.area}</span>
        </li>)}
        <li className="manual" {...option(found.places.length)}>Enter latitude and longitude instead</li>
      </ul>
    </div>}
  </div>
}
