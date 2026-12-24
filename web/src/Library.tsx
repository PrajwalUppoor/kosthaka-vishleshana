import { useState } from 'react'
import { Link } from 'react-router-dom'
import { bornAt, useApi, type PersonRow } from './api'
import { MiniChart } from './ChartGrid'
import { PersonForm } from './PersonForm'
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

  if (guest) return <PersonForm title="Read a birth chart" intro="See your life periods by age, what is ahead, and a full reading that shows its sources. You do not need an account.">{open}</PersonForm>
  if (error) return <main className="page"><Problem error={error} retry={reload} /></main>
  if (!data) return <main className="page"><Loading /></main>

  const wanted = query.trim().toLowerCase()
  const shown = data.filter(r =>
    `${r.person.name} ${r.person.place} ${r.lagna} ${r.moon} ${r.nakshatra}`.toLowerCase().includes(wanted))
  if (!data.length) return <PersonForm title="Read your first chart" intro={`See your life periods by age, what is ahead, and a full reading that shows its sources. ${accounts
    ? 'The people you save appear here on every device you sign in on.' : 'Everything is worked out and kept on this computer.'}`}>{open}</PersonForm>
  return <main className="page">
    <div className="page-head">
      <h1>People</h1>
      <Link className="button primary" to="/people/new">Add a person</Link>
    </div>
    {open}
    {data.length > 5 && <label className="field search">
      <span>Find by name, place, sign or nakshatra</span>
      <input type="search" value={query} onChange={e => setQuery(e.target.value)} />
    </label>}
    {shown.length > 0 && <Rows rows={shown} />}
    {shown.length === 0 && <p role="status">No one matches “{query}”. Try a shorter word.</p>}
  </main>
}

const Rows = ({ rows }: { rows: PersonRow[] }) => <ul className="people">
  {rows.map(({ person, lagna, moon, nakshatra }) => <li key={person.id}>
    <Link to={`/people/${person.id}`}>
      <MiniChart lagna={lagna} moon={moon} />
      <span className="who">
        <strong>{person.name}</strong>
        <span>{bornAt(person)}, {person.place}</span>
      </span>
      <span className="signs"><span>{lagna ? `${lagna} rising` : 'Rising sign not known'}</span>
        <span>{moon ? `Moon in ${[moon, nakshatra].filter(Boolean).join(', ')}` : 'The Moon changed sign that day'}</span></span>
    </Link>
  </li>)}
</ul>
