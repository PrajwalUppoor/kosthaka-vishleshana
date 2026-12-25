import { useRef, useState, type FormEvent } from 'react'
import { api, day, type ApiError, type Reply } from './api'
import { StatementView } from './ReadingView'
import { Explained, useMeta } from './ui'

/** Typed questions, answered by the rule tables on the server. The newest answer comes first, next to the box. */
export function Ask({ id, query }: { id: string; query: string }) {
  const { questions } = useMeta()
  const [text, setText] = useState('')
  const [replies, setReplies] = useState<Reply[]>([])
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')
  const box = useRef<HTMLInputElement>(null)

  async function ask(question: string) {
    if (busy || !question.trim()) return box.current?.focus()
    setBusy(true)
    setProblem('')
    try {
      const reply = await api<Reply>(`/people/${id}/ask${query}`, { method: 'POST', body: { question, about: replies[0]?.about ?? '' } })
      setReplies(before => [reply, ...before])
      setText('')
    } catch (error) { setProblem((error as ApiError).message) }
    setBusy(false)
    box.current?.focus({ preventScroll: true })
  }
  const submit = (event: FormEvent) => { event.preventDefault(); ask(text) }
  const offers = replies.length ? replies[0].next : questions

  return <div className="ask">
    <div>
      <h2>Ask this chart</h2>
      <p className="measure">Fixed rules choose every step and every answer. No language model is used, and the same question on the same date always gets the same answer.
        Questions are not saved.</p>
    </div>
    <form onSubmit={submit}>
      <label htmlFor="question">Your question</label>
      <div className="ask-row">
        <input id="question" ref={box} value={text} maxLength={300} autoComplete="off" onChange={e => setText(e.target.value)} placeholder="When might my career move forward?" />
        <button className="button primary" disabled={busy}>Ask</button>
      </div>
      {problem && <p className="field-error" role="alert">{problem}</p>}
      {offers.length > 0 && <div className="filters" role="group" aria-label="Questions to try">
        {offers.map(q => <button key={q} type="button" onClick={() => ask(q)}>{q}</button>)}
      </div>}
    </form>
    <div className="replies" aria-live="polite">
      {replies.map((r, i) => <article key={replies.length - i} className="reply">
        <p className="asked">{r.question}</p>
        <h3>{r.title}</h3>
        <p><Explained text={r.text} /></p>
        {r.understood && <p className="hint">Understood as: {r.understood}. Read for {day(r.on)}.</p>}
        <details className="why">
          <summary>How this was worked out</summary>
          <ol>{r.steps.map(s => <li key={s.rule}>{s.why} {s.found && <span className="hint">Found: {s.found}</span>}</li>)}</ol>
          <p className="source">Answer rule: {r.rule}. These rules are this app’s own way of putting the sources together.</p>
        </details>
        {r.statements.length > 0 && <details className="why">
          <summary>What it rests on</summary>
          {r.statements.map(s => <StatementView key={s.title} s={s} />)}
        </details>}
      </article>)}
    </div>
  </div>
}
