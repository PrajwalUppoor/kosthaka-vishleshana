import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { api, type ApiError } from './api'
import { Field, useAccount, useTitle } from './ui'
import { dropAllUnsaved } from './unsaved'

/** Where to go afterwards. Only addresses inside the app are followed. */
function useNext() {
  const next = useSearchParams()[0].get('next') ?? '/'
  return /^\/(?![/\\])/.test(next) ? next : '/'
}
const withNext = (path: string, next: string) => next === '/' ? path : `${path}?next=${encodeURIComponent(next)}`

interface SecretField { name: string; label: string; type?: string; autoComplete: string; hint?: string }

/** A small form that sends its fields and shows each problem beside its field. */
function SecretForm({ fields, action, busy, send, children }: {
  fields: SecretField[]; action: string; busy: string
  send: (values: Record<string, string>) => Promise<void>; children?: ReactNode
}) {
  const [values, setValues] = useState<Record<string, string>>({})
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [working, setWorking] = useState(false)
  const [shown, setShown] = useState(false)
  async function submit(event: FormEvent) {
    event.preventDefault()
    const missing = fields.find(f => !values[f.name]?.trim())
    if (missing) {
      setErrors({ [missing.name]: `Enter the ${missing.label.toLowerCase()}` })
      return document.getElementById(missing.name)?.focus()
    }
    setWorking(true)
    setErrors({})
    try {
      await send(values)
      setValues({})
    } catch (e) {
      const { fields: found, message } = e as ApiError
      setErrors(Object.keys(found ?? {}).length ? found : { form: message })
    }
    setWorking(false)
  }
  return <form onSubmit={submit} noValidate>
    {errors.form && <p className="problem" role="alert">{errors.form}</p>}
    {fields.map(({ name, type, ...rest }) => <Field key={name} id={name} {...rest} error={errors[name]}
      type={type === 'password' && shown ? 'text' : type} value={values[name] ?? ''} autoCapitalize="none" autoCorrect="off" spellCheck={false}
      onChange={e => setValues(v => ({ ...v, [name]: e.target.value }))} />)}
    {fields.some(f => f.type === 'password') && <label className="check">
      <input type="checkbox" checked={shown} onChange={e => setShown(e.target.checked)} />Show password</label>}
    {children}
    <div className="actions"><button className="button primary" disabled={working}>{working ? busy : action}</button></div>
  </form>
}

const USERNAME: SecretField = { name: 'username', label: 'Username', autoComplete: 'username' }
const NEW_PASSWORD = {
  name: 'password', type: 'password', autoComplete: 'new-password',
  hint: 'At least 10 characters. Three or four unrelated words work well.',
}
const CURRENT: SecretField = { name: 'current', label: 'Current password', type: 'password', autoComplete: 'current-password' }

export function SignIn() {
  useTitle('Sign in')
  const { username, refresh } = useAccount()
  const next = useNext()
  if (username) return <Navigate to={next} replace />
  return <main className="page narrow">
    <h1>Sign in</h1>
    <SecretForm action="Sign in" busy="Signing in…"
      fields={[USERNAME, { name: 'password', label: 'Password', type: 'password', autoComplete: 'current-password' }]}
      send={async body => { await api('/account/sign-in', { method: 'POST', body }); await refresh() }} />
    <p>New here? <Link to={withNext('/sign-up', next)}>Create an account</Link></p>
    <p>Forgot your password? <Link to={withNext('/recover', next)}>Use your recovery code</Link></p>
    <p className="hint">You can also <Link to="/people/new">read a chart without signing in</Link>. It will not be saved.</p>
  </main>
}

interface Joined { username: string; recovery_code: string }

function RecoveryCode({ code, next }: { code: string; next: string }) {
  const { refresh } = useAccount()
  const navigate = useNavigate()
  const [copied, setCopied] = useState(false)
  const copy = () => navigator.clipboard.writeText(code).then(() => setCopied(true), () => {})
  return <main className="page narrow">
    <h1>Keep your recovery code</h1>
    <p>If you forget your password, this code is the only way back in. It is shown once.</p>
    <p className="code">{code}</p>
    <div className="actions">
      <button className="button" onClick={copy}>{copied ? 'Copied' : 'Copy code'}</button>
      <button className="button primary" onClick={async () => { await refresh(); navigate(next, { replace: true }) }}>I have kept it</button>
    </div>
  </main>
}

export function SignUp() {
  useTitle('Create an account')
  const next = useNext()
  const [code, setCode] = useState('')
  if (code) return <RecoveryCode code={code} next={next} />
  return <main className="page narrow">
    <h1>Create an account</h1>
    <p>Save people and open them on any device. Other accounts cannot see them.</p>
    <SecretForm action="Create account" busy="Creating…"
      fields={[{ ...USERNAME, hint: '3 to 30 letters, numbers, dots or dashes' }, { ...NEW_PASSWORD, label: 'Password' }]}
      send={async body => setCode((await api<Joined>('/account', { method: 'POST', body })).recovery_code)} />
    <p>Have an account? <Link to={withNext('/sign-in', next)}>Sign in</Link></p>
  </main>
}

export function RecoverAccount() {
  useTitle('Set a new password')
  const next = useNext()
  const [code, setCode] = useState('')
  if (code) return <RecoveryCode code={code} next={next} />
  return <main className="page narrow">
    <h1>Set a new password</h1>
    <p>Use the recovery code you were given with your account. You will get a new one, and other devices will be signed out.</p>
    <SecretForm action="Set password" busy="Setting…"
      fields={[USERNAME, { name: 'code', label: 'Recovery code', autoComplete: 'off' }, { ...NEW_PASSWORD, label: 'New password' }]}
      send={async body => setCode((await api<Joined>('/account/recover', { method: 'POST', body })).recovery_code)} />
    <p><Link to={withNext('/sign-in', next)}>Go to sign in</Link></p>
  </main>
}

export function AccountPage() {
  useTitle('Account')
  const { username, refresh } = useAccount()
  const navigate = useNavigate()
  const [open, setOpen] = useState<'' | 'password' | 'delete'>('')
  const [message, setMessage] = useState('')
  const [problem, setProblem] = useState('')
  if (!username) return <Navigate to="/sign-in" replace />
  async function leave() {
    dropAllUnsaved()
    navigate('/', { replace: true })
    await refresh()
  }
  const signOut = () => api('/account/sign-out', { method: 'POST' }).then(leave, (e: ApiError) => setProblem(e.message))
  const show = (part: typeof open) => { setMessage(''); setOpen(open === part ? '' : part) }
  // One form at a time, so the two "Current password" fields never share an id
  return <main className="page narrow account">
    <div className="page-head">
      <h1>{username}</h1>
      <button className="button" onClick={signOut}>Sign out</button>
    </div>
    {problem && <p className="problem" role="alert">{problem}</p>}
    {message && <p role="status">{message}</p>}
    <section>
      <button className="button" aria-expanded={open === 'password'} onClick={() => show('password')}>Change password</button>
      {open === 'password' && <SecretForm action="Save new password" busy="Changing…" fields={[CURRENT, { ...NEW_PASSWORD, label: 'New password' }]}
        send={async body => {
          await api('/account/password', { method: 'PUT', body })
          setOpen('')
          setMessage('Password changed. Other devices are signed out.')
        }} />}
    </section>
    <section>
      <button className="button quiet" aria-expanded={open === 'delete'} onClick={() => show('delete')}>Delete account</button>
      {open === 'delete' && <SecretForm action="Delete account and saved people" busy="Deleting…" fields={[CURRENT]}
        send={async body => { await api('/account/delete', { method: 'POST', body }); await leave() }}>
        <p>This removes your account and everyone you saved. It cannot be undone.</p>
      </SecretForm>}
    </section>
  </main>
}
