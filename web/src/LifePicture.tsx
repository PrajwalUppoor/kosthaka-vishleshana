import { useState, type PointerEvent } from 'react'
import { month, monthSpan, type Life, type Row } from './api'

type Span = Row['spans'][number]
interface Pick { row: Row; span: Span }

const time = (iso: string) => Date.parse(iso)
const named = ({ row, span }: Pick) => row.id === 'major' ? `${span.label} major period` : row.label.replace(/s$/, '')

/** Every major period, Sade Sati and transit window on one line of years. */
export function LifePicture({ life }: { life: Life }) {
  const rows = life.picture.filter(r => r.spans.length), all = rows.flatMap(row => row.spans.map(span => ({ row, span })))
  const from = time(life.born), to = Math.max(...all.map(p => time(p.span.end)))
  const place = (iso: string) => (time(iso) - from) / (to - from) * 100
  const [tapped, setTapped] = useState<Pick | null>(null)
  const [under, setUnder] = useState<Pick | null>(null)
  const pick = under ?? tapped

  // Windows can be a hair wide, so the nearest bar in the row answers instead of the one exactly under the finger
  const nearest = (row: Row, e: PointerEvent<HTMLElement> | React.MouseEvent<HTMLElement>): Pick => {
    const { left, width } = e.currentTarget.getBoundingClientRect()
    const at = from + (e.clientX - left) / width * (to - from)
    const gap = (s: Span) => Math.max(time(s.start) - at, at - time(s.end), 0)
    return { row, span: row.spans.reduce((a, b) => gap(b) < gap(a) ? b : a) }
  }

  const first = new Date(from).getUTCFullYear(), last = new Date(to).getUTCFullYear()
  const step = last - first > 60 ? 20 : last - first > 25 ? 10 : last - first > 12 ? 5 : 2
  const years = []
  for (let y = Math.ceil(first / step) * step; y <= last; y += step) {
    const x = place(`${y}-01-01`)
    if (x >= 0 && x < 94) years.push({ y, x })
  }
  const now = time(life.as_of) > from && time(life.as_of) < to ? place(life.as_of) : null

  return <section className="picture">
    <h2>Your life in one picture</h2>
    <div className="plot" role="img" aria-label={`Life periods and windows from ${first} to ${last}. The same dates are in the list below.`}>
      <div className="plot-years">{years.map(({ y, x }) => <span key={y} style={{ left: `${x}%` }}>{y}</span>)}</div>
      {rows.map(row => <div key={row.id} className={`plot-row ${row.id}`}>
        <span className="plot-label">{row.label}</span>
        <div className="track" onClick={e => setTapped(nearest(row, e))} onPointerLeave={() => setUnder(null)}
          onPointerMove={e => { if (e.pointerType === 'mouse') setUnder(nearest(row, e)) }}>
          {row.spans.map(s => <span key={s.start} style={{ left: `${place(s.start)}%`, width: `${place(s.end) - place(s.start)}%` }}
            className={['bar', pick?.span === s && 'is-picked', row.id === 'major' && s.start <= life.as_of && life.as_of < s.end && 'is-running'].filter(Boolean).join(' ')}>
            {row.id === 'major' && <span>{s.label}</span>}</span>)}
          {now !== null && <span className="now-line" style={{ left: `${now}%` }} />}
        </div>
      </div>)}
      {now !== null && <div className="plot-now"><span style={{ left: `${now}%` }}>Now</span></div>}
    </div>
    <p className="picked">{pick ? <><strong>{monthSpan(pick.span)}</strong> {named(pick)}</> : 'Choose a bar to see its dates.'}</p>
    <details>
      <summary>All of these dates as a list</summary>
      <div className="scroll" tabIndex={0} role="region" aria-label="Dates in the picture"><table>
        <thead><tr><th scope="col">What</th><th scope="col">From</th><th scope="col">To</th></tr></thead>
        <tbody>{all.map(p => <tr key={p.row.id + p.span.start}>
          <th scope="row">{named(p)}</th><td>{month(p.span.start)}</td><td>{month(p.span.end)}</td></tr>)}</tbody>
      </table></div>
    </details>
  </section>
}
