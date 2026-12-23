import { useState } from 'react'
import { Link } from 'react-router-dom'
import { duration, ordinal, signIn, type Chapter, type Chart, type Reading, type Sensitivity } from './api'
import { ChartGrid } from './ChartGrid'
import { ChapterView } from './ReadingView'
import { Explained, ToneMark, useMeta } from './ui'

const AREAS = ['self', 'career', 'wealth', 'relationships', 'wellbeing']

/** The finer the division, the sooner a small error in the birth time changes its Lagna. */
function lagnaHolds({ earlier, later }: { earlier: number | null; later: number | null }, minutes: number) {
  const parts = [earlier && `${duration(earlier)} earlier`, later && `${duration(later)} later`].filter(Boolean)
  return parts.length ? `Its Lagna changes if the birth was ${parts.join(' or ')}.`
    : `Its Lagna stays the same for a birth up to ${minutes} minutes earlier or later.`
}

interface Props { chart: Chart; reading: Reading; sensitivity: Sensitivity; vargas: Chapter[]; base: string; query: string }

export function Overview({ chart, reading, sensitivity, vargas: readings, base, query }: Props) {
  const { signs, house_topics, vargas } = useMeta()
  const [varga, setVarga] = useState('D1')
  const [house, setHouse] = useState(1)
  const chapter = (id: string) => reading.chapters.find(c => c.id === id)!
  const link = (id: string) => `${base}/reading${query}#${id}`

  const birth = varga === 'D1'
  const { name, purpose, in_bphs } = vargas.find(v => v.code === varga)!
  const lagna = signIn(chart.lagna, varga)
  const occupants = chart.planets.map(p => ({ name: p.name, retrograde: p.retrograde, sign: signIn(p, varga) }))
  const tones = signs.map((_, i) => chapter(`house-${i + 1}`).verdict!.tone)
  const sign = signs[(lagna + house - 1) % 12]
  const aspecting = birth ? chart.planets.filter(p => p.aspects.includes(house)).map(p => p.name) : []

  return <div className="overview">
    <section className="chart-side" aria-label="Chart">
      <label className="field inline"><span>Show</span>
        <select value={varga} onChange={e => setVarga(e.target.value)}>
          {vargas.map(v => <option key={v.code} value={v.code}>{v.code} {v.name}: {v.purpose.toLowerCase()}</option>)}
        </select>
      </label>
      <ChartGrid label={`${varga} ${name}, ${purpose}`} lagna={lagna} occupants={occupants} selected={house} onSelect={setHouse}
        tones={birth ? tones : undefined} highlighted={aspecting}>
        <h2>{house_topics[house]}</h2>
        <p className="centre-sub">{ordinal(house)} house, {sign.name}, ruled by {sign.lord}</p>
        {birth && <>
          <p className="centre-verdict">{chapter(`house-${house}`).verdict!.text}</p>
          <Link to={link(`house-${house}`)}>Read this house</Link>
        </>}
      </ChartGrid>
      {birth && <p className="legend"><ToneMark tone="supportive" /><ToneMark tone="mixed" /><ToneMark tone="challenging" /></p>}
      {!birth && <p>
        {lagnaHolds(sensitivity.lagna_holds[varga], sensitivity.window_minutes)}
        {!['D2', 'D60'].includes(varga) && ' Every point that names a house depends on it.'}
        {!in_bphs && ' BPHS does not have this chart. It follows the rule in P.V.R. Narasimha Rao’s textbook, and other software may differ.'}
        {varga === 'D2' && ' A Hora chart uses only two signs: Simha for the Sun’s half and Karka for the Moon’s.'}
        {varga === 'D30' && ' A Trimsamsa chart never uses Karka or Simha, because the Sun and Moon rule no part of it.'}
      </p>}
      <p className="hint">
        Select a house to {birth ? 'read it' : 'see its sign and ruler'}. The corner line marks the <Explained text="Lagna" />.
        {aspecting.length > 0 && ` Underlined planets aspect the ${ordinal(house)} house.`}
      </p>
    </section>
    {!birth ? <div className="varga-reading"><ChapterView key={varga} c={readings.find(c => c.id === varga)!} /></div>
      : <section className="summary" aria-label="Summary">
      {reading.headline.map((line, i) => <p key={i} className={i ? undefined : 'lead'}><Explained text={line} /></p>)}
      <h2>Areas of life</h2>
      <ul className="areas">{AREAS.map(chapter).map(c => <li key={c.id}>
        <Link to={link(c.id)}><strong>{c.title}</strong><span>{c.verdict!.text}</span></Link>
        <ToneMark tone={c.verdict!.tone} />
      </li>)}</ul>
    </section>}
  </div>
}
