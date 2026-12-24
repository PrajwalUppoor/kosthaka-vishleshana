import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError, coordinates, offset, timeKnown, useApi, type Person, type Place } from './api'
import { DateField, today } from './DateField'
import { PlaceField } from './PlaceField'
import { SkyWheel } from './SkyWheel'
import { Choice, TimeField } from './TimeField'
import { Field, Loading, Problem, useAccount, useMeta, useTitle } from './ui'
import { isUnsaved } from './unsaved'

const BLANK = {
  name: '', gender: 'Other', birth_date: '', birth_time: '', time_known: true, place: '', lat: '', lon: '',
  timezone: 'Asia/Kolkata', tz_offset: '', notes: '',
}
type Values = typeof BLANK
type Errors = Record<string, string>

export function NewPerson() {
  const { accounts, username } = useAccount(), guest = accounts && !username
  useTitle(guest ? 'Read a chart' : 'Add a person')
  return <PersonForm title={guest ? 'Read a chart' : 'Add a person'} />
}

/** The empty form beside the sky of the day. It is also the home page of someone with no saved people. */
export const PersonForm = (props: Heading) => <Form initial={BLANK} {...props} />
interface Heading { title: string; intro?: string; children?: ReactNode }

export function EditPerson() {
  const { id } = useParams()
  const { data, error, reload } = useApi<Person>(`/people/${id}`)
  useTitle('Edit birth details')
  if (error) return <main className="page"><Problem error={error} retry={reload} /></main>
  if (!data) return <main className="page"><Loading /></main>
  return <Form key={data.id} id={data.id} title="Edit birth details" initial={{
    name: data.name, gender: data.gender, birth_date: data.birth_local.slice(0, 10), birth_time: data.birth_local.slice(11), time_known: timeKnown(data),
    place: data.place, lat: String(data.lat), lon: String(data.lon), timezone: data.timezone,
    tz_offset: String(data.tz_offset), notes: data.notes,
  }} />
}

function check(v: Values, manual: boolean): Errors {
  const errors: Errors = {}
  if (!v.name.trim()) errors.name = 'Enter a name'
  if (!v.birth_date) errors.birth_date = 'Enter the full date, such as 15 Aug 1995'
  else if (v.birth_date > today()) errors.birth_date = 'This date is in the future'
  if (v.time_known && !v.birth_time) errors.birth_time = 'Enter the hour, minute and AM or PM, or say that the time is not known'
  if (!v.place.trim()) errors.place = 'Enter a birthplace'
  else if (!manual && !v.lat) errors.place = 'Choose a town from the list, or enter its latitude and longitude'
  if (manual && !v.lat) errors.lat = 'Enter the latitude'
  if (manual && !v.lon) errors.lon = 'Enter the longitude'
  if (v.timezone === 'fixed' && !v.tz_offset) errors.tz_offset = 'Enter the hours ahead of UTC'
  return errors
}

function Form({ initial, id, title, intro, children }: { initial: Values; id?: string } & Heading) {
  const { timezones, first_day } = useMeta()
  const { accounts, username } = useAccount()
  const canSave = !accounts || Boolean(username)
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
  const field = (name: Exclude<keyof Values, 'time_known'>) => ({ id: name, value: values[name], onChange: set(name), error: errors[name] })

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

  async function save(event: FormEvent | null, path = id ? `/people/${id}` : canSave ? '/people' : '/unsaved') {
    event?.preventDefault()
    const missing = check(values, manual)
    if (Object.keys(missing).length) return show(missing)
    setErrors({})
    setSaving(true)
    try {
      const saved = await api<Person>(path, {
        method: id ? 'PUT' : 'POST',
        body: {
          ...values, birth_time: values.time_known ? values.birth_time : null, lat: Number(values.lat), lon: Number(values.lon),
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

  return <main className="page form-page">
    <div className="form-side">
      <h1>{title}</h1>
      {intro && <p>{intro}</p>}
      <form onSubmit={e => save(e)} noValidate>
        {errors.form && <p className="problem" role="alert">{errors.form}</p>}
        <Field label="Name" {...field('name')} maxLength={80} autoComplete="off" />
        <Field label="Birth date" id="birth_date" error={errors.birth_date}>{props =>
          <DateField {...props} value={values.birth_date} min={first_day} max={today()} confirm
            onChange={birth_date => change({ birth_date })} />}</Field>
        <div className="field-group">
          {values.time_known && <Field label="Birth time" id="birth_time" error={errors.birth_time}
            hint="Local clock time. A minute can matter, so use the birth record if you have it.">{props =>
            <TimeField {...props} value={values.birth_time} onChange={birth_time => change({ birth_time })} />}</Field>}
          <label className="check"><input type="checkbox" checked={!values.time_known}
            onChange={e => change({ time_known: !e.target.checked, birth_time: '' })} />I don’t know the birth time</label>
          {!values.time_known && <p className="hint">You will see what the Moon and planets show for that day. The rising sign, houses and dates need a time, so they are left out.</p>}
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
        <div className="field"><span>Gender</span>
          <Choice label="Gender" options={['Female', 'Male', ['Other', 'Other or skip']]} value={values.gender} onChange={gender => change({ gender })} /></div>
        <Field label="Notes (optional)" id="notes" error={errors.notes}>{props =>
          <textarea {...props} rows={3} maxLength={2000} value={values.notes} onChange={set('notes')} />}</Field>
        <div className="actions">
          <button className="button primary" disabled={saving}>{saving ? 'Working…'
            : id ? (isUnsaved(id) ? 'Update chart' : 'Save changes') : canSave ? 'Save and open chart' : 'Open chart'}</button>
          {!id && canSave && <button type="button" className="button" disabled={saving} onClick={() => save(null, '/unsaved')}>Open without saving</button>}
          {!intro && <Link className="button quiet" to={id ? `/people/${id}` : '/'}>Cancel</Link>}
        </div>
        {!id && !canSave && <p className="hint">This chart will not be saved. <Link to="/sign-in">Sign in</Link> first if you want to keep it.</p>}
      </form>
      {children}
    </div>
    <SkyWheel date={values.birth_date || today()} today={!values.birth_date} />
  </main>
}
