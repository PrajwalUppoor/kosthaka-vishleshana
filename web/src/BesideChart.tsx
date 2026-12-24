import { useEffect, useState } from 'react'
import { ordinal, type Chart, type Reading } from './api'
import { ChartGrid } from './ChartGrid'
import { useMeta } from './ui'

/** The birth chart in view while the bhavas are read. It marks the house on screen, and choosing a house goes to it. */
export function BesideChart({ chart, reading, onJump }: { chart: Chart; reading: Reading; onJump: (id: string) => void }) {
  const { signs, house_topics } = useMeta()
  const [house, setHouse] = useState(0)
  const [open, setOpen] = useState(() => matchMedia('(min-width: 48rem)').matches)
  useEffect(() => {
    // The chapter crossing a line a quarter of the way down the screen is the one being read
    const seen = new IntersectionObserver(all => all.forEach(e => {
      const n = Number(e.target.id.replace('house-', '')) || 0
      if (e.isIntersecting) setHouse(n)
    }), { rootMargin: '-25% 0px -74% 0px' })
    document.querySelectorAll('.reading .chapter').forEach(c => seen.observe(c))
    return () => seen.disconnect()
  }, [reading])
  const verdict = (n: number) => reading.chapters.find(c => c.id === `house-${n}`)!.verdict!
  const sign = house ? signs[(chart.lagna.sign + house - 1) % 12] : null
  return <details className="beside" open={open} onToggle={e => setOpen(e.currentTarget.open)}>
    <summary>Birth chart (D1)</summary>
    <div className="beside-chart">
      <ChartGrid label="Birth chart" lagna={chart.lagna.sign} occupants={chart.planets} selected={house} onSelect={n => onJump(`house-${n}`)}
        tones={signs.map((_, i) => verdict(i + 1).tone)} highlighted={chart.planets.filter(p => p.aspects.includes(house)).map(p => p.name)}>
        <h3 className="centre-title">{house ? `${ordinal(house)} house` : 'Birth chart'}</h3>
        <p className="centre-sub">{sign ? `${house_topics[house]}. ${sign.name}, ruled by ${sign.lord}` : 'Choose a house to read it'}</p>
      </ChartGrid>
      {house > 0 && <p className="hint">Underlined planets aspect the {ordinal(house)} house.</p>}
    </div>
  </details>
}
