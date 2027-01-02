// Onda dei consumi nell'hero: quando supera la soglia diventa rossa e, dopo
// una breve attesa, un carico si spegne e la riporta sotto. Dati simulati.

const THRESHOLD = 3300
const MAX_POWER = 4400
const STEP = 4 // pixel tra due campioni
const SPEED = 45 // pixel al secondo
const SHED_AFTER = 26 // campioni oltre la soglia prima dello sgancio
const COLOR_OK = '#00e5ff'
const COLOR_OVER = '#ff3d71'

/** Restituisce una funzione che genera il campione di potenza successivo. */
function createHouse() {
  let loads = []
  let level = 700
  let overFor = 0
  let untilNext = 30

  return () => {
    if (--untilNext <= 0) {
      loads.push({ power: 700 + Math.random() * 1100, left: 90 + Math.random() * 130 })
      untilNext = 35 + Math.random() * 45
    }
    loads = loads.filter(load => --load.left > 0)

    const target = 550 + loads.reduce((sum, load) => sum + load.power, 0)
    overFor = target > THRESHOLD ? overFor + 1 : 0
    if (overFor > SHED_AFTER) {
      loads.sort((a, b) => b.power - a.power).shift()
      overFor = 0
    }

    level += (Math.min(target, MAX_POWER - 200) - level) * 0.45
    return level + (Math.random() - 0.5) * 50
  }
}

/** Disegna l'onda nel canvas. Con `still` mostra un solo fotogramma fermo. */
export function startPowerWave(canvas, still) {
  const ctx = canvas.getContext('2d')
  const nextSample = createHouse()
  let samples = []
  let width = 0
  let height = 0
  let offset = 0
  let last = 0
  let frame = 0

  const toY = power => height - (power / MAX_POWER) * height

  function resize() {
    const ratio = Math.min(window.devicePixelRatio || 1, 2)
    width = canvas.clientWidth
    height = canvas.clientHeight
    canvas.width = width * ratio
    canvas.height = height * ratio
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0)

    const needed = Math.ceil(width / STEP) + 3
    while (samples.length < needed) samples.push(nextSample())
    samples = samples.slice(-needed)
    draw()
  }

  function draw() {
    ctx.clearRect(0, 0, width, height)
    const limit = toY(THRESHOLD)

    // Il colore cambia esattamente all'altezza della soglia
    const stroke = ctx.createLinearGradient(0, 0, 0, height)
    stroke.addColorStop(0, COLOR_OVER)
    stroke.addColorStop(limit / height, COLOR_OVER)
    stroke.addColorStop(limit / height, COLOR_OK)
    stroke.addColorStop(1, COLOR_OK)

    ctx.beginPath()
    samples.forEach((power, i) => ctx.lineTo(i * STEP - offset, toY(power)))
    ctx.strokeStyle = stroke
    ctx.lineWidth = 2
    ctx.lineJoin = 'round'
    ctx.stroke()

    ctx.lineTo(samples.length * STEP, height)
    ctx.lineTo(-STEP, height)
    ctx.fillStyle = stroke
    ctx.globalAlpha = 0.1
    ctx.fill()
    ctx.globalAlpha = 1

    ctx.beginPath()
    ctx.setLineDash([6, 8])
    ctx.moveTo(0, limit)
    ctx.lineTo(width, limit)
    ctx.strokeStyle = COLOR_OVER
    ctx.lineWidth = 1
    ctx.stroke()
    ctx.setLineDash([])
  }

  function tick(now) {
    offset += Math.min(now - last, 100) / 1000 * SPEED
    last = now
    while (offset >= STEP) {
      offset -= STEP
      samples.shift()
      samples.push(nextSample())
    }
    draw()
    frame = requestAnimationFrame(tick)
  }

  new ResizeObserver(resize).observe(canvas)
  if (still) return

  // Fuori dallo schermo l'animazione si ferma
  new IntersectionObserver(([entry]) => {
    cancelAnimationFrame(frame)
    if (entry.isIntersecting) {
      last = performance.now()
      frame = requestAnimationFrame(tick)
    }
  }).observe(canvas)
}
