/** Where things go on the sky wheel. No drawing here, so it can be checked on its own. */
export const SIZE = 400
export const RIM = 198, EDGE = 164, ORBIT = 150 // the outer rim, the inside of the sign band, and the ring the planets sit on
const C = SIZE / 2, NAME = 13 // NAME matches the font size in styles.css

export interface Body { name: string; longitude: number }
export interface Box { left: number; right: number; top: number; bottom: number }
export type Placed<T> = T & { dot: Spot; label: Spot; box: Box }
type Spot = readonly [number, number]

/** Mesha starts at the top and the signs run anticlockwise, as they do in the sky. */
export function at(longitude: number, radius: number): Spot {
  const angle = (longitude + 90) * Math.PI / 180
  return [C + radius * Math.cos(angle), C - radius * Math.sin(angle)]
}
export const line = (longitude: number, from: number, to: number) => {
  const [x1, y1] = at(longitude, from), [x2, y2] = at(longitude, to)
  return { x1, y1, x2, y2 }
}
/** Turns text to follow the band, and never upside down. */
export const along = (longitude: number) => {
  const angle = (longitude + 90) % 360
  return 90 - angle + (angle > 180 ? 180 : 0)
}

export const boxOf = ([x, y]: Spot, name: string): Box => {
  const half = name.length * NAME * .3 + 3
  return { left: x - half, right: x + half, top: y - NAME * .6, bottom: y + NAME * .6 }
}
export const meet = (a: Box, b: Box) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom
const crosses = ([x1, y1]: Spot, [x2, y2]: Spot, box: Box) => {
  for (let i = 1; i < 20; i++) {
    const x = x1 + (x2 - x1) * i / 20, y = y1 + (y2 - y1) * i / 20
    if (x > box.left && x < box.right && y > box.top && y < box.bottom) return true
  }
  return false
}
const inside = (b: Box) => [[b.left, b.top], [b.right, b.top], [b.left, b.bottom], [b.right, b.bottom]]
  .every(([x, y]) => Math.hypot(x - C, y - C) < EDGE - 2)

/** Each planet sits at its true place on the ring. Its name goes to the nearest spot inside that covers nothing else. */
export function place<T extends Body>(bodies: T[]): Placed<T>[] {
  const dots = bodies.map(b => ({ name: b.name, spot: at(b.longitude, ORBIT) }))
  const taken = dots.map(({ spot: [x, y] }) => ({ left: x - 8, right: x + 8, top: y - 8, bottom: y + 8 }))
  const placed: Placed<T>[] = []
  for (const body of [...bodies].sort((a, b) => a.longitude - b.longitude)) {
    const dot = at(body.longitude, ORBIT)
    let best: { cost: number; label: Spot; box: Box } | null = null
    for (let radius = ORBIT - 14; radius > 0; radius -= 6) {
      for (const turn of [0, 6, -6, 12, -12, 18, -18, 24, -24, 32, -32, 40, -40]) {
        const label = at(body.longitude + turn, radius), box = boxOf(label, body.name)
        if (!inside(box) || taken.some(t => meet(t, box))) continue
        const tangled = placed.filter(p => crosses(dot, label, p.box) || crosses(p.dot, p.label, box)).length
        const cost = ORBIT - radius + Math.abs(turn) * 1.2 + tangled * 60
        if (!best || cost < best.cost) best = { cost, label, box }
      }
    }
    if (!best) continue // the middle has room for far more than nine names
    taken.push(best.box)
    placed.push({ ...body, dot, label: best.label, box: best.box })
  }
  return placed
}
