import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, day, offset, useApi, type ApiError, type ChartView, type Reading } from './api'
import { DateField, today } from './DateField'
import { Overview } from './Overview'
import { ReadingView } from './ReadingView'
import { Timing } from './Timing'
import { Transits } from './Transits'
import { Loading, Problem, useAccount, useMeta, useTitle } from './ui'
import { dropUnsaved, isUnsaved, unsavedDetails } from './unsaved'
import { Workings } from './Workings'

const TABS = [['', 'Overview'], ['reading', 'Full reading'], ['timing', 'Timing'], ['transits', 'Transits'], ['workings', 'Workings']]

export function PersonPage() {
  const { id, tab = '' } = useParams()
  const meta = useMeta()
  const [params, setParams] = useSearchParams()
  const on = params.get('on')
  const view = useApi<ChartView>(`/people/${id}/chart`)
  const reading = useApi<Reading>(`/people/${id}/reading${on ? `?as_of=${encodeURIComponent(on)}` : ''}`)
  useTitle(view.data?.person.name ?? 'Chart')
  const tabs = useRef<HTMLElement>(null), loaded = Boolean(view.data)
  // On a phone the tabs scroll sideways, so bring the open one into view
  useEffect(() => {
    const bar = tabs.current, open = bar?.querySelector<HTMLElement>('.active')
    if (bar && open) bar.scrollLeft = open.offsetLeft - bar.offsetLeft - (bar.clientWidth - open.offsetWidth) / 2
  }, [tab, loaded])
  if (view.error) return <main className="page">
    <Problem error={view.error} retry={view.reload} /><p><Link to="/">Go to people</Link></p>
  </main>
  if (!view.data) return <main className="page"><Loading /></main>

  const { person, chart, sensitivity, vargas, vimsopaka } = view.data
  const base = `/people/${person.id}`
  const query = on ? `?on=${encodeURIComponent(on)}` : ''
  // The field reports an empty date while one is being typed; ignore those
  const setDate = (value: string) => {
    if (value >= meta.first_day && value <= meta.last_day) setParams({ on: value }, { replace: true })
  }
  return <main className="page">
    <header className="person-head">
      <div>
        <h1>{person.name}</h1>
        <p>Born {day(person.birth_local)} at {person.birth_local.slice(11)} ({offset(person.tz_offset)}) in {person.place}</p>
      </div>
      <div className="actions">
        <Link className="button" to={`${base}/edit`}>Edit birth details</Link>
        {!isUnsaved(person.id) && <DeletePerson id={person.id} name={person.name} />}
      </div>
    </header>
    {isUnsaved(person.id) && <NotSaved id={person.id} />}
    {sensitivity.level !== 'stable' && <SensitivityNotice {...sensitivity} />}
    <div className="tab-row">
      <nav className="tabs" aria-label="Chart views" ref={tabs}>
        {TABS.map(([path, label]) => <NavLink key={path} end to={`${base}${path && `/${path}`}${query}`}>{label}</NavLink>)}
      </nav>
      {tab !== 'workings' && <div className="as-of">
        <label htmlFor="as-of">Read for</label>
        <DateField id="as-of" value={on ?? today()} min={meta.first_day} max={meta.last_day} onChange={setDate} />
        {on && <button className="button quiet" onClick={() => setParams({}, { replace: true })}>Back to today</button>}
      </div>}
    </div>
    {tab === 'workings' ? <Workings chart={chart} sensitivity={sensitivity} vimsopaka={vimsopaka} />
      : tab === 'timing' ? <Timing id={person.id} on={on} />
      : tab === 'transits' ? <Transits id={person.id} date={on ?? today()} lagna={chart.lagna.sign} tzOffset={person.tz_offset} onDate={setDate} />
      : reading.error ? <Problem error={reading.error} retry={reading.reload} />
      : !reading.data ? <Loading />
      : tab === 'reading' ? <ReadingView reading={reading.data} />
      : <Overview chart={chart} sensitivity={sensitivity} vargas={vargas} reading={reading.data} base={base} query={query} />}
  </main>
}

const span = (seconds: number) => {
  if (seconds < 60) return `${seconds} seconds`
  const minutes = Math.round(seconds / 60)
  return `${minutes} minute${minutes === 1 ? '' : 's'}`
}

function SensitivityNotice({ level, changes }: ChartView['sensitivity']) {
  const important = changes.filter(c => c.what === 'Lagna' || c.effects.length > 0)
  return <aside className={`notice ${level}`}>
    <h2>{level === 'critical' ? 'The birth time decides this chart' : 'Check the birth time'}</h2>
    <ul>{(important.length ? important : changes).slice(0, 3).map(c => <li key={c.what + c.direction}>
      If the birth was {span(c.seconds)} {c.direction}, the {c.what} would be {c.after}, not {c.before}.
    </li>)}</ul>
    {level === 'critical' && <p>Every house would then change. Confirm the time from a birth record before relying on house results.</p>}
  </aside>
}

function NotSaved({ id }: { id: string }) {
  const { accounts, username } = useAccount()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const save = () => api<{ id: string }>('/people', { method: 'POST', body: unsavedDetails(id) }).then(saved => {
    dropUnsaved(id)
    navigate(`/people/${saved.id}`, { replace: true })
  }, (e: ApiError) => setError(e.message))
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
    .then(() => navigate('/', { replace: true }), (e: ApiError) => setError(e.message))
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
