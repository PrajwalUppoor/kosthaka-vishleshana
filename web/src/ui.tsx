import { createContext, Fragment, useCallback, useContext, useEffect, useMemo, useState, type InputHTMLAttributes, type ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api, useApi, type AccountState, type ApiError, type Meta, type Tone } from './api'

const MetaContext = createContext<Meta | null>(null)
const ExplainContext = createContext<(term: string) => void>(() => {})
const AccountContext = createContext<AccountState & { refresh: () => Promise<void> }>(
  { accounts: false, username: null, refresh: async () => {} })
export const useAccount = () => useContext(AccountContext)
export const useMeta = () => useContext(MetaContext)!

export function Problem({ error, retry }: { error: ApiError; retry?: () => void }) {
  const { pathname, search } = useLocation()
  return <div className="problem" role="alert">
    <p>{error.message}</p>
    {error.status === 401 ? <Link className="button" to={`/sign-in?next=${encodeURIComponent(pathname + search)}`} reloadDocument>Sign in</Link>
      : retry && <button className="button" onClick={retry}>Try again</button>}
  </div>
}
export const Loading = () => <p role="status">Loading…</p>

export function Provider({ children }: { children: ReactNode }) {
  const { data, error, reload } = useApi<Meta>('/meta')
  const [account, setAccount] = useState<AccountState | null>(null)
  const [failed, setFailed] = useState<ApiError | null>(null)
  const [term, setTerm] = useState<string | null>(null)
  const refresh = useCallback(() =>
    api<AccountState>('/account').then(a => { setAccount(a); setFailed(null) }, setFailed), [])
  useEffect(() => { refresh() }, [refresh])
  useEffect(() => {
    const close = (e: KeyboardEvent) => { if (e.key === 'Escape') setTerm(null) }
    addEventListener('keydown', close)
    return () => removeEventListener('keydown', close)
  }, [])
  if (error) return <main className="page"><Problem error={error} retry={reload} /></main>
  if (failed && !account) return <main className="page"><Problem error={failed} retry={refresh} /></main>
  if (!data || !account) return <main className="page"><Loading /></main>
  return <MetaContext.Provider value={data}><AccountContext.Provider value={{ ...account, refresh }}><ExplainContext.Provider value={setTerm}>
    {children}
    <div className="explainer-region" role="status">
      {term && <div className="explainer">
        <p><strong>{term}</strong>{data.glossary[term]}</p>
        <button className="button quiet" onClick={() => setTerm(null)}>Close</button>
      </div>}
    </div>
  </ExplainContext.Provider></AccountContext.Provider></MetaContext.Provider>
}

interface FieldProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'children'> {
  label: string; id: string; error?: string; hint?: string
  children?: (props: { id: string; 'aria-invalid'?: true; 'aria-describedby'?: string }) => ReactNode
}
export function Field({ label, error, hint, id, children, ...input }: FieldProps) {
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined
  const props = { id, 'aria-invalid': error ? true as const : undefined, 'aria-describedby': describedBy }
  return <div className="field">
    <label htmlFor={id}>{label}</label>
    {children ? children(props) : <input {...props} {...input} />}
    {hint && <p className="hint" id={`${id}-hint`}>{hint}</p>}
    {error && <p className="field-error" id={`${id}-error`}>{error}</p>}
  </div>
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
