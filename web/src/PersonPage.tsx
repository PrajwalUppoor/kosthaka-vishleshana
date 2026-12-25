import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { Link, NavLink, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  api, bornAt, offset, useApi, type AnyChart, type ApiError, type ChartView, type Life, type Person, type Reading, type Rising, type Untimed,
} from './api'
import { Ask } from './Ask'
import { DateField, today } from './DateField'
import { Ahead, SoFar } from './Life'
import { Divisions, Overview } from './Overview'
import { ChapterView, isArea, isDetail, ReadingView } from './ReadingView'
import { ShareCard } from './ShareCard'
import { Wheel } from './SkyWheel'
import { forgetTicks } from './ticks'
import { Timing } from './Timing'
import { Transits } from './Transits'
import { Loading, Problem, useAccount, useMeta, useTitle } from './ui'
import { dropUnsaved, isUnsaved, unsavedDetails } from './unsaved'
import { Workings } from './Workings'

const Layers = lazy(() => import('./Layers')) // brings three.js, so it is fetched only when opened
const TABS = [['', 'You'], ['past', 'So far'], ['ahead', 'What’s ahead'], ['reading', 'Life areas'], ['layers', 'Layers'], ['ask', 'Ask'], ['transits', 'Today'], ['houses', 'Details']]
const DETAILS = [['houses', 'Houses and yogas'], ['charts', 'Divisional charts'], ['timing', 'All periods'], ['workings', 'Workings']]
const UNDATED = ['reading', 'houses', 'charts', 'workings'] // these do not change with the date

export function PersonPage() {
  const { id, tab = '' } = useParams()
  const view = useApi<AnyChart>(`/people/${id}/chart`)
  useTitle(view.data?.person.name ?? 'Chart')
  if (view.error) return <main className="page">
    <Problem error={view.error} retry={view.reload} /><p><Link to="/">Go to people</Link></p>
  </main>
  if (!view.data) return <main className="page"><Loading /></main>
  return 'untimed' in view.data ? <UntimedPage person={view.data.person} untimed={view.data.untimed} />
    : <ChartPage key={id} view={view.data} tab={tab} />
}

function ChartPage({ view, tab }: { view: ChartView; tab: string }) {
  const { person, chart, portrait, sensitivity, rising, vargas, vimsopaka } = view
  const meta = useMeta()
  const [params, setParams] = useSearchParams()
  const on = params.get('on')
  const asOf = on ? `?as_of=${encodeURIComponent(on)}` : ''
  const reading = useApi<Reading>(`/people/${person.id}/reading${asOf}`)
  const life = useApi<Life>(`/people/${person.id}/life${asOf}`)
  const page = useRef<HTMLElement>(null)
  // On a phone the tabs scroll sideways, so bring the open ones into view
  useEffect(() => {
    for (const bar of page.current!.querySelectorAll<HTMLElement>('nav.tabs, nav.filters')) {
      const open = bar.querySelector<HTMLElement>('.active')
      if (open) bar.scrollLeft = open.offsetLeft - bar.offsetLeft - (bar.clientWidth - open.offsetWidth) / 2
    }
  }, [tab])

  const base = `/people/${person.id}`, unsaved = isUnsaved(person.id)
  const query = on ? `?on=${encodeURIComponent(on)}` : ''
  // The field reports an empty date while one is being typed; ignore those
  const setDate = (value: string) => {
    if (value >= meta.first_day && value <= meta.last_day) setParams({ on: value }, { replace: true })
  }
  const first = tab === '', full = tab === 'full', inDetails = DETAILS.some(([path]) => path === tab)
  const moon = chart.planets.find(p => p.name === 'Moon')!
  const [rises, moons] = [meta.signs[chart.lagna.sign], meta.signs[moon.sign]]
  const problem = reading.error ?? life.error
  const facts = <p>{rises.name} ({rises.english}) rising, Moon in {moons.name} ({moons.english}). Born {bornAt(person)} ({offset(person.tz_offset)}) in {person.place}.</p>
  const toPrint = <Link className="button" to={`${base}/full${query}`}>Full reading to print</Link>

  return <main className="page" ref={page}>
    {first ? <header className="person-head hero">
      <div>
        <h1><span className="whose">{person.name}</span> {portrait.character}</h1>
        <p className="shadow">{portrait.shadow}</p>
        {facts}
      </div>
      <div className="actions">
        <ShareCard name={person.name} character={portrait.character} lagna={chart.lagna.sign} moon={moon.sign} signs={meta.signs.map(s => s.name)} />
        <Link className="button" to={`${base}/edit`}>Edit birth details</Link>
        {toPrint}
        {!unsaved && <DeletePerson id={person.id} name={person.name} />}
      </div>
      <Wheel bodies={chart.planets} rising={chart.lagna}>The sky at the moment of birth</Wheel>
    </header> : <header className="person-head"><div><h1>{person.name}</h1>{full && facts}</div></header>}
    <div className="tab-row">
      <nav className="tabs" aria-label="Chart views">
        {TABS.map(([path, label]) => <NavLink key={path} end to={`${base}${path && `/${path}`}${query}`}
          className={({ isActive }) => isActive || (path === 'houses' && inDetails) ? 'active' : ''}>{label}</NavLink>)}
      </nav>
      {!UNDATED.includes(tab) && <div className="as-of">
        <label htmlFor="as-of">Read for</label>
        <DateField id="as-of" value={on ?? today()} min={meta.first_day} max={meta.last_day} onChange={setDate} />
        {on && <button className="button quiet" onClick={() => setParams({}, { replace: true })}>Back to today</button>}
      </div>}
    </div>
    {first || full ? <>
      {unsaved && <NotSaved id={person.id} />}
      {rising.length > 0 && <RisingNotice level={sensitivity.level} rising={rising} edit={`${base}/edit`} />}
    </> : (unsaved || rising.length > 0) && <div className="brief-notice">
      {unsaved && <NotSaved id={person.id} brief />}
      {rising.length > 0 && <p>The birth time is close to another rising sign. <Link to={`${base}${query}`}>Compare them</Link></p>}
    </div>}
    {inDetails && <nav className="filters" aria-label="Details">
      {DETAILS.map(([path, label]) => <NavLink key={path} to={`${base}/${path}${query}`}>{label}</NavLink>)}
    </nav>}
    {tab === 'workings' ? <Workings chart={chart} sensitivity={sensitivity} vimsopaka={vimsopaka} />
      : tab === 'charts' ? <Divisions chart={chart} sensitivity={sensitivity} readings={vargas} />
      : tab === 'timing' ? <Timing id={person.id} on={on} />
      : tab === 'transits' ? <Transits id={person.id} date={on ?? today()} lagna={chart.lagna.sign} tzOffset={person.tz_offset} onDate={setDate} />
      : tab === 'layers' ? <Suspense fallback={<Loading />}><Layers id={person.id} query={asOf} /></Suspense>
      : tab === 'ask' ? <Ask id={person.id} query={asOf} />
      : problem ? <Problem error={problem} retry={() => { reading.reload(); life.reload() }} />
      : !reading.data || !life.data ? <Loading />
      : tab === 'past' ? <SoFar key={person.id} id={person.id} life={life.data} />
      : tab === 'ahead' ? <Ahead life={life.data} />
      : full ? <ReadingView reading={reading.data} chart={chart} />
      : tab === 'reading' ? <ReadingView reading={reading.data} only={isArea}>{toPrint}</ReadingView>
      : tab === 'houses' ? <ReadingView reading={reading.data} only={isDetail} chart={chart}>{toPrint}</ReadingView>
      : <Overview chart={chart} reading={reading.data} life={life.data} base={base} query={query} />}
  </main>
}

const span = (seconds: number) => {
  if (seconds < 60) return `${seconds} seconds`
  const minutes = Math.round(seconds / 60)
  return `${minutes} minute${minutes === 1 ? '' : 's'}`
}

/** A birth time near the edge of a sign: both descriptions side by side say more than the numbers do. */
function RisingNotice({ level, rising, edit }: { level: string; rising: Rising[]; edit: string }) {
  const [given, ...others] = rising
  return <aside className={`notice ${level}`} aria-labelledby="rising-title">
    <h2 id="rising-title">Check the birth time first</h2>
    <p>{others.map(o => `${span(o.seconds)} ${o.when}`).join(' or ')} and another sign would be rising. The parts about work, home and relationships
      would change with it. Which description is closer?</p>
    <div className="choices">{rising.map(r => <div key={r.when}>
      <h3>{r === given ? 'The time you gave' : `${span(r.seconds)} ${r.when}`}</h3>
      <p>{r.sign} ({r.english}): {r.text}</p>
    </div>)}</div>
    <p>A description that fits is only a hint. A birth record is better. <Link to={edit}>Change the time</Link></p>
  </aside>
}

function UntimedPage({ person, untimed }: { person: Person; untimed: Untimed }) {
  const edit = `/people/${person.id}/edit`
  return <main className="page">
    <header className="person-head hero">
      <div>
        <h1>{untimed.character ? <><span className="whose">{person.name}</span> {untimed.character}</> : person.name}</h1>
        <p>Born {bornAt(person)}, in {person.place}.</p>
      </div>
      <div className="actions">
        <Link className="button primary" to={edit}>Add the birth time</Link>
        {!isUnsaved(person.id) && <DeletePerson id={person.id} name={person.name} />}
      </div>
    </header>
    {isUnsaved(person.id) && <NotSaved id={person.id} />}
    <div className="overview">
      <div className="varga-reading"><ChapterView c={untimed.chapter} /></div>
      <section className="chart-side">
        <h2>Planets that day</h2>
        <div className="scroll" tabIndex={0} role="region" aria-label="Planets that day"><table>
          <thead><tr><th>Planet</th><th>Sign</th><th>Condition</th></tr></thead>
          <tbody>{untimed.places.map(p => <tr key={p.planet}><th>{p.planet}</th><td>{p.signs.join(' or ')}</td><td>{p.dignity === 'own' ? 'own sign' : p.dignity}</td></tr>)}</tbody>
        </table></div>
        <h2>Left out until the time is known</h2>
        <ul>{untimed.hidden.map(h => <li key={h}>{h}</li>)}</ul>
        <p>Families, hospital papers and birth certificates often have it.</p>
      </section>
    </div>
  </main>
}

function NotSaved({ id, brief }: { id: string; brief?: boolean }) {
  const { accounts, username } = useAccount()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const save = () => api<{ id: string }>('/people', { method: 'POST', body: unsavedDetails(id) }).then(saved => {
    dropUnsaved(id)
    navigate(`/people/${saved.id}`, { replace: true })
  }, (e: ApiError) => setError(e.message))
  if (brief) return <p><strong>Not saved.</strong> {accounts && !username ? <Link to={`/sign-in?next=/people/${id}`}>Sign in to save</Link>
    : <button type="button" className="link" onClick={save}>Save this person</button>}{error && <span role="alert"> {error}</span>}</p>
  return <aside className="not-saved" aria-label="Not saved">
    <p><strong>Not saved.</strong> This chart is only in this browser tab and goes when you close it.</p>
    <div className="actions">
      {accounts && !username ? <Link className="button" to={`/sign-in?next=/people/${id}`}>Sign in to save</Link>
        : <button className="button" onClick={save}>Save this person</button>}
      <button className="button quiet" onClick={() => { dropUnsaved(id); navigate('/', { replace: true }) }}>Discard</button>
    </div>
    {error && <p className="field-error" role="alert">{error}</p>}
  </aside>
}

function DeletePerson({ id, name }: { id: string; name: string }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const { accounts } = useAccount()
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const remove = () => api(`/people/${id}`, { method: 'DELETE' })
    .then(() => { forgetTicks(id); navigate('/', { replace: true }) }, (e: ApiError) => setError(e.message))
  return <>
    <button className="button quiet" onClick={() => dialog.current?.showModal()}>Delete</button>
    <dialog ref={dialog} aria-labelledby="delete-title">
      <h2 id="delete-title">Delete {name}?</h2>
      <p>The birth details and notes will be removed from {accounts ? 'your account' : 'this computer'}. This cannot be undone.</p>
      {error && <p className="field-error" role="alert">{error}</p>}
      <div className="actions">
        <button className="button danger" onClick={remove}>Delete</button>
        <button className="button" onClick={() => dialog.current?.close()}>Keep</button>
      </div>
    </dialog>
  </>
}
