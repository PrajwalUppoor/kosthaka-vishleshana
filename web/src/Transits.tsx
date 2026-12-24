import { clock, day, offset, useApi, type Day } from './api'
import { ChartGrid } from './ChartGrid'
import { ChapterView } from './ReadingView'
import { Explained, Loading, Problem } from './ui'

const shift = (iso: string, days: number) => {
  const date = new Date(`${iso}T00:00:00Z`)
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

interface Props { id: string; date: string; lagna: number; tzOffset: number; onDate: (iso: string) => void }

export function Transits({ id, date, lagna, tzOffset, onDate }: Props) {
  const { data, error, reload } = useApi<Day>(`/people/${id}/day?as_of=${encodeURIComponent(date)}`)
  const zone = offset(tzOffset)
  return <>
    <h2>Transits for {day(date)}</h2>
    <div className="day-steps">
      <button className="button" onClick={() => onDate(shift(date, -1))}>Previous day</button>
      <button className="button" onClick={() => onDate(shift(date, 1))}>Next day</button>
    </div>
    {error ? <Problem error={error} retry={reload} /> : !data ? <Loading /> : <div className="overview">
      <section className="chart-side" aria-label="Transit chart">
        <ChartGrid label={`Transits on ${day(data.as_of)}`} lagna={lagna} occupants={data.bodies}>
          <h3 className="centre-title">Transits</h3>
          <p className="centre-sub">{day(data.as_of)} at noon</p>
        </ChartGrid>
        <p className="hint">Planets at noon ({zone}, the birth place’s clock), in houses counted from the birth <Explained text="Lagna" />.</p>
        <h3>Changes this day</h3>
        {data.moves.length === 0 ? <p>No planet changes sign or nakshatra.</p>
          : <ul className="moves">{data.moves.map(m => <li key={m.body + m.kind + m.at}>
            <span>{clock(m.at)}</span> {m.body} enters {m.enters}{m.kind === 'nakshatra' && ' nakshatra'}
          </li>)}</ul>}
      </section>
      <div className="varga-reading"><ChapterView c={data.chapter} /></div>
    </div>}
  </>
}
