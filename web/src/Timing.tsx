import { useState } from 'react'
import { day, monthSpan, useApi, type Period, type Timeline, type TransitWindow } from './api'
import { Explained, Loading, Problem, useMeta } from './ui'

export function Timing({ id, on }: { id: string; on: string | null }) {
  const { years_ahead } = useMeta()
  const query = on ? `?as_of=${encodeURIComponent(on)}` : ''
  const time = useApi<Timeline>(`/people/${id}/timeline${query}`)
  if (time.error) return <Problem error={time.error} retry={time.reload} />
  if (!time.data) return <Loading />
  return <div className="timing">
    <Periods key={time.data.as_of} time={time.data} />
    <section>
      <h2>Transit windows, next {years_ahead} years</h2>
      <p>Times when Jupiter and Saturn both touch the same area of the chart (a <Explained text="double transit" />). The subject tends to come forward then. It does not promise an event.</p>
      <div className="two">
        <Windows title="Relationships" list={time.data.windows.relationship} />
        <Windows title="Career" list={time.data.windows.career} />
      </div>
    </section>
  </div>
}

function Periods({ time }: { time: Timeline }) {
  const { periods } = time.dasha
  // The server decides what is running; match its answer instead of repeating the date arithmetic
  const now = periods.findIndex(p => p.lord === time.active[0] && p.end.slice(0, 10) >= time.as_of && p.start.slice(0, 10) <= time.as_of)
  const [open, setOpen] = useState(Math.max(now, 0))
  const chosen = periods[open]
  const running = (p: Period, level: number, parent: boolean) => parent && p.lord === time.active[level]
  const years = (p: Period) => (Date.parse(p.end) - Date.parse(p.start)) / 3.15576e10
  return <section>
    <h2>Life periods</h2>
    <p>{time.active.length
      ? <>Running on {day(time.as_of)}: <strong>{time.active[0]}</strong> major period (<Explained text="Mahadasha" />), <strong>{time.active[1]}</strong> sub-period (<Explained text="Antardasha" />), <strong>{time.active[2]}</strong> part (<Explained text="Pratyantardasha" />).</>
      : `No period covers ${day(time.as_of)}.`} Choose a major period to see its parts.</p>
    <div className="life-bar" role="group" aria-label="Major periods">{periods.map((p, i) =>
      <button key={p.start} type="button" style={{ flexGrow: years(p) }} aria-pressed={i === open} className={i === now ? 'is-now' : undefined}
        aria-label={`${p.lord}, ${p.start.slice(0, 4)} to ${p.end.slice(0, 4)}${i === now ? ', running' : ''}`} onClick={() => setOpen(i)}>
        <strong>{p.lord}</strong><span>{p.start.slice(0, 4)}</span>
      </button>)}</div>
    <h3>{chosen.lord} major period, {day(chosen.start)} to {day(chosen.end)}</h3>
    <div className="sub-periods" key={open}>{chosen.sub.map(a => {
      const isNow = running(a, 1, open === now)
      return <details key={a.start} open={isNow || undefined}>
        <summary><strong>{a.lord}</strong> <span>{day(a.start)} to {day(a.end)}</span>{isNow && <em>Running</em>}</summary>
        <ul>{a.sub.map(x => <li key={x.start} className={running(x, 2, isNow) ? 'is-now' : undefined}>
          <span>{x.lord}</span><span>{day(x.start)} to {day(x.end)}</span>
        </li>)}</ul>
      </details>
    })}</div>
  </section>
}

function Windows({ title, list }: { title: string; list: TransitWindow[] }) {
  return <div>
    <h3>{title}</h3>
    {list.length === 0 ? <p>None in this span.</p> : <ul className="windows">{list.map(w =>
      <li key={w.start}><strong>{monthSpan(w)}</strong><span>{w.targets.join(', ')}</span></li>)}</ul>}
  </div>
}
