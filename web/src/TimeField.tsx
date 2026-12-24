import { useState } from 'react'

interface Props { id: string; value: string; onChange: (time: string) => void; 'aria-invalid'?: true; 'aria-describedby'?: string }

const two = (text: string) => text.length === 1 ? `0${text}` : text

/** Hours, minutes, optional seconds and AM or PM. An hour of 0 or 13 to 23 is read as the 24-hour clock. Empty until it is complete. */
export function readTime(hour: string, minute: string, second: string, half: string): string {
  if (!hour || !minute || outOfRange(hour, minute, second)) return ''
  const h = Number(hour), plain = h === 0 || h > 12
  if (!plain && !half) return ''
  return [plain ? h : h % 12 + (half === 'PM' ? 12 : 0), minute, second || 0].map(n => two(String(Number(n)))).join(':')
}
const outOfRange = (hour: string, minute: string, second: string) => Number(hour) > 23 || Number(minute) > 59 || Number(second) > 59

/** Starts empty: a time that is filled in for someone is easily left wrong. */
export function TimeField({ id, value, onChange, ...aria }: Props) {
  const [h = '', m = '', s = ''] = value.split(':')
  const [part, setPart] = useState({
    hour: h && String(Number(h) % 12 || 12), minute: m, second: s === '00' ? '' : s, half: h && (Number(h) < 12 ? 'AM' : 'PM'),
  })
  const change = (patch: Partial<typeof part>) => {
    const next = { ...part, ...patch }
    setPart(next)
    onChange(readTime(next.hour, next.minute, next.second, next.half))
  }
  const box = (name: 'hour' | 'minute' | 'second', label: string, hint: string) =>
    <input {...(name === 'hour' ? { id, ...aria } : {})} aria-label={label} inputMode="numeric" maxLength={2} placeholder={hint} autoComplete="off"
      value={part[name]} onChange={e => change({ [name]: e.target.value.replace(/\D/g, '') })}
      onBlur={() => name !== 'hour' && setPart(p => ({ ...p, [name]: two(p[name]) }))} />
  const plain = part.hour !== '' && (Number(part.hour) === 0 || Number(part.hour) > 12)
  return <>
    <div className="time-field" role="group" aria-label="Birth time">
      {box('hour', 'Hour', 'Hour')}<span aria-hidden="true">:</span>{box('minute', 'Minute', 'Min')}<span aria-hidden="true">:</span>
      {box('second', 'Second, optional', 'Sec')}
      <Choice label="Morning or afternoon" options={['AM', 'PM']} value={plain ? '' : part.half} disabled={plain} onChange={half => change({ half })} />
    </div>
    {outOfRange(part.hour, part.minute, part.second) && <p className="field-error" role="status">Hours go up to 23, minutes and seconds to 59.</p>}
  </>
}

/** A short set of choices shown side by side. */
export function Choice({ label, options, value, onChange, disabled }: {
  label: string; options: (string | [string, string])[]; value: string; onChange: (value: string) => void; disabled?: boolean
}) {
  return <div className="choice" role="group" aria-label={label}>{options.map(option => {
    const [key, text] = typeof option === 'string' ? [option, option] : option
    return <button key={key} type="button" disabled={disabled} aria-pressed={value === key} onClick={() => onChange(key)}>{text}</button>
  })}</div>
}
