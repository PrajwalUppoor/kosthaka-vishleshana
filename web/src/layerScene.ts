import {
  BoxGeometry, CanvasTexture, Color, CylinderGeometry, DoubleSide, Group, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, PerspectiveCamera,
  PlaneGeometry, QuadraticBezierCurve3, Quaternion, Raycaster, Scene, SphereGeometry, Sprite, SpriteMaterial, SRGBColorSpace, TorusGeometry,
  Vector2, Vector3, WebGLRenderer, type Material, type Object3D, type Texture,
} from 'three'
import { notablyRetrograde, ordinal, type Bhava, type LayerView, type Tone } from './api'
import { CELLS } from './ChartGrid'

// Lighter steps of the page's tone colours, for the dark stage
const TONES: Record<Tone, string> = { supportive: '#7fd19b', mixed: '#f0b429', challenging: '#f08a7c', neutral: '#a9c0c4' }
const INK = '#0f2f38', PALE = '#cfdfe0'
const SANS = "'Instrument Sans Variable', sans-serif", SERIF = "'Source Serif 4 Variable', serif"
const GAP = 2.15, UP = new Vector3(0, 1, 0)
// `whole` is 1 with the stack in view and 0 with one plate filling the frame
const HOME = { turn: .5, tilt: 1.06, middle: 2.75, whole: 1 }
const SAYS: Record<Tone, string> = { supportive: 'helps', mixed: 'helps and strains', challenging: 'strains', neutral: 'not counted' }

export interface Hint { title: string; lines: string[]; x: number; y: number }
interface Options {
  signs: string[]
  still: boolean                             // the reader asked for less motion
  onHint: (hint: Hint | null) => void
  onHouse: (house: number) => void
  onStep: (step: number | null) => void      // the layer being laid down while playing; 3 is the outcome
  onLost: () => void
}

const cell = (sign: number) => new Vector3(CELLS[sign][1] - 2.5, 0, CELLS[sign][0] - 2.5)
const ease = (t: number) => 1 - (1 - Math.min(Math.max(t, 0), 1)) ** 3

function paint(width: number, height: number, draw: (c: CanvasRenderingContext2D) => void): Texture {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  draw(canvas.getContext('2d')!)
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace
  texture.anisotropy = 8
  return texture
}

/** One chart seen from above, in the South Indian layout, with the judged sign filled by its verdict. */
function plate(layer: LayerView, step: number, signs: string[]) {
  const S = 256, tone = TONES[layer.verdict.tone]
  return paint(S * 4, S * 4, c => {
    c.fillStyle = 'rgba(28,74,86,.66)' // veils the layers under it
    c.fillRect(0, 0, S * 4, S * 4)
    signs.forEach((name, i) => {
      const [row, column] = CELLS[i], x = (column - 1) * S, y = (row - 1) * S
      if (i === layer.focus) {
        c.fillStyle = tone
        c.globalAlpha = .42
        c.fillRect(x, y, S, S)
        c.globalAlpha = 1
      }
      c.strokeStyle = 'rgba(207,223,224,.75)'
      c.lineWidth = 4
      c.strokeRect(x, y, S, S)
      if (i === layer.first) { // the corner stroke that marks the rising sign
        c.beginPath()
        c.moveTo(x + S - 76, y + S)
        c.lineTo(x + S, y + S - 76)
        c.stroke()
      }
      c.fillStyle = PALE
      c.textBaseline = 'top'
      c.font = `500 40px ${SANS}`
      c.fillText(name, x + 14, y + 14, S - 84)
      c.textAlign = 'right'
      c.font = `700 40px ${SANS}`
      c.fillText(String((i - layer.first + 12) % 12 + 1), x + S - 14, y + 14)
      c.textAlign = 'left'
    })
    c.textAlign = 'center'
    c.fillStyle = '#fff'
    c.font = `600 72px ${SERIF}`
    const words = `${step} ${layer.title}`.split(' '), lines = words.length > 2 ? [words.slice(0, 2).join(' '), words.slice(2).join(' ')] : [words.join(' ')]
    lines.forEach((line, n) => c.fillText(line, S * 2, S * 2 - lines.length * 42 + n * 84, S * 1.9))
  })
}

function word(text: string, color: string, font = `600 72px ${SERIF}`, size = .4) {
  const probe = document.createElement('canvas').getContext('2d')!
  probe.font = font
  const width = Math.ceil(probe.measureText(text).width) + 32, height = 104
  const map = paint(width, height, c => {
    c.font = font
    c.textAlign = 'center'
    c.textBaseline = 'middle'
    c.lineWidth = 12
    c.lineJoin = 'round'
    c.strokeStyle = INK // a rim, so a name stays readable over lines
    c.strokeText(text, width / 2, height / 2)
    c.fillStyle = color
    c.fillText(text, width / 2, height / 2)
  })
  const sprite = new Sprite(new SpriteMaterial({ map, transparent: true, depthTest: false }))
  sprite.scale.set(size * width / height, size, 1)
  return sprite
}

const rod = new CylinderGeometry(1, 1, 1, 6)

/** A curved line that can be drawn bit by bit. Straining lines are dashed, so colour is not the only sign. */
function line(from: Vector3, to: Vector3, lift: number, tone: string, dashed: boolean, radius: number) {
  const bend = from.clone().lerp(to, .5).add(new Vector3(0, lift, 0))
  const points = new QuadraticBezierCurve3(from, bend, to).getSpacedPoints(44)
  const pieces = points.slice(1).map((p, i) => [points[i], p] as const).filter((_, i) => !dashed || i % 5 < 3)
  const mesh = new InstancedMesh(rod, new MeshBasicMaterial({ color: tone, transparent: true }), pieces.length)
  pieces.forEach(([a, b], i) => {
    const along = b.clone().sub(a), length = along.length() || .001
    mesh.setMatrixAt(i, new Matrix4().compose(a.clone().lerp(b, .5), new Quaternion().setFromUnitVectors(UP, along.normalize()),
      new Vector3(radius, length * 1.08, radius)))
  })
  mesh.frustumCulled = false
  return { mesh, draw: (t: number) => { mesh.count = Math.round(pieces.length * ease(t)); mesh.visible = mesh.count > 0 } }
}

/** Where each planet stands on a plate. Planets that share a sign are spread out inside it. */
function seats(layer: LayerView) {
  const out: Record<string, Vector3> = {}
  for (let sign = 0; sign < 12; sign++) {
    const here = layer.bodies.filter(b => b.sign === sign), across = here.length > 4 ? 3 : Math.min(here.length, 2), down = Math.ceil(here.length / across)
    here.forEach((b, i) => {
      out[b.name] = cell(sign).add(new Vector3(((i % across) - (across - 1) / 2) * (across === 3 ? .32 : .44), .05,
        .1 + (Math.floor(i / across) - (down - 1) / 2) * (down > 2 ? .24 : .32)))
    })
  }
  return out
}

interface Built { group: Group; grow: ((t: number) => void)[]; fade: (alpha: number) => void }

/** The stacked charts. It draws only when something changes, so an open page costs nothing. */
export class LayerScene {
  private renderer: WebGLRenderer
  private scene = new Scene()
  private camera = new PerspectiveCamera(30, 1, .1, 100)
  private stack = new Group()
  private built: Built[] = []
  private thread: ((t: number) => void)[] = []
  private seal = new Group()
  private column = new Group()
  private bhava!: Bhava
  private view = { ...HOME }
  private aim = { ...HOME }
  private home = HOME
  private alpha = [1, 1, 1, 1]      // the three layers, then what joins them
  private aimAlpha = [1, 1, 1, 1]
  private joins: MeshBasicMaterial[] = []
  private hidden = new Set<number>()
  private frame = 0
  private started: number | null = null
  private pace = 1
  private step: number | null = null
  private last = 0
  private grip: { x: number; y: number; moved: boolean } | null = null
  private watch: ResizeObserver
  private stop = new AbortController()
  private canvas: HTMLCanvasElement
  private options: Options

  constructor(canvas: HTMLCanvasElement, options: Options) {
    this.canvas = canvas
    this.options = options
    this.renderer = new WebGLRenderer({ canvas, antialias: true })
    this.renderer.setClearColor(new Color(INK))
    this.scene.add(this.stack)
    this.watch = new ResizeObserver(() => this.resize())
    this.watch.observe(canvas.parentElement!)
    const on = <K extends keyof HTMLElementEventMap>(type: K, act: (e: HTMLElementEventMap[K]) => void) =>
      canvas.addEventListener(type, act, { signal: this.stop.signal })
    on('pointerdown', e => { this.grip = { x: e.clientX, y: e.clientY, moved: false }; canvas.setPointerCapture(e.pointerId) })
    on('pointermove', e => this.move(e))
    on('pointerup', e => { if (this.grip && !this.grip.moved) this.choose(e); this.grip = null })
    on('pointercancel', () => { this.grip = null })
    on('pointerleave', e => { if (e.pointerType === 'mouse') options.onHint(null) })
    on('keydown', e => {
      const turn = { ArrowLeft: -.15, ArrowRight: .15 }[e.key], tilt = { ArrowUp: -.1, ArrowDown: .1 }[e.key]
      if (turn === undefined && tilt === undefined) return
      e.preventDefault()
      this.turn(turn ?? 0, tilt ?? 0)
    })
    canvas.addEventListener('webglcontextlost', () => options.onLost(), { signal: this.stop.signal })
    this.resize()
  }

  /** Shows one bhava. The first time the layers are laid down one by one; later only the lines are drawn again. */
  show(bhava: Bhava, whole: boolean) {
    this.clear()
    this.bhava = bhava
    const { signs } = this.options, lords: Vector3[] = []
    bhava.layers.forEach((layer, n) => {
      const group = new Group(), grow: Built['grow'] = [], at = seats(layer), materials: Material[] = []
      const sheet = new Mesh(new PlaneGeometry(4, 4), new MeshBasicMaterial({ map: plate(layer, n + 1, signs), transparent: true, side: DoubleSide, depthWrite: false }))
      sheet.rotation.x = -Math.PI / 2
      sheet.userData = { plate: n }
      group.add(sheet)
      const active = new Set([bhava.lord, ...layer.links.map(l => l.planet)])
      for (const body of layer.bodies) {
        const mine = layer.links.filter(l => l.planet === body.name), seat = at[body.name], lit = active.has(body.name)
        const near = mine.find(l => l.kind !== 'aspect'), color = near && near.tone !== 'neutral' ? TONES[near.tone] : lit ? '#fff' : '#8fa9ae'
        const dot = new Mesh(new SphereGeometry(lit ? .062 : .042, 16, 12), new MeshBasicMaterial({ color, transparent: true }))
        dot.position.copy(seat)
        const label = word(body.name.slice(0, 2) + (notablyRetrograde(body) ? 'ᴿ' : ''), lit ? '#fff' : '#a9c0c4', undefined, lit ? .36 : .27)
        label.position.copy(seat).add(new Vector3(0, .2, 0))
        const reach = new Mesh(new SphereGeometry(.2, 8, 6), new MeshBasicMaterial({ visible: false }))
        reach.position.copy(seat).add(new Vector3(0, .1, 0))
        reach.userData = { hint: this.about(layer, body.name, n) }
        group.add(dot, label, reach)
        if (body.name === bhava.lord) {
          const ring = new Mesh(new TorusGeometry(.12, .014, 8, 32), new MeshBasicMaterial({ color: '#fff', transparent: true }))
          ring.rotation.x = Math.PI / 2
          ring.position.copy(seat)
          group.add(ring)
          lords.push(seat.clone().add(new Vector3(0, n * GAP, 0)))
        }
      }
      for (const link of layer.links.filter(l => l.kind === 'aspect')) {
        const target = link.sign === layer.focus ? cell(link.sign).add(new Vector3(0, .02, 0)) : at[bhava.lord] && layer.id === 'birth' ? at[bhava.lord] : cell(link.sign)
        const arc = line(at[link.planet], target, .62, TONES[link.tone], link.tone === 'challenging', .016)
        group.add(arc.mesh)
        grow.push(arc.draw)
      }
      group.traverse(o => {
        const m = (o as Mesh).material as Material | undefined
        o.renderOrder = n * 10 + (o === sheet ? 0 : o instanceof Sprite ? 2 : 1) // each layer is drawn whole before the one above it
        if (m?.visible) materials.push(m)
      })
      group.position.y = n * GAP
      this.stack.add(group)
      this.built.push({ group, grow, fade: a => materials.forEach(m => { m.opacity = a }) })
    })

    // The sign of the bhava is one column through the birth chart and the sky
    const tone = TONES[({ yes: 'supportive', later: 'mixed', unclear: 'mixed', effort: 'challenging' } as const)[bhava.outcome.answer]]
    this.column = new Group()
    const column = new Mesh(new BoxGeometry(1, GAP * 2, 1), new MeshBasicMaterial({ color: PALE, transparent: true, opacity: .07, depthWrite: false, side: DoubleSide }))
    column.position.copy(cell(bhava.layers[0].focus)).setY(GAP)
    column.renderOrder = 29
    this.stack.add(this.column.add(column))

    // The bhava's lord is followed from layer to layer, and up to the answer
    const top = new Vector3(0, GAP * 2 + 1.15, 0)
    ;[...lords, top].slice(1).forEach((to, i) => {
      const strand = line(lords[i], to, 0, '#ffffff', false, .013)
      strand.mesh.renderOrder = 30
      this.joins.push(strand.mesh.material)
      this.stack.add(strand.mesh)
      this.thread.push(strand.draw)
    })
    this.seal = new Group()
    const ring = new Mesh(new TorusGeometry(.3, .035, 12, 48), new MeshBasicMaterial({ color: tone, transparent: true }))
    ring.rotation.x = Math.PI / 2
    const answer = word(bhava.outcome.title, '#fff', undefined, .56)
    answer.position.y = .5
    ring.renderOrder = answer.renderOrder = 31
    this.seal.add(ring, answer)
    this.seal.position.copy(top)
    this.stack.add(this.seal)
    this.apply()
    if (whole) this.play(); else this.run(2.6, 3.2)
  }

  play() { this.run(0, 1) }

  private run(from: number, pace: number) {
    this.pace = pace
    if (this.options.still) { this.started = null; this.pose(99) } else this.started = performance.now() - from * 1000 / pace
    this.wake()
  }

  /** The state of the whole picture `t` seconds into the laying down. A replay of the lines alone starts later and runs faster. */
  private pose(t: number) {
    const links = this.pace > 1
    this.built.forEach(({ group, grow }, n) => {
      const down = links ? 1 : ease((t - n * 1.5) / .7), drawn = links ? (t - 2.6 - n * .5) / 1.2 : (t - n * 1.5 - .6) / .8
      group.position.y = n * GAP + (1 - down) * 1.4
      group.visible = down > 0 && this.alpha[n] > .02 && !this.hidden.has(n)
      this.built[n].fade(this.alpha[n] * down)
      grow.forEach(g => g(drawn))
    })
    this.thread.forEach((draw, i) => draw(this.alpha[3] < .05 || this.hidden.has(i) || this.hidden.has(i + 1) ? 0 : links ? (t - 3 - i * .5) / 1.2 : (t - 1.7 - i * 1.5) / .7))
    this.joins.forEach(m => { m.opacity = this.alpha[3] })
    this.seal.visible = this.column.visible = this.alpha[3] > .05
    this.seal.children.forEach(o => { ((o as Mesh).material as Material).opacity = this.alpha[3] })
    const end = links ? (t - 4.6) / .8 : (t - 5.2) / .5
    this.seal.scale.setScalar(Math.max(ease(end), .001))
    if (!links) {
      const step = t >= 6 ? null : t >= 4.7 ? 3 : Math.min(Math.floor(t / 1.5), 2)
      if (step !== this.step) { this.step = step; this.options.onStep(step) }
    }
    return t < 6
  }

  /** Looks at one layer from above, alone, or shows them all again. */
  focus(layer: number | null) {
    this.aimAlpha = [0, 1, 2, 3].map(n => layer === null || layer === n ? 1 : 0)
    this.home = layer === null ? HOME : { turn: 0, tilt: .28, middle: layer * GAP, whole: 0 }
    this.aim = { ...this.home }
    if (this.options.still) { this.view = { ...this.aim }; this.alpha = [...this.aimAlpha] }
    this.wake()
  }

  hide(layers: number[]) { this.hidden = new Set(layers); this.wake() }

  reset() { this.aim = { ...this.home }; this.wake() }

  dispose() {
    cancelAnimationFrame(this.frame)
    this.stop.abort()
    this.watch.disconnect()
    this.clear()
    this.renderer.dispose()
  }

  private turn(turn: number, tilt: number) {
    this.aim.turn += turn
    this.aim.tilt = Math.min(Math.max(this.aim.tilt + tilt, .15), 1.45)
    this.wake()
  }

  private clear() {
    this.stack.traverse((o: Object3D) => {
      const { geometry, material } = o as Mesh
      if (geometry && geometry !== rod) geometry.dispose()
      if (material) { (material as MeshBasicMaterial).map?.dispose(); (material as Material).dispose() }
    })
    this.stack.clear()
    this.built = []
    this.thread = []
    this.joins = []
  }

  private about(layer: LayerView, name: string, n: number): Omit<Hint, 'x' | 'y'> {
    const { signs } = this.options, { house, lord, layers: [birth] } = this.bhava, body = layer.bodies.find(b => b.name === name)!
    const place = (sign: number) => sign !== layer.focus || n === 1 ? `its lord ${lord}` : `the ${ordinal(house)} house`
    const lines = layer.links.filter(l => l.planet === name).map(l =>
      `${l.kind === 'aspect' ? `Aspects ${n === 2 && l.sign !== layer.focus ? `the birth place of its lord ${lord}` : place(l.sign)}`
        : l.kind === 'conjunction' ? `Is with the lord ${lord}` : n === 1 ? 'Is in the sign judged here' : l.sign === birth.focus ? `Is in the ${ordinal(house)} house` : `Is on the birth place of ${lord}`}: ${SAYS[l.tone]}`)
    if (name === lord) lines.unshift(`Rules the ${ordinal(house)} house`)
    return { title: `${name} in ${signs[body.sign]}, ${layer.title}`, lines: lines.length ? lines : ['Plays no part in this bhava here'] }
  }

  private resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas.parentElement!
    if (!w || !h) return
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    this.renderer.setSize(w, h, false)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
    this.wake()
  }

  private apply() {
    const { turn, tilt, middle, whole } = this.view, half = Math.tan(Math.PI / 12)
    // Far enough to hold a plate's diagonal across, and the stack with its answer from top to bottom
    const tall = whole * (GAP * 2 + 1.5) * Math.sin(tilt) / 2 + (2.05 + whole * .45) * Math.cos(tilt)
    const far = Math.max(tall / half, (2.1 + whole * .5) / (half * this.camera.aspect)) + .5 + whole
    this.camera.position.set(far * Math.sin(tilt) * Math.sin(turn), middle + far * Math.cos(tilt), far * Math.sin(tilt) * Math.cos(turn))
    this.camera.lookAt(0, middle, 0)
  }

  private wake() { if (!this.frame) { this.last = performance.now(); this.frame = requestAnimationFrame(t => this.draw(t)) } }

  private draw(now: number) {
    this.frame = 0
    const near = this.options.still ? 1 : 1 - Math.exp(-(now - this.last) / 110)
    this.last = now
    let busy = false
    for (const key of ['turn', 'tilt', 'middle', 'whole'] as const) {
      const left = this.aim[key] - this.view[key]
      this.view[key] += Math.abs(left) < .001 ? left : left * near
      busy ||= Math.abs(left) >= .001
    }
    this.alpha = this.alpha.map((a, i) => {
      const left = this.aimAlpha[i] - a
      busy ||= Math.abs(left) >= .01
      return Math.abs(left) < .01 ? this.aimAlpha[i] : a + left * near
    })
    if (this.built.length) {
      const playing = this.pose(this.started === null ? 99 : (now - this.started) / 1000 * this.pace)
      if (playing) busy = true; else this.started = null
    }
    this.apply()
    this.renderer.render(this.scene, this.camera)
    if (busy) this.wake()
  }

  private hit(e: PointerEvent) {
    const box = this.canvas.getBoundingClientRect(), ray = new Raycaster()
    this.scene.updateMatrixWorld()
    this.camera.updateMatrixWorld()
    ray.setFromCamera(new Vector2((e.clientX - box.left) / box.width * 2 - 1, 1 - (e.clientY - box.top) / box.height * 2), this.camera)
    const shown = this.built.filter((b, n) => b.group.visible && this.aimAlpha[n] === 1).map(b => b.group)
    const found = ray.intersectObjects(shown).filter(h => h.object.userData.hint || h.object.userData.plate !== undefined)
    // A planet wins over the plate it stands on
    const planet = found.find(h => h.object.userData.hint), sheet = found.find(h => h.object.userData.plate !== undefined)
    return { planet, sheet, x: e.clientX - box.left, y: e.clientY - box.top }
  }

  private move(e: PointerEvent) {
    if (this.grip) {
      const [dx, dy] = [e.clientX - this.grip.x, e.clientY - this.grip.y]
      if (!this.grip.moved && Math.hypot(dx, dy) < 5) return
      this.grip = { x: e.clientX, y: e.clientY, moved: true }
      this.options.onHint(null)
      return this.turn(-dx * .008, e.pointerType === 'mouse' ? -dy * .006 : 0) // a finger moving up or down scrolls the page
    }
    if (e.pointerType !== 'mouse') return
    const { planet, sheet, x, y } = this.hit(e)
    this.canvas.style.cursor = planet || (sheet && this.houseAt(sheet)) ? 'pointer' : 'grab'
    this.options.onHint(planet ? { ...planet.object.userData.hint, x, y } : null)
  }

  private houseAt(found: { object: Object3D; point: Vector3 }) {
    if (found.object.userData.plate === 1) return 0 // a divisional chart has houses of its own
    const [row, column] = [Math.floor(found.point.z + 2) + 1, Math.floor(found.point.x + 2) + 1]
    const sign = CELLS.findIndex(([r, c]) => r === row && c === column)
    return sign < 0 ? 0 : (sign - this.bhava.layers[0].first + 12) % 12 + 1
  }

  private choose(e: PointerEvent) {
    const { planet, sheet, x, y } = this.hit(e)
    this.options.onHint(planet ? { ...planet.object.userData.hint, x, y } : null)
    const house = !planet && sheet ? this.houseAt(sheet) : 0
    if (house) this.options.onHouse(house)
  }
}
