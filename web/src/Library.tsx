import { useState } from 'react'
import { Link } from 'react-router-dom'
import { day, useApi, type PersonRow } from './api'
import { MiniChart } from './ChartGrid'
import { Loading, Problem, useAccount, useTitle } from './ui'

export function Library() {
  const { accounts, username } = useAccount(), guest = accounts && !username
  useTitle('Jyotish')
  const { data, error, reload } = useApi<PersonRow[]>(guest ? null : '/people')
  const unsaved = useApi<PersonRow[]>('/unsaved')
  const [query, setQuery] = useState('')
  const open = unsaved.data?.length ? <section className="unsaved">
    <h2>Open in this tab, not saved</h2>
    <Rows rows={unsaved.data} />
  </section> : unsaved.error && <Problem error={unsaved.error} retry={unsaved.reload} />

  if (guest) return <main className="page">
    <h1>Read a birth chart</h1>
    <p className="measure">Enter a birth date, time and place to see the chart, a full reading with its sources, timing and transits. You do not need an account.</p>
    <div className="actions">
      <Link className="button primary" to="/people/new">Read a chart</Link>
      <Link className="button" to="/sign-in">Sign in to save people</Link>
    </div>
    {open}
  </main>
  if (error) return <main className="page"><Problem error={error} retry={reload} /></main>
  if (!data) return <main className="page"><Loading /></main>

  const wanted = query.trim().toLowerCase()
  const shown = data.filter(r =>
    `${r.person.name} ${r.person.place} ${r.lagna} ${r.moon} ${r.nakshatra}`.toLowerCase().includes(wanted))
  return <main className="page">
    <div className="page-head">
      <h1>People</h1>
      <Link className="button primary" to="/people/new">Add a person</Link>
    </div>
    {open}
    {data.length === 0 && <div className="empty">
      <h2>Read your first chart</h2>
      <p>Add a birth date, time and place. {accounts ? 'The people you save appear here on every device you sign in on.'
        : 'Everything is worked out and kept on this computer.'}</p>
    </div>}
    {data.length > 5 && <label className="field search">
      <span>Find by name, place, sign or nakshatra</span>
      <input type="search" value={query} onChange={e => setQuery(e.target.value)} />
    </label>}
    {shown.length > 0 && <Rows rows={shown} />}
    {data.length > 0 && shown.length === 0 && <p role="status">No one matches “{query}”. Try a shorter word.</p>}
  </main>
}

const Rows = ({ rows }: { rows: PersonRow[] }) => <ul className="people">
  {rows.map(({ person, lagna, moon, nakshatra }) => <li key={person.id}>
    <Link to={`/people/${person.id}`}>
      <MiniChart lagna={lagna} moon={moon} />
      <span className="who">
        <strong>{person.name}</strong>
        <span>{day(person.birth_local)} at {person.birth_local.slice(11, 16)}, {person.place}</span>
      </span>
      <span className="signs"><span>{lagna} rising</span><span>Moon in {moon}, {nakshatra}</span></span>
    </Link>
  </li>)}
</ul>
