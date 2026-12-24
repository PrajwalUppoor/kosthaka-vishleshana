import { useState } from 'react'
import { Link } from 'react-router-dom'
import { duration, ordinal, signIn, type Chapter, type Chart, type Life, type Reading, type Sensitivity } from './api'
import { ChartGrid } from './ChartGrid'
import { Questions, Summary } from './Life'
import { ChapterView } from './ReadingView'
import { Explained, ToneMark, useMeta } from './ui'

interface Props { chart: Chart; reading: Reading; life: Life; base: string; query: string }

/** The first page: a summary in rows, then the birth chart, then common questions. */
export function Overview({ chart, reading, life, base, query }: Props) {
  const { signs, house_topics } = useMeta()
  const [house, setHouse] = useState(1)
  const verdict = (n: number) => reading.chapters.find(c => c.id === `house-${n}`)!.verdict!
  const sign = signs[(chart.lagna.sign + house - 1) % 12]
  const aspecting = chart.planets.filter(p => p.aspects.includes(house)).map(p => p.name)
  return <div className="life">
    <Summary life={life} base={base} query={query} />
    <div className="overview">
      <section className="chart-side" aria-label="Chart">
        <h2>Your birth chart</h2>
        <ChartGrid label="Birth chart" lagna={chart.lagna.sign} occupants={chart.planets} selected={house} onSelect={setHouse}
          tones={signs.map((_, i) => verdict(i + 1).tone)} highlighted={aspecting}>
          <h3 className="centre-title">{house_topics[house]}</h3>
          <p className="centre-sub">{ordinal(house)} house, {sign.name} ({sign.english}), ruled by {sign.lord}</p>
          <p className="centre-verdict">{verdict(house).text}</p>
          <Link to={`${base}/houses${query}#house-${house}`}>Read this house</Link>
        </ChartGrid>
        <p className="legend"><ToneMark tone="supportive" /><ToneMark tone="mixed" /><ToneMark tone="challenging" /></p>
        <p className="hint">
          Select a house to read it. The 1st house holds your rising sign (<Explained text="Lagna" />).
          {aspecting.length > 0 && ` Underlined planets aspect the ${ordinal(house)} house.`}
        </p>
      </section>
      <Questions list={life.questions} />
    </div>
  </div>
}

/** The finer the division, the sooner a small error in the birth time changes its Lagna. */
function lagnaHolds({ earlier, later }: { earlier: number | null; later: number | null }, minutes: number) {
  const parts = [earlier && `${duration(earlier)} earlier`, later && `${duration(later)} later`].filter(Boolean)
  return parts.length ? `Its Lagna changes if the birth was ${parts.join(' or ')}.`
    : `Its Lagna stays the same for a birth up to ${minutes} minutes earlier or later.`
}

export function Divisions({ chart, sensitivity, readings }: { chart: Chart; sensitivity: Sensitivity; readings: Chapter[] }) {
  const { signs, house_topics, vargas } = useMeta()
  const others = vargas.filter(v => v.code !== 'D1')
  const [varga, setVarga] = useState('D9')
  const [house, setHouse] = useState(1)
  const { name, purpose, in_bphs } = others.find(v => v.code === varga)!
  const lagna = signIn(chart.lagna, varga)
  const sign = signs[(lagna + house - 1) % 12]
  return <div className="overview">
    <section className="chart-side" aria-label="Chart">
      <label className="field inline"><span>Show</span>
        <select value={varga} onChange={e => setVarga(e.target.value)}>
          {others.map(v => <option key={v.code} value={v.code}>{v.code} {v.name}: {v.purpose.toLowerCase()}</option>)}
        </select>
      </label>
      <ChartGrid label={`${varga} ${name}, ${purpose}`} lagna={lagna} selected={house} onSelect={setHouse}
        occupants={chart.planets.map(p => ({ name: p.name, retrograde: p.retrograde, sign: signIn(p, varga) }))}>
        <h3 className="centre-title">{house_topics[house]}</h3>
        <p className="centre-sub">{ordinal(house)} house, {sign.name}, ruled by {sign.lord}</p>
      </ChartGrid>
      <p>
        {lagnaHolds(sensitivity.lagna_holds[varga], sensitivity.window_minutes)}
        {!['D2', 'D60'].includes(varga) && ' Every point that names a house depends on it.'}
        {!in_bphs && ' BPHS does not have this chart. It follows the rule in P.V.R. Narasimha Rao’s textbook, and other software may differ.'}
        {varga === 'D2' && ' A Hora chart uses only two signs: Simha for the Sun’s half and Karka for the Moon’s.'}
        {varga === 'D30' && ' A Trimsamsa chart never uses Karka or Simha, because the Sun and Moon rule no part of it.'}
      </p>
    </section>
    <div className="varga-reading"><ChapterView key={varga} c={readings.find(c => c.id === varga)!} /></div>
  </div>
}
