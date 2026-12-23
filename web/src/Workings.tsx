import type { ReactNode } from 'react'
import { duration, notablyRetrograde, ordinal, signIn, type Chart, type Planet, type Sensitivity, type Strength } from './api'
import { Explained, useMeta } from './ui'

const Scroll = ({ label, children }: { label: string; children: ReactNode }) =>
  <div className="scroll" tabIndex={0} role="region" aria-label={label}>{children}</div>
const Head = ({ columns }: { columns: (string | number)[] }) =>
  <thead><tr>{columns.map(c => <th key={c} scope="col">{c}</th>)}</tr></thead>

const condition = (p: Planet) => [
  p.dignity === 'own' ? 'own sign' : /friend|enemy/.test(p.dignity ?? '') ? `${p.dignity}'s sign`
    : p.dignity === 'neutral' ? 'neutral sign' : p.dignity !== 'node' && p.dignity,
  notablyRetrograde(p) && 'retrograde', p.combust && 'combust', p.vargottama && 'vargottama',
].filter(Boolean).join(', ')

export function Workings({ chart, sensitivity, vimsopaka }: { chart: Chart; sensitivity: Sensitivity; vimsopaka: Strength[] }) {
  const meta = useMeta()
  const sign = (i: number) => meta.signs[i].name
  const { lagna } = chart
  return <div className="workings">
    <section>
      <h2>Positions</h2>
      <Scroll label="Positions table"><table>
        <Head columns={['Body', 'Sign', 'Degree', 'House', 'Nakshatra', 'Condition', 'Rules', 'Aspects']} />
        <tbody>
          <tr><th scope="row">Lagna</th><td>{sign(lagna.sign)}</td><td>{lagna.degree_text}</td><td>1</td>
            <td>{lagna.nakshatra} {lagna.pada}</td><td /><td /><td /></tr>
          {chart.planets.map(p => <tr key={p.name}><th scope="row">{p.name}</th><td>{sign(p.sign)}</td><td>{p.degree_text}</td>
            <td>{p.house}</td><td>{p.nakshatra} {p.pada}</td><td>{condition(p)}</td>
            <td>{p.rules.join(', ')}</td><td>{p.aspects.join(', ')}</td></tr>)}
        </tbody>
      </table></Scroll>
    </section>
    <section>
      <h2>Divisional charts</h2>
      <p>The sign each body falls in when a sign is divided into 2 to 60 parts, by the rules of BPHS chapter 6. BPHS does not have {meta.vargas.filter(v => !v.in_bphs).map(v => v.code).join(', ')}, which follow P.V.R. Narasimha Rao’s textbook.</p>
      <Scroll label="Divisional charts table"><table className="vargas">
        <Head columns={['Chart', 'Lagna', ...chart.planets.map(p => p.name)]} />
        <tbody>{meta.vargas.map(v => <tr key={v.code}><th scope="row">{v.code} {v.name}</th>
          {[lagna, ...chart.planets].map(p => <td key={p.name}>{sign(signIn(p, v.code))}</td>)}</tr>)}</tbody>
      </table></Scroll>
    </section>
    <section>
      <h2>Vimsopaka strength</h2>
      <p>Each planet’s strength out of 20 by the rules of BPHS 7.17-27, over sets of 6, 7, 10 and 16 charts. A planet scores by how friendly it is with the ruler of the sign it is in, so exaltation does not count here. The grade uses all sixteen charts. BPHS gives Rahu and Ketu no score.</p>
      <Scroll label="Vimsopaka table"><table className="vimsopaka">
        <Head columns={['Planet', ...Object.keys(vimsopaka[0].scores), 'Grade', 'Meaning']} />
        <tbody>{vimsopaka.map(s => <tr key={s.planet}><th scope="row">{s.planet}</th>
          {Object.entries(s.scores).map(([scheme, n]) => <td key={scheme}>{n.toFixed(2)}</td>)}
          <td>{s.grade}</td><td>{s.effect[0].toUpperCase() + s.effect.slice(1)}</td></tr>)}</tbody>
      </table></Scroll>
    </section>
    <section>
      <h2>Ashtakavarga</h2>
      <p><Explained text="Ashtakavarga" /> points for each house. The totals average {Math.round(chart.sav.reduce((a, b) => a + b) / chart.sav.length)}.</p>
      <Scroll label="Ashtakavarga table"><table className="points">
        <Head columns={['House', ...chart.sav.map((_, i) => i + 1)]} />
        <tbody>{Object.entries(chart.bav).map(([name, row]) =>
          <tr key={name}><th scope="row">{name}</th>{row.map((n, i) => <td key={i}>{n}</td>)}</tr>)}</tbody>
        <tfoot><tr><th scope="row">Total</th>{chart.sav.map((n, i) =>
          <td key={i} className={n > meta.sav_high ? 'high' : n < meta.sav_low ? 'low' : undefined}>{n}</td>)}</tr></tfoot>
      </table></Scroll>
    </section>
    <div className="two">
      <section>
        <h2>Chara karakas</h2>
        <Scroll label="Chara karakas table"><table><Head columns={['Role', 'Stands for', 'Planet']} />
          <tbody>{chart.karakas.map(k => <tr key={k.code}><th scope="row">{k.name}</th><td>{k.signifies}</td><td>{k.planet}</td></tr>)}</tbody>
        </table></Scroll>
      </section>
      <section>
        <h2>Arudhas</h2>
        <Scroll label="Arudhas table"><table><Head columns={['Of house', 'Sign', 'Falls in']} />
          <tbody>{chart.arudhas.map(a => <tr key={a.code}><th scope="row">{a.house} ({a.code})</th><td>{sign(a.sign)}</td><td>{ordinal(a.falls_in)}</td></tr>)}</tbody>
        </table></Scroll>
      </section>
    </div>
    <section>
      <h2>Birth time check</h2>
      <p>{sensitivity.changes.length
        ? `What changes first within ${sensitivity.window_minutes} minutes either way:`
        : `Nothing important changes within ${sensitivity.window_minutes} minutes either way.`}</p>
      <ul>{sensitivity.changes.map(c => <li key={c.what + c.direction}>
        {duration(c.seconds)} {c.direction}: {c.what} moves from {c.before} to {c.after}. {c.effects.join('. ')}
      </li>)}</ul>
    </section>
    <section>
      <h2>Settings</h2>
      <p>Sidereal zodiac with {meta.ayanamsha} ayanamsha ({chart.ayanamsha_text}), {meta.node.toLowerCase()} node and {meta.houses.toLowerCase()} houses. Vimshottari uses years of 365.2425 days. Engine {meta.engine} with Swiss Ephemeris.</p>
    </section>
  </div>
}
