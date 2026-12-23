import { useState, type FormEvent, type InputHTMLAttributes, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError, coordinates, offset, useApi, type Person, type Place } from './api'
import { DateField, today } from './DateField'
import { PlaceField } from './PlaceField'
import { Loading, Problem, useMeta, useTitle } from './ui'

const BLANK = {
  name: '', gender: '', birth_date: '', birth_time: '', place: '', lat: '', lon: '',
  timezone: 'Asia/Kolkata', tz_offset: '', notes: '',
}
type Values = typeof BLANK
type Errors = Record<string, string>

export function NewPerson() {
  useTitle('Add a person')
  return <Form initial={BLANK} />
}

export function EditPerson() {
  const { id } = useParams()
  const { data, error, reload } = useApi<Person>(`/people/${id}`)
  useTitle('Edit birth details')
  if (error) return <main className="page"><Problem error={error} retry={reload} /></main>
  if (!data) return <main className="page"><Loading /></main>
  return <Form key={data.id} id={data.id} initial={{
    name: data.name, gender: data.gender, birth_date: data.birth_local.slice(0, 10), birth_time: data.birth_local.slice(11),
    place: data.place, lat: String(data.lat), lon: String(data.lon), timezone: data.timezone,
    tz_offset: String(data.tz_offset), notes: data.notes,
  }} />
}

interface FieldProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'children'> {
  label: string; id: string; error?: string; hint?: string
  children?: (props: { id: string; 'aria-invalid'?: true; 'aria-describedby'?: string }) => ReactNode
}
function Field({ label, error, hint, id, children, ...input }: FieldProps) {
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined
  const props = { id, 'aria-invalid': error ? true as const : undefined, 'aria-describedby': describedBy }
  return <div className="field">
    <label htmlFor={id}>{label}</label>
    {children ? children(props) : <input {...props} {...input} />}
    {hint && <p className="hint" id={`${id}-hint`}>{hint}</p>}
    {error && <p className="field-error" id={`${id}-error`}>{error}</p>}
  </div>
}

function check(v: Values, manual: boolean): Errors {
  const errors: Errors = {}
  if (!v.name.trim()) errors.name = 'Enter a name'
  if (!v.gender) errors.gender = 'Choose one'
  if (!v.birth_date) errors.birth_date = 'Enter the full date, such as 15 Aug 1995'
  else if (v.birth_date > today()) errors.birth_date = 'This date is in the future'
  if (!v.birth_time) errors.birth_time = 'Enter the birth time'
  if (!v.place.trim()) errors.place = 'Enter a birthplace'
  else if (!manual && !v.lat) errors.place = 'Choose a town from the list, or enter its latitude and longitude'
  if (manual && !v.lat) errors.lat = 'Enter the latitude'
  if (manual && !v.lon) errors.lon = 'Enter the longitude'
  if (v.timezone === 'fixed' && !v.tz_offset) errors.tz_offset = 'Enter the hours ahead of UTC'
  return errors
}

function Form({ initial, id }: { initial: Values; id?: string }) {
  const { timezones, first_day } = useMeta()
  const navigate = useNavigate()
  const [values, setValues] = useState(initial)
  const [errors, setErrors] = useState<Errors>({})
  const [saving, setSaving] = useState(false)
  const [manual, setManual] = useState(false)
  // A message goes away as soon as its field is changed
  function change(patch: Partial<Values>) {
    setValues(v => ({ ...v, ...patch }))
    setErrors(old => Object.fromEntries(Object.entries(old).filter(([name]) => !(name in patch))))
  }
  const set = (name: keyof Values) => (e: { target: { value: string } }) => change({ [name]: e.target.value })
  const field = (name: keyof Values) => ({ id: name, value: values[name], onChange: set(name), error: errors[name] })

  function pickPlace({ name, lat, lon, timezone }: Place) {
    setManual(false)
    change({ place: name, lat: String(lat), lon: String(lon), timezone, tz_offset: '' })
  }
  // Drop the old coordinates when the name changes, so they are never saved against another town.
  // Coordinates being entered by hand belong to whatever name is typed.
  const typePlace = (place: string) => change(manual ? { place } : { place, lat: '', lon: '' })
  const located = values.lat !== '' && values.lon !== ''

  function show(found: Errors) {
    setErrors(found)
    document.getElementById(Object.keys(found)[0])?.focus()
  }

  async function save(event: FormEvent) {
    event.preventDefault()
    const missing = check(values, manual)
    if (Object.keys(missing).length) return show(missing)
    setErrors({})
    setSaving(true)
    try {
      const saved = await api<Person>(id ? `/people/${id}` : '/people', {
        method: id ? 'PUT' : 'POST',
        body: {
          ...values, lat: Number(values.lat), lon: Number(values.lon),
          tz_offset: values.timezone === 'fixed' ? Number(values.tz_offset) : null,
        },
      })
      navigate(`/people/${saved.id}`, { replace: true })
    } catch (e) {
      const { fields, message } = e as ApiError
      setSaving(false)
      show(Object.keys(fields ?? {}).length ? fields : { form: message })
    }
  }

  return <main className="page narrow">
    <h1>{id ? 'Edit birth details' : 'Add a person'}</h1>
    <form onSubmit={save} noValidate>
      {errors.form && <p className="problem" role="alert">{errors.form}</p>}
      <Field label="Name" {...field('name')} maxLength={80} autoComplete="off" />
      <Field label="Gender" id="gender" error={errors.gender}>{props =>
        <select {...props} value={values.gender} onChange={set('gender')}>
          <option value="">Choose</option><option>Female</option><option>Male</option><option>Other</option>
        </select>}</Field>
      <div className="pair">
        <Field label="Birth date" id="birth_date" error={errors.birth_date}>{props =>
          <DateField {...props} value={values.birth_date} min={first_day} max={today()} confirm
            onChange={birth_date => change({ birth_date })} />}</Field>
        <Field label="Birth time" type="time" step="1" {...field('birth_time')}
          hint="Local clock time. A minute can matter, so use the birth record if you have it." />
      </div>
      <Field label="Birthplace" id="place" error={errors.place}>{props => <>
        <PlaceField {...props} value={values.place} onType={typePlace} onPick={pickPlace} onManual={() => setManual(true)} />
        {located && !manual && <p className="chosen">
          {coordinates(Number(values.lat), Number(values.lon))}, time zone {values.timezone === 'fixed' ? offset(Number(values.tz_offset)) : values.timezone}
          <button type="button" className="link" onClick={() => setManual(true)}>Adjust location</button>
        </p>}
      </>}</Field>
      {manual && <fieldset>
        <legend>Location{values.place && ` of ${values.place}`}</legend>
        <div className="pair">
          <Field label="Latitude" type="number" step="any" {...field('lat')} autoFocus hint="North is positive" />
          <Field label="Longitude" type="number" step="any" {...field('lon')} hint="East is positive" />
        </div>
        <Field label="Time zone" id="timezone" error={errors.timezone}>{props =>
          <select {...props} value={values.timezone} onChange={set('timezone')}>
            <option value="fixed">Fixed UTC offset</option>
            {timezones.map(z => <option key={z}>{z}</option>)}
          </select>}</Field>
        {values.timezone === 'fixed' && <Field label="Hours ahead of UTC" type="number" step="any" {...field('tz_offset')} />}
      </fieldset>}
      <Field label="Notes (optional)" id="notes" error={errors.notes}>{props =>
        <textarea {...props} rows={3} maxLength={2000} value={values.notes} onChange={set('notes')} />}</Field>
      <div className="actions">
        <button className="button primary" disabled={saving}>{saving ? 'Saving…' : id ? 'Save changes' : 'Save and open chart'}</button>
        <Link className="button quiet" to={id ? `/people/${id}` : '/'}>Cancel</Link>
      </div>
    </form>
  </main>
}
