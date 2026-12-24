import { Link, useSearchParams } from 'react-router-dom'
import { monthSpan, timeKnown, useApi, type MatchView, type PersonRow } from './api'
import { Explained, Loading, Problem, useAccount, useMeta, useTitle } from './ui'
import { isUnsaved } from './unsaved'

type Side = 'bride' | 'groom'

export function Matching() {
  useTitle('Matching')
  const [params, setParams] = useSearchParams()
  const bride = params.get('bride') ?? '', groom = params.get('groom') ?? ''
  const ready = Boolean(bride && groom && bride !== groom)
  const { accounts, username } = useAccount(), guest = accounts && !username
  const people = useApi<PersonRow[]>(guest ? null : '/people'), unsaved = useApi<PersonRow[]>('/unsaved')
  const result = useApi<MatchView>(ready ? `/match?${new URLSearchParams({ bride, groom })}` : null)
  if (people.error) return <main className="page"><Problem error={people.error} retry={people.reload} /></main>
  if (unsaved.error) return <main className="page"><Problem error={unsaved.error} retry={unsaved.reload} /></main>
  if (!unsaved.data || (!guest && !people.data)) return <main className="page"><Loading /></main>
  const everyone = [...people.data ?? [], ...unsaved.data]
  if (everyone.length < 2) return <main className="page"><h1>Matching</h1><div className="empty">
    <h2>Two people are needed</h2><p>{guest
      ? 'Open both birth charts, then compare them here. They do not need to be saved.' : 'Add both birth charts, then compare them here.'}</p>
    <Link className="button primary" to="/people/new">{guest ? 'Read a chart' : 'Add a person'}</Link>
  </div></main>

  const pick = (side: Side, label: string, value: string) => <label className="field"><span>{label}</span>
    <select value={value} onChange={e => {
      const next = new URLSearchParams(location.search) // `params` can be one choice behind when two are made quickly
      next.set(side, e.target.value)
      setParams(next, { replace: true })
    }}>
      <option value="">Choose a person</option>
      {everyone.map(({ person }) => <option key={person.id} value={person.id} disabled={!timeKnown(person)}>
        {person.name}{isUnsaved(person.id) && ' (not saved)'}{!timeKnown(person) && ' (needs a birth time)'}</option>)}
    </select></label>
  return <main className="page">
    <h1>Matching</h1>
    <p className="measure">The traditional <Explained text="Ashtakoota" /> compares two Moon positions. Its rules differ for bride and groom, so the order matters. These eight tests come from general tradition. They are not in the BPHS scans or the class notes.</p>
    <div className="pair pickers">{pick('bride', 'Bride', bride)}{pick('groom', 'Groom', groom)}</div>
    {bride && bride === groom && <p role="alert">Choose two different people.</p>}
    {result.error && <Problem error={result.error} retry={result.reload} />}
    {ready && !result.data && !result.error && <Loading />}
    {ready && result.data && <Result match={result.data.match} />}
  </main>
}

function Result({ match }: { match: MatchView['match'] }) {
  const { years_ahead } = useMeta()
  return <div className="match">
    <p className="score" role="status"><strong>{match.total}</strong> of {match.maximum} points</p>
    <p className="measure">Many astrologers look for 18 or more. The score covers only the Moon, so read both relationship chapters as well.</p>
    {match.cautions.length > 0 && <>
      <h2>Points to discuss</h2>
      <ul>{match.cautions.map(c => <li key={c}><Explained text={c} /></li>)}</ul>
    </>}
    <h2>The eight tests</h2>
    <div className="scroll" tabIndex={0} role="region" aria-label="The eight tests"><table className="stack">
      <thead><tr><th scope="col">Test</th><th scope="col">Points</th><th scope="col">About</th><th scope="col">Found</th></tr></thead>
      <tbody>{match.kootas.map(k => <tr key={k.name}><th scope="row">{k.name}</th>
        <td>{k.score} of {k.maximum}</td><td>{k.meaning}</td><td>{k.note}</td></tr>)}</tbody>
    </table></div>
    <h2>Times active for both, next {years_ahead} years</h2>
    <p className="measure">Jupiter and Saturn touch a relationship point in both charts, so the subject tends to come forward for both people.</p>
    {match.windows.length === 0 ? <p>None in this span.</p> : <ul className="windows">{match.windows.map(w =>
      <li key={w.start + w.end}><strong>{monthSpan(w)}</strong>
        <span>Bride: {w.bride.join(', ')}</span><span>Groom: {w.groom.join(', ')}</span></li>)}</ul>}
  </div>
}
