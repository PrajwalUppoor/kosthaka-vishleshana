import { useRef, useState } from 'react'
import { CELLS } from './ChartGrid'

const W = 1080, H = 1350, EDGE = 90, CELL = 100
const SANS = '"Instrument Sans Variable", sans-serif', SERIF = '"Source Serif 4 Variable", Georgia, serif'

interface Card { name: string; character: string; lagna: number; moon: number; signs: string[] }

/** Draws the card in the browser, so nothing is uploaded. It carries no birth date, time or place. */
async function draw({ name, character, lagna, moon, signs }: Card): Promise<HTMLCanvasElement> {
  await Promise.all([`600 92px ${SERIF}`, `600 38px ${SANS}`].map(f => document.fonts.load(f)))
  const canvas = Object.assign(document.createElement('canvas'), { width: W, height: H })
  const c = canvas.getContext('2d')!
  c.fillStyle = '#0f2f38'
  c.fillRect(0, 0, W, H)
  signs.forEach((_, i) => {
    const x = EDGE + (CELLS[i][1] - 1) * CELL, y = EDGE + (CELLS[i][0] - 1) * CELL
    c.strokeStyle = '#6f8b91'
    c.lineWidth = 3
    if (i === lagna) { c.fillStyle = '#e9f0f0'; c.fillRect(x, y, CELL, CELL) }
    c.strokeRect(x, y, CELL, CELL)
    if (i === moon) { c.fillStyle = '#e3a008'; c.beginPath(); c.arc(x + CELL / 2, y + CELL / 2, 22, 0, 7); c.fill() }
  })
  c.font = `600 92px ${SERIF}`
  const lines = ['']
  for (const word of character.split(' ')) {
    const longer = `${lines[lines.length - 1]} ${word}`.trim()
    if (c.measureText(longer).width > W - 2 * EDGE) lines.push(word)
    else lines[lines.length - 1] = longer
  }
  // The sentence sits just above the last lines, however long it is
  c.fillStyle = '#ffffff'
  lines.forEach((text, i) => c.fillText(text, EDGE, H - (name ? 330 : 280) - (lines.length - 1 - i) * 108))
  c.fillStyle = '#cfdfe0'
  c.font = `600 38px ${SANS}`
  if (name) c.fillText(name, EDGE, H - 210, W - 2 * EDGE)
  c.fillText(`${signs[lagna]} rising, Moon in ${signs[moon]}`, EDGE, H - 150)
  c.font = `400 32px ${SANS}`
  c.fillText('Jyotish. A tendency, not a verdict.', EDGE, H - 90)
  return canvas
}

export function ShareCard(card: Card) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [named, setNamed] = useState(false)
  const [picture, setPicture] = useState('')
  const [file, setFile] = useState<File | null>(null) // only where the browser can hand a picture to other apps
  const [problem, setProblem] = useState('')
  const make = async (withName: boolean) => {
    setNamed(withName)
    try {
      const canvas = await draw({ ...card, name: withName ? card.name : '' })
      setPicture(canvas.toDataURL('image/png'))
      canvas.toBlob(blob => {
        const made = blob && new File([blob], 'jyotish-card.png', { type: 'image/png' })
        setFile(made && navigator.canShare?.({ files: [made] }) ? made : null)
      })
    } catch { setProblem('This browser could not draw the card.') }
  }
  return <>
    <button className="button" onClick={() => { dialog.current?.showModal(); make(named) }}>Share a card</button>
    <dialog ref={dialog} aria-labelledby="share-title" className="share">
      <h2 id="share-title">Share a card</h2>
      {problem ? <p role="alert">{problem}</p>
        : picture && <img src={picture} alt={`${card.character} ${card.signs[card.lagna]} rising, Moon in ${card.signs[card.moon]}`} />}
      <p>It shows no birth date, time or place.</p>
      <label className="check"><input type="checkbox" checked={named} onChange={e => make(e.target.checked)} />Include the name</label>
      <div className="actions">
        {file && <button className="button primary" onClick={() => navigator.share({ files: [file] }).catch(() => { /* they closed the menu */ })}>Share</button>}
        {picture && <a className="button" href={picture} download="jyotish-card.png">Download picture</a>}
        <button className="button quiet" onClick={() => dialog.current?.close()}>Close</button>
      </div>
    </dialog>
  </>
}
