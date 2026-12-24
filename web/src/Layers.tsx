import { useEffect, useRef, useState } from 'react'
import { ordinal, useApi, type LayersView } from './api'
import { LayerScene, type Hint } from './layerScene'
import { StatementView } from './ReadingView'
import { Loading, Problem, ToneMark, useMeta } from './ui'

const NAMES = ['birth chart', 'divisional chart', 'gochara']

/** Three charts stacked for one bhava: the birth chart, its divisional chart and the day's transits, then what they say together. */
export default function Layers({ id, query }: { id: string; query: string }) {
  const { signs, house_topics } = useMeta()
  const { data, error, reload } = useApi<LayersView>(`/people/${id}/layers${query}`)
  const [house, setHouse] = useState(1)
  const [open, setOpen] = useState<number | null>(null)
  const [hidden, setHidden] = useState<number[]>([])
  const [step, setStep] = useState<number | null>(null)
  const [hint, setHint] = useState<Hint | null>(null)
  const [flat, setFlat] = useState(false) // no 3D here: the words below say the same
  const canvas = useRef<HTMLCanvasElement>(null), scene = useRef<LayerScene>(null), played = useRef(false)
  const bhava = data?.bhavas[house - 1], ready = Boolean(data)

  useEffect(() => {
    if (!ready || flat || !canvas.current) return
    let made: LayerScene | undefined, gone = false
    // Names are painted into the picture, so the fonts have to be there first
    Promise.all(['600 62px "Source Serif 4 Variable"', '500 34px "Instrument Sans Variable"'].map(f => document.fonts.load(f))).finally(() => {
      if (gone || !canvas.current) return
      try {
        made = new LayerScene(canvas.current, {
          signs: signs.map(s => s.name), still: matchMedia('(prefers-reduced-motion: reduce)').matches,
          onHint: setHint, onHouse: setHouse, onStep: setStep, onLost: () => setFlat(true),
        })
      } catch { return setFlat(true) }
      scene.current = made
      if (shown.current) made.show(shown.current, !played.current)
      played.current = true
    })
    return () => { gone = true; made?.dispose(); scene.current = null; played.current = false }
  }, [ready, flat, signs])

  const shown = useRef(bhava)
  useEffect(() => {
    shown.current = bhava
    setHint(null)
    if (bhava) scene.current?.show(bhava, false)
  }, [bhava])
  useEffect(() => { scene.current?.focus(open) }, [open])
  useEffect(() => { scene.current?.hide(hidden) }, [hidden])

  if (error) return <Problem error={error} retry={reload} />
  if (!bhava) return <Loading />
  const { outcome, layers } = bhava
  return <div className="layers-page">
    <div>
      <h2>Three layers for each bhava</h2>
      <p>The birth chart shows the promise, the divisional chart tests it, and gochara shows whether this is the time.</p>
    </div>
    <div className="bhavas" role="group" aria-label="Bhava">
      {Object.entries(house_topics).map(([n, topic]) =>
        <button key={n} type="button" aria-pressed={house === Number(n)} onClick={() => setHouse(Number(n))}><b>{n}</b> {topic}</button>)}
    </div>
    <div className="layers">
      {!flat && <div className="stage-side">
        <div className="layer-stage">
          <canvas ref={canvas} tabIndex={0} role="img" data-step={step ?? 'done'}
            aria-label={`Three charts stacked for the ${ordinal(house)} house. The arrow keys turn them. The list beside says the same in words.`} />
          {hint && <div className="stage-hint" style={{ left: hint.x, top: hint.y }}><strong>{hint.title}</strong>
            {hint.lines.map(l => <span key={l}>{l}</span>)}</div>}
        </div>
        <div className="stage-foot">
          <button type="button" className="button" onClick={() => { setOpen(null); setHidden([]); scene.current?.play() }}>Play the layers</button>
          <button type="button" className="button" onClick={() => scene.current?.reset()}>Straighten</button>
          <ul className="keys">
            <li><i className="helps" />aspect that helps</li><li><i className="strains" />aspect that strains</li><li><i className="lord" />path of the lord, {bhava.lord}</li>
          </ul>
          <p className="hint">Signs never move, so each one is a column through the stack. Drag to turn it. Choose a planet to see what it does, or a sign to go to its bhava.</p>
        </div>
      </div>}
      <div className="layer-side">
        {flat && <p className="hint">This browser cannot draw the 3D picture. Everything in it is written here.</p>}
        <section className={`answer ${outcome.answer}`} aria-live="polite" aria-atomic="true">
          <h3>Is the {ordinal(house)} bhava supported?</h3>
          <p className="answer-title">{outcome.title}</p>
          <p>{outcome.text}</p>
          <p className="hint">{outcome.timing.text}</p>
        </section>
        <ol className="layer-list" reversed>
          {[2, 1, 0].map(n => {
            const layer = layers[n], off = hidden.includes(n)
            return <li key={layer.id} className={[step === n && 'laying', off && 'off'].filter(Boolean).join(' ')}>
              <div className="layer-row">
                <button type="button" className="layer-name" aria-expanded={open === n} onClick={() => setOpen(open === n ? null : n)}>
                  <span className="layer-step">{n + 1}</span><span>{layer.title}</span>
                </button>
                <ToneMark tone={layer.verdict.tone} />
                {!flat && <button type="button" className="button quiet" aria-label={`${off ? 'Show' : 'Hide'} the ${NAMES[n]} in the picture`}
                  onClick={() => setHidden(off ? hidden.filter(x => x !== n) : [...hidden, n])}>{off ? 'Show' : 'Hide'}</button>}
              </div>
              <p>{layer.verdict.text}</p>
              {open === n && <div className="layer-body"><p className="hint">{layer.intro}</p>
                {layer.statements.map(s => <StatementView key={s.title} s={s} />)}</div>}
            </li>
          })}
        </ol>
        <p className="hint">Each layer counts what helps and what strains. If the two charts together lean one way, that is the answer, and gochara only says
          whether to act now. This last step is common practice, not a verse. It shows a tendency, not an event.</p>
      </div>
    </div>
  </div>
}
