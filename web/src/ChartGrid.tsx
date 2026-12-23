import type { ReactNode } from 'react'
import { notablyRetrograde, ordinal, type Tone } from './api'
import { toneLabel, useMeta } from './ui'

/** South Indian layout as [row, column]: signs never move. Pisces is top left and the order runs clockwise. */
const CELLS = [[1, 2], [1, 3], [1, 4], [2, 4], [3, 4], [4, 4], [4, 3], [4, 2], [4, 1], [3, 1], [2, 1], [1, 1]]

interface Props {
  label: string
  lagna: number
  occupants: { name: string; sign: number; retrograde?: boolean }[]
  children?: ReactNode
  tones?: Tone[]
  selected?: number
  highlighted?: string[]
  onSelect?: (house: number) => void
}

export function ChartGrid({ label, lagna, occupants, children, tones, selected, highlighted = [], onSelect }: Props) {
  const { signs } = useMeta()
  // Listed from the 1st house so that keyboard and screen reader order follows the houses
  const cells = signs.map((_, i) => {
    const house = i + 1
    const index = (lagna + i) % 12
    const here = occupants.filter(o => o.sign === index)
    const tone = tones?.[i]
    const contents = here.length ? here.map(o => o.name).join(', ') : 'Empty'
    const props = {
      className: ['cell', house === 1 && 'is-lagna', tone].filter(Boolean).join(' '),
      style: { gridRow: CELLS[index][0], gridColumn: CELLS[index][1] },
      'aria-label': `${ordinal(house)} house, ${signs[index].name}. ${contents}${tone ? `. ${toneLabel(tone)}` : ''}`,
    }
    const body = <>
      <span className="cell-head"><span className="cell-sign">{signs[index].name}</span><span className="cell-house">{house}</span></span>
      <span className="cell-planets">{here.map(o =>
        <span key={o.name} className={highlighted.includes(o.name) ? 'aspecting' : undefined}>
          {o.name.slice(0, 2)}{notablyRetrograde(o) && <sup>R</sup>}
        </span>)}</span>
    </>
    return onSelect
      ? <button key={house} type="button" {...props} aria-pressed={selected === house} onClick={() => onSelect(house)}>{body}</button>
      : <div key={house} role="img" {...props}>{body}</div>
  })
  return <div className="grid-chart" role="group" aria-label={label}>
    {cells}
    <div className="grid-centre" aria-live={onSelect ? 'polite' : undefined}>{children}</div>
  </div>
}

/** Thumbnail for the library: the Lagna cell is filled, the Moon cell carries a dot. */
export function MiniChart({ lagna, moon }: { lagna: string; moon: string }) {
  const { signs } = useMeta()
  return <svg className="mini" viewBox="0 0 40 40" aria-hidden="true">
    {signs.map((s, i) => {
      const y = (CELLS[i][0] - 1) * 10, x = (CELLS[i][1] - 1) * 10
      return <g key={s.name}>
        <rect x={x + .5} y={y + .5} width="9" height="9" className={s.name === lagna ? 'on' : undefined} />
        {s.name === moon && <circle cx={x + 5} cy={y + 5} r="2.4" />}
      </g>
    })}
  </svg>
}
