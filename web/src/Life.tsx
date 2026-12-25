import { useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { month, monthSpan, type Entry, type Life, type Statement } from './api'
import { LifePicture } from './LifePicture'
import { Why } from './ReadingView'
import { readTicks, saveTicks } from './ticks'
import { Explained, ToneMark, useMeta } from './ui'

const ages = (e: Entry) => e.age_from === e.age_to ? `age ${e.age_from}` : `age ${e.age_from} to ${e.age_to}`

function Dated({ e, children }: { e: Entry; children?: ReactNode }) {
  return <li className={e.running ? 'dated is-now' : 'dated'}>
    <p className="when"><strong>{monthSpan(e)}</strong><span>{ages(e)}{e.running && ', now'}</span></p>
    <div className="what">
      <div className="statement-head"><h3>{e.title}</h3>{e.statement.tone !== 'neutral' && <ToneMark tone={e.statement.tone} />}</div>
      <p><Explained text={e.statement.text} /></p>
      {children}
      <Why s={e.statement} title={e.statement.title} />
    </div>
  </li>
}

/** Past periods by age. What someone ticks stays in their own browser. */
export function SoFar({ life, id }: { life: Life; id: string }) {
  const [ticks, setTicks] = useState(() => readTicks(id))
  const toggle = (key: string) => {
    const next = ticks.includes(key) ? ticks.filter(t => t !== key) : [...ticks, key]
    setTicks(next)
    saveTicks(id, next)
  }
  if (!life.past.length) return <p>There are no life periods before this date.</p>
  // The first entry starts at birth, so its stage is the one nobody can judge from memory
  const first = life.past[0].stage
  const early = life.past.filter(e => e.stage === first), later = life.past.filter(e => e.stage !== first)
  const fits = later.filter(e => ticks.includes(e.start)).length
  return <div className="life">
    <header>
      <h2>So far</h2>
      <p className="measure">Your life periods by age, with the themes tradition gives them, worded for the age you were. Tick what fits and leave what does not.</p>
      <p className="measure hint"><Explained text="The chart knows your age, but not where you live or your situation. Weigh those yourself, as the rule of Desa-Kala-Patra asks." /></p>
    </header>
    {later.length > 0 && <div className="fit" role="status">
      <strong>{fits} of {later.length} fit</strong><progress value={fits} max={later.length} aria-hidden="true" />
    </div>}
    <details className="early" open={!later.length}>
      <summary>{first}: {early.length} {early.length === 1 ? 'period' : 'periods'} before anyone can remember</summary>
      <ol className="dates">{early.map(e => <Dated key={e.start} e={e} />)}</ol>
    </details>
    {[...new Set(later.map(e => e.stage))].map(stage => <section key={stage}>
      <h3 className="stage">{stage}</h3>
      <ol className="dates">{later.filter(e => e.stage === stage).map(e => <Dated key={e.start} e={e}>
        {e.moments.length > 0 && <ul className="moments">{e.moments.map(m => <li key={m.start + m.areas}>
          <strong>{monthSpan(m)}</strong> {m.title}</li>)}</ul>}
        <label className="check"><input type="checkbox" checked={ticks.includes(e.start)} onChange={() => toggle(e.start)} />This fits</label>
      </Dated>)}</ol>
    </section>)}
    <p className="hint measure">Your ticks stay in this browser. Broad themes fit many lives, so a high count does not prove a chart or a birth time.</p>
  </div>
}

const AREAS: [string, string][] = [['', 'Everything'], ['career', 'Work'], ['money', 'Money'], ['relationships', 'Relationships'],
  ['home', 'Home'], ['far', 'Travel and faith'], ['self', 'Self']]

export function Ahead({ life }: { life: Life }) {
  const { years_ahead } = useMeta()
  const [area, setArea] = useState('')
  const shown = life.ahead.filter(e => !area || e.areas.includes(area))
  return <div className="life">
    {life.picture.length > 0 && <LifePicture life={life} />}
    <section className="ahead">
      <h2>The next {years_ahead} years</h2>
      <p className="measure">Life periods, and windows when Jupiter and Saturn touch one subject together. They show when a subject tends to come forward. None of it is fixed.</p>
      {life.ahead.length === 0 ? <p>No life period covers {month(life.as_of)}.</p> : <>
        <div className="filters" role="group" aria-label="Show">
          {AREAS.filter(([key]) => !key || life.ahead.some(e => e.areas.includes(key))).map(([key, label]) =>
            <button key={key} type="button" aria-pressed={area === key} onClick={() => setArea(key)}>{label}</button>)}
        </div>
        <ol className="dates">{shown.map(e => <Dated key={e.kind + e.start + e.areas} e={e} />)}</ol>
      </>}
    </section>
  </div>
}

export function Summary({ life, base, query }: { life: Life; base: string; query: string }) {
  return <dl className="lines">{life.summary.map(l => {
    const [tab, chapter] = l.to.split('#')
    return <div key={l.label}>
      <dt>{l.label}</dt>
      <dd><Explained text={l.text} />{' '}
        <Link to={`${base}/${tab}${query}${chapter ? `#${chapter}` : ''}`} aria-label={`More: ${l.label}`}>More</Link></dd>
    </div>
  })}</dl>
}

export function Questions({ list }: { list: Statement[] }) {
  return <section className="questions" aria-labelledby="questions-title">
    <h2 id="questions-title">Common questions</h2>
    {list.map(q => <details key={q.title}>
      <summary>{q.title}</summary>
      <p><Explained text={q.text} /></p>
      <Why s={q} />
    </details>)}
  </section>
}
