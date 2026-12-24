import { useEffect, type ReactNode } from 'react'
import { useLocation } from 'react-router-dom'
import type { Chapter, Chart, Reading, Statement } from './api'
import { BesideChart } from './BesideChart'
import { Explained, ToneMark } from './ui'

const TIME = ['current', 'ahead']
export const isArea = (id: string) => !isDetail(id) && !TIME.includes(id)
export const isDetail = (id: string) => id === 'yogas' || id === 'planets' || id.startsWith('house-')
const GROUPS: [string, (id: string) => boolean][] = [
  ['Life areas', isArea],
  ['Time', id => TIME.includes(id)],
  ['In detail', isDetail],
]
const jump = (id: string) => document.getElementById(id)?.scrollIntoView()

/** Paper has nothing to tap, so every "Why" opens while printing. */
function useOpenDetailsInPrint() {
  useEffect(() => {
    let closed: HTMLDetailsElement[] = []
    const open = () => {
      closed = [...document.querySelectorAll<HTMLDetailsElement>('.reading details:not([open])')]
      closed.forEach(d => { d.open = true })
    }
    const restore = () => closed.forEach(d => { d.open = false })
    addEventListener('beforeprint', open)
    addEventListener('afterprint', restore)
    return () => { removeEventListener('beforeprint', open); removeEventListener('afterprint', restore) }
  }, [])
}

/** The whole reading, ready to print, or only the chapters named in `only`. With `chart`, the birth chart stays beside it. */
export function ReadingView({ reading, only, chart, children }: {
  reading: Reading; only?: (id: string) => boolean; chart?: Chart; children?: ReactNode
}) {
  const chapters = reading.chapters.filter(c => !only || only(c.id))
  const { hash } = useLocation()
  useEffect(() => { if (hash) jump(hash.slice(1)) }, [hash])
  useOpenDetailsInPrint()
  return <div className={chart ? 'reading-layout with-chart' : 'reading-layout'}>
    <nav className="toc" aria-label="Chapters">
      <label className="field toc-select"><span>Go to</span>
        <select value="" onChange={e => jump(e.target.value)}>
          <option value="">Choose a chapter</option>
          {chapters.map(c => <option key={c.id} value={c.id}>{c.title}</option>)}
        </select>
      </label>
      {GROUPS.filter(([, has]) => chapters.some(c => has(c.id))).map(([label, has]) => <div key={label} className="toc-group">
        <h2>{label}</h2>
        <ul>{chapters.filter(c => has(c.id)).map(c => <li key={c.id}>
          <a href={`#${c.id}`} onClick={e => { e.preventDefault(); jump(c.id) }}>{c.title}</a>
        </li>)}</ul>
      </div>)}
    </nav>
    {chart && <BesideChart chart={chart} reading={reading} onJump={jump} />}
    <article className="reading">
      <div className="reading-intro">
        <p>A reading describes tendencies and timing. It does not fix events. Open “Why” under any statement to see what it rests on and what argues against it.</p>
        {children ?? <button className="button" onClick={() => print()}>Print or save as PDF</button>}
      </div>
      {!only && <div className="summary">{reading.headline.map(line => <p key={line}><Explained text={line} /></p>)}</div>}
      {chapters.map(c => <ChapterView key={c.id} c={c} />)}
    </article>
  </div>
}

export function ChapterView({ c }: { c: Chapter }) {
  return <section id={c.id} className="chapter">
    <h2>{c.title}</h2>
    <p className="chapter-intro"><Explained text={c.intro} /></p>
    {c.verdict && <p className={`verdict ${c.verdict.tone}`}>{c.verdict.text}{' '}
      <span>{c.verdict.supports} in favour, {c.verdict.strains} against.</span></p>}
    {c.statements.map(s => <StatementView key={s.title} s={s} />)}
  </section>
}

// BPHS is the default, so only other origins are named before the source is opened
const ORIGIN: Record<string, string> = { icas: 'the class notes', textbook: 'a modern textbook', tradition: 'general tradition' }

const Points = ({ list }: { list: string[] }) =>
  <ul className="evidence">{list.map(item => <li key={item}><Explained text={item} /></li>)}</ul>

export function StatementView({ s }: { s: Statement }) {
  return <div className="statement">
    <div className="statement-head"><h3>{s.title}</h3>{s.tone !== 'neutral' && <ToneMark tone={s.tone} />}</div>
    <p><Explained text={s.text} /></p>
    <Why s={s} />
  </div>
}

/** What a statement rests on. `title` gives the technical name when the heading above is in plain words. */
export function Why({ s, title }: { s: Statement; title?: string }) {
  return <details className="why">
    <summary>Why{ORIGIN[s.source.status] && <span className="origin"> (from {ORIGIN[s.source.status]}, not BPHS)</span>}</summary>
    {title && <p className="technical"><Explained text={title} /></p>}
    <Points list={s.evidence} />
    {s.counter.length > 0 && <><h4>On the other side</h4><Points list={s.counter} /></>}
    <p className="source">Source: {s.source.ref}</p>
  </details>
}
