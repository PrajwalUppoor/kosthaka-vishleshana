import { useState, type FocusEvent, type KeyboardEvent } from 'react'
import { notablyRetrograde, ordinal } from './api'
import type { ChartProps } from './ChartGrid'
import { toneLabel, useMeta } from './ui'

// Houses stay still and signs move: the 1st is the top diamond and the rest run anticlockwise.
// Each entry is the outline, then the centre of the space for planets, then the sign number.
const HOUSES: [string, [number, number], [number, number]][] = [
  ['200,0 300,100 200,200 100,100', [200, 88], [200, 178]],
  ['0,0 200,0 100,100', [100, 34], [100, 84]],
  ['0,0 100,100 0,200', [36, 100], [84, 104]],
  ['0,200 100,100 200,200 100,300', [90, 200], [178, 204]],
  ['0,200 100,300 0,400', [36, 300], [84, 304]],
  ['0,400 100,300 200,400', [100, 372], [100, 326]],
  ['200,400 100,300 200,200 300,300', [200, 316], [200, 232]],
  ['200,400 300,300 400,400', [300, 372], [300, 326]],
  ['400,400 300,300 400,200', [364, 300], [316, 304]],
  ['400,200 300,300 200,200 300,100', [310, 200], [222, 204]],
  ['400,200 300,100 400,0', [364, 100], [316, 104]],
  ['400,0 300,100 200,0', [300, 34], [300, 84]],
]

export function NorthChart({ label, lagna, occupants, tones, selected, highlighted = [], onSelect }: ChartProps) {
  const { signs } = useMeta()
  const [focused, setFocused] = useState(0)
  return <svg className="north-chart" viewBox="-2 -2 404 404" role="group" aria-label={label}>
    {HOUSES.map(([outline, [x, y], [sx, sy]], i) => {
      const house = i + 1, sign = (lagna + i) % 12, tone = tones?.[i]
      const here = occupants.filter(o => o.sign === sign)
      const narrow = house % 3 !== 1
      const rows = narrow ? 2 : 3 // planets on one line
      const lines = Array.from({ length: Math.ceil(here.length / rows) }, (_, r) => here.slice(r * rows, r * rows + rows))
      const choose = onSelect && (() => onSelect(house))
      return <g key={house} className={['north-house', tone].filter(Boolean).join(' ')}
        {...(choose ? {
          role: 'button', tabIndex: 0, 'aria-pressed': selected === house, onClick: choose,
          onFocus: (e: FocusEvent) => { if (e.currentTarget.matches(':focus-visible')) setFocused(house) },
          onBlur: () => setFocused(0),
          onKeyDown: (e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose() } },
        } : { role: 'img' })}
        aria-label={`${ordinal(house)} house, ${signs[sign].name}. ${here.map(o => o.name).join(', ') || 'Empty'}${tone ? `. ${toneLabel(tone)}` : ''}`}>
        <polygon points={outline} />
        <text x={sx} y={sy} className="sign-number">{sign + 1}</text>
        {lines.map((line, r) => <text key={r} x={x} y={y + (r - (lines.length - 1) / 2) * 20} className="north-planets">
          {line.map((o, n) => <tspan key={o.name} className={highlighted.includes(o.name) ? 'aspecting' : undefined}>
            {n > 0 && ' '}{o.name.slice(0, 2)}{notablyRetrograde(o) && 'ᴿ'}</tspan>)}
        </text>)}
      </g>
    })}
    {/* Drawn last, so no neighbour covers half of the line */}
    {onSelect && !!selected && <polygon points={HOUSES[selected - 1][0]} className="chosen-house" />}
    {focused > 0 && <polygon points={HOUSES[focused - 1][0]} className="chosen-house focused" />}
  </svg>
}
