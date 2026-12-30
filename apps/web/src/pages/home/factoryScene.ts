// The overview graphic's drawing: an isometric factory, drawn on a canvas in code. A tray moves one
// stop at a time from the ticket to the truck, and the stations work while it waits.
// FactoryGraphic.tsx puts it on the page. The colors are described in DESIGN.md, Overview graphic.

type Point = [x: number, y: number, z: number]
type Flat = [x: number, y: number]
/** A solid's three visible sides: its top, its left side and its right side. */
type Tone = [top: string, left: string, right: string]
/** The space something fills, which decides what is drawn in front of what. */
type Bounds = [x0: number, y0: number, z0: number, x1: number, y1: number, z1: number]
type Thing = { bounds: Bounds; draw: () => void }

// The Greenhouse palette: change it here and in DESIGN.md together.
const palette = {
  ink: "#16302b", // outlines and lettering
  // What the factory builds
  workflow: ["#9fe0cb", "#4fb898", "#1f7f66"] as Tone, // the trays, and people's shirts
  component: ["#ffc2ae", "#f5825f", "#d15a39"] as Tone,
  client: ["#dcc8f5", "#a985dc", "#7650b0"] as Tone,
  // The island
  grass: "#cfe3b4",
  earth: "#2b6e59",
  shadow: "#0d211c",
  tree: ["#7dc096", "#4b966d"],
  trunk: "#5b3a4a",
  rock: ["#e6e3f2", "#b8b3d4"],
  road: "#47655f",
  curb: "#27403b",
  // The building
  base: ["#eef3e4", "#ffffff", "#b5d3bf"] as Tone,
  floor: "#f3e3c3",
  tile: "#dcc59b",
  floorShadow: "#cbb087",
  wallLeft: "#f3eedd",
  wallRight: "#fffdf6",
  wallEnd: ["#2f7a63", "#1f5c4a"],
  wallTop: "#a9d8c0",
  boardFrame: "#1f5c4a",
  board: "#f7e6bd",
  glass: "#c5e8e4",
  // Machines and people
  belt: ["#ffffff", "#c3dccb", "#8fb9a0"] as Tone,
  slat: "#c3dccb",
  metal: ["#ffffff", "#f3f7f0", "#bcd5c5"] as Tone,
  robot: ["#dff0e6", "#b5dbc6", "#7fb89b"] as Tone,
  robotEye: "#8ff5d6",
  yellow: ["#ffe7a8", "#f7cd62", "#e8b64a"] as Tone, // the scanner, the truck bed and hard hats
  lampOff: "#fff6d6",
  approved: ["#8fe0ae", "#2fae63", "#1f7f47"] as Tone,
  scan: "rgb(47 174 99 / 0.35)",
  skin: "#f0b48f",
  trousers: "#39506b",
  paperLine: "#7a8a86",
  tire: "#24332f",
}
const { ink, workflow, component, client, metal, robot, yellow, approved } = palette

const WIDTH = 1200
const HEIGHT = 850
const UNIT = 37
const PERIOD = 5200 // ms for one stop: the trays move for the first half and wait for the second
const GROUND = -0.35 // the floor is at 0
const BELT = 0.7
const WALL = 4.3

// Set when the graphic is mounted: the page only ever has one.
let ctx: CanvasRenderingContext2D
let scale = 1

// ---------- Drawing. x runs down and right, y down and left, z up. ----------

const project = (x: number, y: number, z = 0): Flat => [
  578 + (x - y) * 0.866 * UNIT,
  190 + (x + y) * 0.5 * UNIT - z * UNIT,
]
const clamp = (v: number) => Math.min(1, Math.max(0, v))
const mix = (a: number, b: number, t: number) => a + (b - a) * t
/** How far t is from a to b, eased at both ends. */
const span = (t: number, a: number, b: number) => {
  const s = clamp((t - a) / (b - a))
  return s * s * (3 - 2 * s)
}

function paint(fill: string | null, width = 1.2) {
  if (fill) {
    ctx.fillStyle = fill
    ctx.fill()
  }
  if (width) {
    ctx.strokeStyle = ink
    ctx.lineWidth = width
    ctx.stroke()
  }
}
function trace(points: Flat[]) {
  ctx.beginPath()
  points.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)))
}
function poly(points: Point[], fill: string, width?: number) {
  trace(points.map((p) => project(...p)))
  ctx.closePath()
  paint(fill, width)
}
/** A flat rectangle on the ground or floor. */
function slab(x0: number, y0: number, x1: number, y1: number, z: number, fill: string, width?: number) {
  poly([[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]], fill, width)
}
/** An upright rectangle facing left (along x, at y). */
function facingLeft(x0: number, x1: number, y: number, z0: number, z1: number, fill: string, width?: number) {
  poly([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], fill, width)
}
/** An upright rectangle facing right (along y, at x). */
function facingRight(x: number, y0: number, y1: number, z0: number, z1: number, fill: string, width?: number) {
  poly([[x, y0, z0], [x, y1, z0], [x, y1, z1], [x, y0, z1]], fill, width)
}
function line(points: Point[], width = 1.2, color = ink) {
  trace(points.map((p) => project(...p)))
  ctx.strokeStyle = color
  ctx.lineWidth = width
  ctx.stroke()
}
function limb(points: Point[], width: number, color: string) {
  line(points, width + 2.4)
  line(points, width, color)
}
function box(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, tone: Tone, width?: number) {
  facingLeft(x0, x1, y1, z0, z1, tone[1], width)
  facingRight(x1, y0, y1, z0, z1, tone[2], width)
  slab(x0, y0, x1, y1, z1, tone[0], width)
}
function circle([x, y]: Flat, r: number, fill: string, width?: number) {
  ctx.beginPath()
  ctx.arc(x, y, r, 0, 7)
  paint(fill, width)
}
function rounded(x: number, y: number, w: number, h: number, r: number, fill: string, width?: number) {
  ctx.beginPath()
  ctx.roundRect(x, y, w, h, r)
  paint(fill, width)
}
function cylinder(x: number, y: number, z0: number, z1: number, r: number, [top, left, right]: Tone) {
  const [cx, base] = project(x, y, z0)
  const [, lid] = project(x, y, z1)
  const rx = r * 1.2247 * UNIT
  const ry = r * 0.7071 * UNIT
  const side = (from: number) => {
    ctx.beginPath()
    ctx.moveTo(from, lid)
    ctx.lineTo(from, base)
    ctx.ellipse(cx, base, rx, ry, 0, from < cx ? Math.PI : Math.acos((from - cx) / rx), 0, true)
    ctx.lineTo(cx + rx, lid)
  }
  side(cx - rx)
  paint(left)
  side(cx + rx * 0.1)
  paint(right, 0)
  side(cx - rx)
  paint(null)
  ctx.beginPath()
  ctx.ellipse(cx, lid, rx, ry, 0, 0, 7)
  paint(top)
}
const planes = {
  left: [0.866, 0.5, 0, 1],
  right: [0.866, -0.5, 0, 1],
  floor: [0.866, 0.5, -0.866, 0.5],
} as const
const font = (size: number) => `600 ${size}px Inter, system-ui, sans-serif`
/** Lettering that lies on a surface. */
function textOn(plane: keyof typeof planes, text: string, at: Point, size: number, color = ink) {
  const [a, b, c, d] = planes[plane]
  ctx.save()
  ctx.translate(...project(...at))
  ctx.transform(a, b, c, d, 0, 0)
  ctx.font = font(size)
  ctx.textAlign = "center"
  ctx.textBaseline = "middle"
  ctx.fillStyle = color
  ctx.fillText(text, 0, 0)
  ctx.restore()
}

// ---------- The still parts, drawn once and kept as an image. ----------

function island(z: number, fill: string, width: number) {
  const [x0, y0, x1, y1, r] = [-2, -2, 15.6, 14.3, 1.5]
  const corners = [[x1 - r, y1 - r], [x0 + r, y1 - r], [x0 + r, y0 + r], [x1 - r, y0 + r]]
  const points = corners.flatMap(([cx, cy], corner) =>
    Array.from({ length: 11 }, (_, i): Point => {
      const angle = ((corner + i / 10) * Math.PI) / 2
      return [cx + r * Math.cos(angle), cy + r * Math.sin(angle), z]
    }),
  )
  poly(points, fill, width)
}
function tree(x: number, y: number, height: number) {
  const [cx, cy] = project(x, y, GROUND)
  const w = height * 0.2 * UNIT
  const top = cy - height * UNIT
  poly([[x, y, GROUND], [x - 1.5, y + 0.1, GROUND], [x - 1.3, y - 0.35, GROUND]], palette.shadow, 0)
  rounded(cx - 3, cy - 16, 6, 16, 0, palette.trunk)
  ctx.beginPath()
  ctx.moveTo(cx - w, cy - 14)
  ctx.lineTo(cx, top)
  ctx.lineTo(cx + w, cy - 14)
  ctx.quadraticCurveTo(cx, cy - 4, cx - w, cy - 14)
  paint(palette.tree[0])
  ctx.beginPath()
  ctx.moveTo(cx + w * 0.25, cy - 9)
  ctx.lineTo(cx, top)
  ctx.lineTo(cx + w, cy - 14)
  ctx.quadraticCurveTo(cx + w * 0.7, cy - 10, cx + w * 0.25, cy - 9)
  paint(palette.tree[1], 0)
  for (const [dx, dy] of [[-0.3, 0.35], [0.2, 0.5], [-0.1, 0.62]]) {
    const [bx, by] = [cx + dx * w, cy - dy * height * UNIT]
    trace([[bx - 4, by], [bx - 1, by + 5], [bx + 3, by]])
    paint(null, 1)
  }
}
function rock(x: number, y: number, size: number) {
  const [cx, cy] = project(x, y, GROUND)
  const shape = (points: Flat[], fill: string) => {
    trace(points.map(([a, b]): Flat => [cx + a * size, cy + b * size]))
    ctx.closePath()
    paint(fill)
  }
  shape([[-14, 0], [-10, -12], [1, -17], [12, -9], [15, 1], [3, 6]], palette.rock[0])
  shape([[1, -17], [12, -9], [15, 1], [3, 6], [4, -7]], palette.rock[1])
}
function tuft(x: number, y: number) {
  const [cx, cy] = project(x, y, GROUND)
  for (const d of [-4, 0, 4]) {
    trace([[cx + d * 0.4, cy], [cx + d, cy - 7 + Math.abs(d) * 0.4]])
    paint(null, 1.1)
  }
}

function drawStill() {
  // The island, built up in thin layers: its shadow, its side, then the grass.
  for (let d = 1.75; d > 1.35; d -= 0.02) island(GROUND - d, palette.shadow, 0)
  island(GROUND - 1.35, palette.earth, 1.4)
  for (let d = 1.33; d > 0; d -= 0.02) island(GROUND - d, palette.earth, 0)
  island(GROUND, palette.grass, 1.4)
  tree(-1.3, 8.2, 4.6)
  tree(-1.2, 9.7, 3.4)

  // The road
  slab(-2, 10.7, 15.6, 13.1, GROUND, palette.road)
  slab(-2, 10.7, 15.6, 11, GROUND, palette.curb, 0)
  for (const x of [6.2, 7.9, 13, 14.7]) slab(x, 11.95, Math.min(x + 0.9, 15.6), 12.1, GROUND, "#fff", 0)
  textOn("floor", "main", [11, 12, GROUND], 40, "#fff")

  // The base, floor and two back walls
  box(-0.3, -0.3, GROUND, 13.6, 10.1, 0, palette.base, 1.4)
  slab(0, 0, 13.3, 9.8, 0, palette.floor)
  for (let x = 1; x < 14; x++) line([[x, 0, 0], [x, 9.8, 0]], 0.7, palette.tile)
  for (let y = 1; y < 10; y++) line([[0, y, 0], [13.3, y, 0]], 0.7, palette.tile)
  facingRight(0, 0, 9.8, 0, WALL, palette.wallLeft)
  facingLeft(0, 13.3, 0, 0, WALL, palette.wallRight)
  facingLeft(-0.3, 0, 10.1, 0, WALL, palette.wallEnd[0])
  facingRight(0, 9.8, 10.1, 0, WALL, palette.wallEnd[1])
  facingRight(13.6, -0.3, 0, 0, WALL, palette.wallEnd[1])
  facingLeft(13.3, 13.6, 0, 0, WALL, palette.wallEnd[0])
  poly(
    [[-0.3, -0.3, WALL], [13.6, -0.3, WALL], [13.6, 0, WALL], [0, 0, WALL], [0, 10.1, WALL], [-0.3, 10.1, WALL]],
    palette.wallTop,
    1.4,
  )

  // The plan board, with a graph on it
  facingRight(0, 3.6, 8.8, 1.3, 3.75, palette.boardFrame)
  facingRight(0, 3.75, 8.65, 1.45, 3.6, palette.board)
  const [start, upper, lower, end]: Flat[] = [[8, 2.5], [6.5, 3.05], [6.5, 1.95], [5, 2.5]]
  for (const [a, b] of [[start, upper], [start, lower], [upper, end], [lower, end]]) line([[0, ...a], [0, ...b]], 1.6)
  for (const node of [start, upper, lower, end]) {
    const [y, z] = node
    facingRight(0, y - 0.36, y + 0.36, z - 0.24, z + 0.24, node === start || node === end ? "#fff" : component[0])
  }

  // The shelf signs and the window
  for (const [x, label, tone] of [[4.6, "Components", component], [8.1, "Clients", client]] as const) {
    facingLeft(x - 1.3, x + 1.3, 0, 3.15, 3.8, tone[0])
    textOn("left", label, [x, 0, 3.46], 15)
  }
  facingLeft(10.6, 12.6, 0, 1.6, 3.4, palette.glass)
  poly([[11, 0, 1.6], [11.5, 0, 1.6], [12.3, 0, 3.4], [11.8, 0, 3.4]], "rgb(255 255 255 / 0.55)", 0)
  line([[11.6, 0, 1.6], [11.6, 0, 3.4]])
  line([[10.6, 0, 2.5], [12.6, 0, 2.5]])

  // Shadows under the belts
  slab(0.5, 2.6, 12.4, 4.1, 0, palette.floorShadow, 0)
  slab(11.2, 4.1, 12.4, 8.4, 0, palette.floorShadow, 0)
  slab(2.6, 6.9, 11.2, 8.4, 0, palette.floorShadow, 0)
  slab(2.6, 8.4, 4.2, 9.8, 0, palette.floorShadow, 0)

  tree(14.6, 0.6, 3.6)
  tree(14.7, 2.5, 2.8)
  rock(14.6, 8.6, 1.2)
  rock(3.2, 13.7, 0.9)
  rock(12.4, 13.8, 0.8)
  for (const [x, y] of [[14.4, 5], [15, 6.6], [14.3, 9.9], [6, 13.7], [9, 13.8], [14.6, 13.6], [-0.6, 13.8]]) tuft(x, y)
}

// ---------- The line: where the belts run and the trays stop. ----------

const ROUTE: Flat[] = [[1.3, 3], [11.8, 3], [11.8, 7.4], [3.2, 7.4], [3.2, 11.9]]
const CORNERS = [10.5, 14.9, 23.5] // distances along the route
const STEP = 3.5
const STOP = { scope: 0, components: 1, clients: 2, checks: 5, review: 6, truck: 8 }

function along(distance: number): Flat {
  let left = distance
  for (let i = 0; ; i++) {
    const [ax, ay] = ROUTE[i]
    const [bx, by] = ROUTE[i + 1]
    const length = Math.abs(bx - ax) + Math.abs(by - ay)
    if (left <= length || i === ROUTE.length - 2) return [mix(ax, bx, left / length), mix(ay, by, left / length)]
    left -= length
  }
}
const stopAt = (stop: number) => along(stop * STEP)

function drawBelts(move: number) {
  // Back to front
  const belts: { area: [number, number, number, number]; legs: Flat[] }[] = [
    { area: [0.45, 2.15, 12.65, 3.85], legs: [[0.7, 3.7], [3, 3.7], [6, 3.7], [9, 3.7]] },
    { area: [2.35, 6.55, 4.05, 10.7], legs: [[2.5, 9.6], [3.9, 9.6]] },
    { area: [4.05, 6.55, 10.95, 8.25], legs: [[4.4, 8.1], [6.6, 8.1], [8.8, 8.1]] },
    { area: [10.95, 3.85, 12.65, 8.25], legs: [[12.5, 4.2], [12.5, 6], [12.5, 8.1], [11.1, 8.1]] },
  ]
  for (const { area, legs } of belts) {
    for (const [x, y] of legs) box(x - 0.08, y - 0.08, 0, x + 0.08, y + 0.08, 0.45, metal, 1)
    const [x0, y0, x1, y1] = area
    box(x0, y0, 0.4, x1, y1, BELT, palette.belt, 1.4)
  }
  // Slats that travel with the trays
  for (let d = -0.5 + ((move * STEP) % 0.7); d < 26.4; d += 0.7) {
    if (CORNERS.some((corner) => Math.abs(d - corner) < 0.86)) continue
    const [x, y] = d < 0 ? [ROUTE[0][0] + d, ROUTE[0][1]] : along(d)
    const across = (d > CORNERS[0] && d < CORNERS[1]) || d > CORNERS[2]
    const [dx, dy] = across ? [0.72, 0] : [0, 0.72]
    line([[x - dx, y - dy, BELT], [x + dx, y + dy, BELT]], 0.9, palette.slat)
  }
}

// ---------- What is on a tray: a graph of three components and a client. ----------

const COMPONENTS: Flat[] = [[-0.42, -0.42], [0.42, -0.42], [0.42, 0.42]]
const CLIENT: Flat = [-0.42, 0.42]
const EDGES = [[COMPONENTS[0], COMPONENTS[1]], [COMPONENTS[1], COMPONENTS[2]], [COMPONENTS[0], CLIENT], [CLIENT, COMPONENTS[2]]]

function componentCube(x: number, y: number, z: number, [dx, dy]: Flat) {
  box(x + dx - 0.2, y + dy - 0.2, z, x + dx + 0.2, y + dy + 0.2, z + 0.4, component, 1.1)
}
function clientCan(x: number, y: number, z: number) {
  const [cx, cy] = [x + CLIENT[0], y + CLIENT[1]]
  cylinder(cx, cy, z, z + 0.2, 0.2, client)
  cylinder(cx, cy, z + 0.2, z + 0.42, 0.2, client)
}

/** A tray at a stop, or on its way there. t is how far through the stop it is, from 0 to 1. */
function drawTray(stop: number, t: number, x: number, y: number, z: number) {
  const past = (station: number, at: number) => stop > station || (stop === station && t > at)
  const top = z + 0.14
  box(x - 0.75, y - 0.75, z, x + 0.75, y + 0.75, top, workflow)

  const ticket = stop > STOP.scope ? 1 : span(t, 0.62, 0.72)
  const hasComponents = past(STOP.components, 0.7)
  if (ticket && !hasComponents) {
    const height = top + (1 - ticket) * 0.8
    slab(x - 0.35, y - 0.45, x + 0.35, y + 0.45, height, "#fff")
    for (const dy of [-0.22, 0, 0.22]) line([[x - 0.2, y + dy, height], [x + 0.2, y + dy, height]], 1.4, palette.paperLine)
  }

  // The graph's edges draw themselves in once all its nodes are there.
  const edges = stop > STOP.clients ? 1 : stop === STOP.clients ? span(t, 0.76, 0.98) : 0
  if (edges)
    for (const [a, b] of EDGES)
      line([[x + a[0], y + a[1], top], [x + mix(a[0], b[0], edges), y + mix(a[1], b[1], edges), top]], 3)

  if (hasComponents) for (const at of COMPONENTS.slice(0, 2)) componentCube(x, y, top, at)
  if (past(STOP.clients, 0.7)) clientCan(x, y, top)
  if (hasComponents) componentCube(x, y, top, COMPONENTS[2])

  if (past(STOP.review, 0.75)) {
    const size = stop === STOP.review ? span(t, 0.75, 0.85) : 1
    ctx.save()
    ctx.translate(...project(x, y, top + 0.95))
    ctx.scale(size, size)
    circle([0, 0], 11, approved[1], 1.4)
    trace([[-5, 0], [-1.5, 4], [5.5, -4]])
    ctx.strokeStyle = "#fff"
    ctx.lineWidth = 2.6
    ctx.stroke()
    ctx.restore()
  }
}

// ---------- The stations. ----------

type Keyframe = [time: number, ...at: Point]
function keyframed(t: number, frames: Keyframe[]): Point {
  let i = 0
  while (i < frames.length - 2 && t > frames[i + 1][0]) i++
  const [from, ...a] = frames[i]
  const [to, ...b] = frames[i + 1]
  const s = span(t, from, to)
  return [mix(a[0], b[0], s), mix(a[1], b[1], s), mix(a[2], b[2], s)]
}

function drawPerson(x: number, y: number, hand: Point) {
  const [cx, cy] = project(x, y)
  ctx.beginPath()
  ctx.ellipse(cx - 5, cy, 17, 7, 0, 0, 7)
  paint(palette.floorShadow, 0)
  for (const d of [-5, 5]) rounded(cx + d - 4.5, cy - 27, 9, 29, 3, palette.trousers)
  limb([[x - 0.3, y + 0.3, 1.3], [x - 0.42, y + 0.42, 0.85]], 6, workflow[1])
  rounded(cx - 12, cy - 55, 24, 33, 8, workflow[1])
  circle([cx, cy - 66], 11, palette.skin)
  ctx.beginPath()
  ctx.arc(cx, cy - 68, 11.5, Math.PI, 0)
  ctx.closePath()
  paint(yellow[1])
  rounded(cx - 15, cy - 70, 30, 4, 2, yellow[1])
  for (const d of [-4, 4]) circle([cx + d, cy - 62], 1.4, ink, 0)
  const elbow: Point = [mix(x + 0.4, hand[0], 0.45), mix(y, hand[1], 0.45), Math.min(1.25, hand[2])]
  limb([[x + 0.26, y - 0.26, 1.35], elbow, hand], 6, workflow[1])
  circle(project(...hand), 4.5, palette.skin)
}

function drawShelf(x: number, item: "component" | "client") {
  box(x - 1.1, 0.08, 0, x + 1.1, 0.12, 2.8, metal)
  for (const z of [0.3, 1.15, 2]) {
    box(x - 1.1, 0.1, z, x + 1.1, 0.8, z + 0.08, metal)
    for (let i = 0; i < 4; i++) {
      const at = x - 0.78 + i * 0.52
      if (item === "component") box(at - 0.2, 0.22, z + 0.08, at + 0.2, 0.62, z + 0.48, component, 1)
      else cylinder(at, 0.42, z + 0.08, z + 0.5, 0.19, client)
    }
  }
  for (const dx of [-1.1, 1.04]) box(x + dx, 0.76, 0, x + dx + 0.06, 0.82, 2.8, metal, 0.9)
}

const ROBOT_Y = 1.5
function drawRobot(x: number, blink: boolean) {
  const face = ROBOT_Y + 0.4
  box(x - 0.45, ROBOT_Y - 0.4, 0, x + 0.45, face, 1.3, robot)
  facingLeft(x - 0.34, x + 0.34, face, 0.68, 1.16, ink)
  const eye = blink ? 0.01 : 0.09
  for (const dx of [-0.15, 0.15]) line([[x + dx, face, 0.92 - eye], [x + dx, face, 0.92 + eye]], 3.4, palette.robotEye)
}
/** The arm takes parts off the shelf, then sets them on the tray at t = 0.7. */
function drawArm(stop: number, t: number, load: (x: number, y: number, z: number) => void) {
  const [x, y] = stopAt(stop)
  const shelf = [x - 0.2, 1.45] as const
  const hand = keyframed(t, [
    [0, x, y, 2.3],
    [0.22, ...shelf, 2.3],
    [0.3, ...shelf, 1.95],
    [0.36, ...shelf, 2.3],
    [0.56, x, y, 2.3],
    [0.7, x, y, 1.42],
    [0.76, x, y, 1.42],
    [1, x, y, 2.3],
  ])
  // Two equal links, with the elbow bent upwards.
  const shoulder: Point = [x + 1.25, ROBOT_Y, 1.35]
  const [dx, dy, dz] = [hand[0] - shoulder[0], hand[1] - shoulder[1], hand[2] - shoulder[2]]
  const reach = Math.hypot(dx, dy, dz)
  const up: Point = [-dz * dx, -dz * dy, reach * reach - dz * dz]
  const bend = Math.sqrt(Math.max(0, 1.5 ** 2 - reach ** 2 / 4)) / (Math.hypot(...up) || 1)
  const elbow: Point = [
    shoulder[0] + dx / 2 + up[0] * bend,
    shoulder[1] + dy / 2 + up[1] * bend,
    shoulder[2] + dz / 2 + up[2] * bend,
  ]
  const [hx, hy, hz] = hand
  if (t > 0.3 && t < 0.7) load(hx, hy, hz - 0.58)
  box(hx - 0.6, hy - 0.6, hz - 0.16, hx + 0.6, hy + 0.6, hz - 0.06, metal, 1.1)
  limb([shoulder, elbow], 11, robot[1])
  limb([elbow, hand], 8, robot[0])
  circle(project(...shoulder), 8, yellow[1])
  circle(project(...elbow), 7, yellow[1])
  circle(project(...hand), 5, yellow[1])
}

// ---------- Depth: draw whatever is behind something before it. ----------

/** Whether a is behind b: below it, or further back on either axis. */
function isBehind(a: Bounds, b: Bounds) {
  const gap = 0.02
  if (a[5] <= b[2] + gap) return true
  const further = a[3] <= b[0] + gap || a[4] <= b[1] + gap
  return further && !(b[5] <= a[2] + gap || b[3] <= a[0] + gap || b[4] <= a[1] + gap)
}
function drawInOrder(things: Thing[]) {
  const areas = things.map(({ bounds: [x0, y0, z0, x1, y1, z1] }) => ({
    left: project(x0, y1)[0],
    right: project(x1, y0)[0],
    top: project(x0, y0, z1)[1],
    bottom: project(x1, y1, z0)[1],
  }))
  const drawn = new Set<number>()
  const visit = (i: number) => {
    if (drawn.has(i)) return
    drawn.add(i)
    const a = areas[i]
    areas.forEach((b, j) => {
      const overlap = a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom
      if (!drawn.has(j) && overlap && isBehind(things[j].bounds, things[i].bounds)) visit(j)
    })
    things[i].draw()
  }
  things.forEach((_, i) => visit(i))
}

// ---------- One frame. ----------

function truck(x: number, loaded: boolean): Thing[] {
  const y = stopAt(STOP.truck)[1]
  const alpha = clamp((x + 1.6) / 1.4) * clamp((12.4 - x) / 1.4) // fades at the island's edges
  if (alpha <= 0) return []
  const faded = (draw: () => void) => () => {
    ctx.save()
    ctx.globalAlpha = alpha
    draw()
    ctx.restore()
  }
  const wheel = (wx: number) => {
    ctx.save()
    ctx.translate(...project(wx, y + 0.86, GROUND + 0.32))
    ctx.transform(0.866, 0.5, 0, 1, 0, 0)
    circle([0, 0], 12, palette.tire)
    circle([0, 0], 5, "#fff")
    ctx.restore()
  }
  const parts: Thing[] = [
    {
      bounds: [x - 1, y - 0.86, GROUND, x + 1, y + 0.86, BELT],
      draw: faded(() => {
        slab(x - 1.1, y - 0.8, x + 2.2, y + 1.05, GROUND, palette.curb, 0)
        box(x - 1, y - 0.86, 0.3, x + 1, y + 0.86, BELT, yellow)
        wheel(x - 0.5)
      }),
    },
    {
      bounds: [x + 1.02, y - 0.86, GROUND, x + 2.2, y + 0.86, 1.65],
      draw: faded(() => {
        box(x + 1.02, y - 0.86, 0.05, x + 2.2, y + 0.86, 1.65, metal)
        facingLeft(x + 1.3, x + 2, y + 0.86, 0.85, 1.42, palette.glass)
        facingRight(x + 2.2, y - 0.68, y + 0.68, 0.85, 1.42, palette.glass)
        wheel(x + 1.62)
      }),
    },
  ]
  if (loaded) parts.push(trayThing(x, y, faded(() => drawTray(STOP.truck, 1, x, y, BELT))))
  return parts
}
function trayThing(x: number, y: number, draw: () => void): Thing {
  return { bounds: [x - 0.75, y - 0.75, BELT, x + 0.75, y + 0.75, 1.3], draw }
}

function scanner(t: number): Thing[] {
  const [x, y] = stopAt(STOP.checks)
  const post = (y0: number): Thing => ({
    bounds: [x - 0.3, y0, 0, x + 0.3, y0 + 0.4, 2.3],
    draw: () => box(x - 0.3, y0, 0, x + 0.3, y0 + 0.4, 2.3, yellow),
  })
  return [
    post(y - 1.4),
    post(y + 1),
    {
      bounds: [x - 0.85, y - 0.95, 1.31, x + 0.85, y + 0.95, 2.29],
      draw: () => {
        if (t < 0.52 || t > 0.96) return
        const beam = x + Math.cos(((t - 0.52) / 0.44) * Math.PI * 2) * 0.72
        facingRight(beam, y - 0.85, y + 0.85, BELT + 0.1, 2.3, palette.scan, 0)
        line([[beam, y - 0.85, BELT + 0.14], [beam, y + 0.85, BELT + 0.14]], 2.4, approved[1])
      },
    },
    {
      bounds: [x - 0.5, y - 1.4, 2.3, x + 0.5, y + 1.4, 3.15],
      draw: () => {
        box(x - 0.5, y - 1.4, 2.3, x + 0.5, y + 1.4, 3.15, yellow, 1.4)
        textOn("right", "Tests + evals", [x + 0.5, y, 2.93], 14)
        for (let i = 0; i < 4; i++)
          circle(project(x + 0.5, y + 0.75 - i * 0.5, 2.48), 3.4, t > 0.58 + i * 0.09 ? approved[1] : palette.lampOff)
      },
    },
  ]
}

/** A numbered label. On small screens it shows the short text, which stays readable. */
function label(at: Point, number: string, text: string, short: string) {
  const [cx, cy] = project(...at)
  const size = Math.max(15, 11 / scale)
  const words = scale < 0.6 ? short : text
  ctx.font = font(size)
  const w = ctx.measureText(words).width + size * 3
  const h = size * 2
  const left = cx - w / 2
  rounded(left, cy - h / 2 + 3, w, h, h / 2, ink, 0)
  rounded(left, cy - h / 2, w, h, h / 2, "#fff", 1.4)
  circle([left + h / 2, cy], size * 0.72, ink, 0)
  ctx.textBaseline = "middle"
  ctx.textAlign = "center"
  ctx.fillStyle = "#fff"
  ctx.fillText(number, left + h / 2, cy + 1)
  ctx.textAlign = "left"
  ctx.fillStyle = ink
  ctx.fillText(words, left + size * 2.05, cy + 1)
}

function drawMoving(time: number) {
  const t = (time / PERIOD) % 1
  const move = span(t, 0, 0.5)
  drawBelts(move)

  const things: Thing[] = []
  // A new tray drops in at the first stop. The rest move up one.
  if (t >= 0.3) {
    const [x, y] = stopAt(STOP.scope)
    things.push(
      trayThing(x, y, () => {
        ctx.save()
        ctx.globalAlpha = span(t, 0.3, 0.4)
        drawTray(STOP.scope, t, x, y, BELT + (1 - span(t, 0.3, 0.5)) * 1.1)
        ctx.restore()
      }),
    )
  }
  for (let stop = 1; stop <= STOP.truck; stop++) {
    if (stop === STOP.truck && t >= 0.5) break // now on the truck
    const [x, y] = along((stop - 1 + move) * STEP)
    things.push(trayThing(x, y, () => drawTray(stop, t, x, y, BELT)))
  }

  // 1. A person adds the ticket.
  const [sx] = stopAt(STOP.scope)
  const scopeHand = keyframed(t, [
    [0, sx + 0.5, 1.9, 1],
    [0.45, sx + 0.5, 1.9, 1.1],
    [0.62, sx + 0.1, 2.6, 1.6],
    [0.72, sx + 0.1, 2.6, 0.95],
    [1, sx + 0.5, 1.9, 1],
  ])
  things.push({ bounds: [sx - 0.4, 1.1, 0, sx + 0.4, 1.9, 2.1], draw: () => drawPerson(sx, 1.5, scopeHand) })

  // 2. Robots add the components, then the client.
  const stations = [
    { stop: STOP.components, item: "component", load: (x: number, y: number, z: number) => COMPONENTS.forEach((at) => componentCube(x, y, z, at)) },
    { stop: STOP.clients, item: "client", load: clientCan },
  ] as const
  for (const { stop, item, load } of stations) {
    const [x] = stopAt(stop)
    things.push(
      { bounds: [x - 1.3, 0.08, 0, x + 0.9, 0.82, 2.8], draw: () => drawShelf(x - 0.2, item) },
      { bounds: [x + 0.8, 1.1, 0, x + 1.7, 1.9, 1.3], draw: () => drawRobot(x + 1.25, t > 0.4 && t < 0.43) },
      { bounds: [x - 0.8, 0.85, 1.31, x + 1.7, 3.7, 3.6], draw: () => drawArm(stop, t, load) },
    )
  }
  things.push(...scanner(t))

  // 3. A person stamps the finished graph.
  const [rx, ry] = stopAt(STOP.review)
  const stamp = keyframed(t, [
    [0, rx + 0.5, ry - 1.1, 1.5],
    [0.55, rx + 0.5, ry - 1.1, 1.7],
    [0.64, rx + 0.1, ry - 0.3, 2.2],
    [0.74, rx, ry - 0.1, 1.5],
    [0.8, rx, ry - 0.1, 1.5],
    [0.9, rx + 0.5, ry - 1.1, 1.7],
    [1, rx + 0.5, ry - 1.1, 1.5],
  ])
  const [px, py, pz] = stamp
  things.push(
    { bounds: [rx - 0.4, ry - 1.9, 0, rx + 0.4, ry - 1.05, 2.1], draw: () => drawPerson(rx, ry - 1.5, stamp) },
    {
      bounds: [rx - 0.3, ry - 0.9, 1.31, rx + 0.7, ry + 0.3, 2.3],
      draw: () => box(px - 0.18, py - 0.18, pz - 0.3, px + 0.18, py + 0.18, pz - 0.12, approved, 1.1),
    },
  )

  // A loaded truck leaves for main while the next one pulls in.
  const [dock] = stopAt(STOP.truck)
  const sinceLoaded = t < 0.3 ? t + 1 : t
  const leaving = clamp((sinceLoaded - 0.58) / 0.6)
  if (sinceLoaded >= 0.5 && leaving < 1) things.push(...truck(dock + leaving ** 2 * 10, true))
  if (t < 0.5 || t >= 0.7) {
    const arriving = clamp((t < 0.5 ? t + 0.3 : t - 0.7) / 0.65)
    things.push(...truck(mix(-2.2, dock, 1 - (1 - arriving) ** 2), false))
  }

  drawInOrder(things)
  label([sx, 1.5, 3.15], "1", "Human: define scope", "Scope")
  label([8.6, 0, 5.75], "2", "AI: build the workflow", "AI builds")
  label([rx + 0.9, 9.3, 0.1], "3", "Human: review", "Review")
}

// ---------- Running it. ----------

/** Draws the factory on a canvas and keeps it sized. It only animates while playing and in view. */
export function mountFactory(canvas: HTMLCanvasElement) {
  const still = document.createElement("canvas")
  let elapsed = PERIOD * 0.62
  let last = 0
  let request = 0
  let playing = false
  let inView = true

  const prepare = (target: HTMLCanvasElement) => {
    ctx = target.getContext("2d")!
    const ratio = canvas.width / WIDTH
    ctx.setTransform(1, 0, 0, 1, 0, 0)
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    if (target === canvas) ctx.drawImage(still, 0, 0)
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
    ctx.lineJoin = ctx.lineCap = "round"
  }
  const draw = () => {
    if (!canvas.clientWidth) return
    prepare(canvas)
    drawMoving(elapsed)
  }
  const tick = (now: number) => {
    elapsed += Math.min(50, now - last)
    last = now
    draw()
    request = requestAnimationFrame(tick)
  }
  const update = () => {
    cancelAnimationFrame(request)
    if (!playing || !inView) return
    last = performance.now()
    request = requestAnimationFrame(tick)
  }
  const resize = () => {
    const width = canvas.clientWidth
    if (!width) return
    const density = Math.min(2, window.devicePixelRatio || 1)
    scale = width / WIDTH
    canvas.width = still.width = Math.round(width * density)
    canvas.height = still.height = Math.round((width * density * HEIGHT) / WIDTH)
    prepare(still)
    drawStill()
    draw()
  }

  const sizes = new ResizeObserver(resize)
  sizes.observe(canvas)
  const views = new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting
    update()
  })
  views.observe(canvas)
  // The lettering is redrawn once its font has loaded.
  void document.fonts.load(font(16)).then(resize)

  return {
    setPlaying(next: boolean) {
      playing = next
      update()
    },
    destroy() {
      cancelAnimationFrame(request)
      sizes.disconnect()
      views.disconnect()
    },
  }
}
