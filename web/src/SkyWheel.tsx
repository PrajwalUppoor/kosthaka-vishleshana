import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, day, type SkyBody } from './api'
import { along, at, EDGE, line, place, RIM, SIZE } from './sky'
import { useMeta } from './ui'

interface Seen { name: string; longitude: number; sign: number }
const NONE: Seen[] = []

/** The planets against the twelve signs. With `rising`, a mark shows which point of the sky was on the eastern horizon. */
export function Wheel({ bodies, rising, children }: { bodies: Seen[]; rising?: Seen; children: ReactNode }) {
  const { signs } = useMeta()
  const placed = useMemo(() => place(rising ? [...bodies, { ...rising, name: 'Rising' }] : bodies), [bodies, rising])
  return <figure className="sky">
    <svg viewBox={`0 0 ${SIZE} ${SIZE}`} role="img"
      aria-label={placed.map(b => `${b.name}${b.name === 'Rising' ? ' sign' : ' in'} ${signs[b.sign].name}`).join(', ') || 'The sky'}>
      <circle cx={SIZE / 2} cy={SIZE / 2} r={RIM} className="night" />
      <circle cx={SIZE / 2} cy={SIZE / 2} r={EDGE} className="edge" />
      {signs.map((s, i) => {
        const [x, y] = at(i * 30 + 15, (RIM + EDGE) / 2)
        return <g key={s.name}>
          <line {...line(i * 30, EDGE, RIM)} className="edge" />
          <text x={x} y={y} transform={`rotate(${along(i * 30 + 15)} ${x} ${y})`}>{s.name}</text>
        </g>
      })}
      {placed.map(b => <line key={b.name} x1={b.dot[0]} y1={b.dot[1]} x2={b.label[0]} y2={b.label[1]} className="lead" />)}
      {placed.map(b => <g key={b.name} className={`body ${b.name.toLowerCase()}`}>
        {b.name === 'Rising' ? <line {...line(b.longitude, EDGE - 22, EDGE)} />
          : <circle cx={b.dot[0]} cy={b.dot[1]} r={b.name === 'Sun' || b.name === 'Moon' ? 7 : 4} />}
        <rect x={b.box.left} y={b.box.top} width={b.box.right - b.box.left} height={b.box.bottom - b.box.top} />
        <text x={b.label[0]} y={b.label[1]}>{b.name}</text>
      </g>)}
    </svg>
    <figcaption>{children}</figcaption>
  </figure>
}

/** The sky on one day, for the birth date being typed. */
export function SkyWheel({ date, today }: { date: string; today: boolean }) {
  const [sky, setSky] = useState<{ date: string; bodies: SkyBody[] } | null>(null)
  useEffect(() => {
    const control = new AbortController()
    // Wait for typing to settle. If this fails the form still works, so nothing is shown
    const timer = setTimeout(() => api<SkyBody[]>('/analyse/sky', { method: 'POST', body: { on: date }, signal: control.signal })
      .then(bodies => setSky({ date, bodies }), () => {}), 250)
    return () => { clearTimeout(timer); control.abort() }
  }, [date])
  return <Wheel bodies={sky?.bodies ?? NONE}>
    {sky && (sky.date === date && today ? `The sky today, ${day(sky.date)}. Enter a birth date to see that day.` : `The sky on ${day(sky.date)}`)}
  </Wheel>
}
