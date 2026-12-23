import { createContext, Fragment, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { useApi, type ApiError, type Meta, type Tone } from './api'

const MetaContext = createContext<Meta | null>(null)
const ExplainContext = createContext<(term: string) => void>(() => {})
export const useMeta = () => useContext(MetaContext)!

export function Problem({ error, retry }: { error: ApiError; retry?: () => void }) {
  return <div className="problem" role="alert">
    <p>{error.message}</p>
    {retry && <button className="button" onClick={retry}>Try again</button>}
  </div>
}
export const Loading = () => <p role="status">Loading…</p>

export function Provider({ children }: { children: ReactNode }) {
  const { data, error, reload } = useApi<Meta>('/meta')
  const [term, setTerm] = useState<string | null>(null)
  useEffect(() => {
    const close = (e: KeyboardEvent) => { if (e.key === 'Escape') setTerm(null) }
    addEventListener('keydown', close)
    return () => removeEventListener('keydown', close)
  }, [])
  if (error) return <main className="page"><Problem error={error} retry={reload} /></main>
  if (!data) return <main className="page"><Loading /></main>
  return <MetaContext.Provider value={data}><ExplainContext.Provider value={setTerm}>
    {children}
    <div className="explainer-region" role="status">
      {term && <div className="explainer">
        <p><strong>{term}</strong>{data.glossary[term]}</p>
        <button className="button quiet" onClick={() => setTerm(null)}>Close</button>
      </div>}
    </div>
  </ExplainContext.Provider></MetaContext.Provider>
}

/** Text in which every glossary word can be tapped for its meaning. */
export function Explained({ text }: { text: string }) {
  const { glossary } = useMeta()
  const explain = useContext(ExplainContext)
  const [pattern, lookup] = useMemo(() => {
    const terms = Object.keys(glossary).filter(t => t !== 'House' && t !== 'Lord').sort((a, b) => b.length - a.length)
    return [new RegExp(`\\b(${terms.join('|')})\\b`, 'gi'), new Map(terms.map(t => [t.toLowerCase(), t]))] as const
  }, [glossary])
  return <>{text.split(pattern).map((part, i) => i % 2
    ? <button key={i} type="button" className="term" onClick={() => explain(lookup.get(part.toLowerCase())!)}>{part}</button>
    : <Fragment key={i}>{part}</Fragment>)}</>
}

const TONES: Record<Tone, string> = {
  supportive: 'Supportive', mixed: 'Mixed', challenging: 'Needs care', neutral: 'Descriptive',
}
export const toneLabel = (tone: Tone) => TONES[tone]
export const ToneMark = ({ tone }: { tone: Tone }) => <span className={`tone ${tone}`}>{TONES[tone]}</span>

export function useTitle(title: string) {
  useEffect(() => { document.title = title === 'Jyotish' ? title : `${title} | Jyotish` }, [title])
}
