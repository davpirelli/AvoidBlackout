import './scss/main.scss'
import { startPowerWave } from './power-wave.js'

// Preferenza di sistema: animazioni ridotte
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches

// ─── Cursor Glow ─────────────────────────────────────────
const cursorGlow = document.getElementById('cursorGlow')
let mouseX = 0, mouseY = 0

document.addEventListener('mousemove', (e) => {
  mouseX = e.clientX
  mouseY = e.clientY
})

function updateCursor() {
  cursorGlow.style.transform = `translate(${mouseX - 300}px, ${mouseY - 300}px)`
  requestAnimationFrame(updateCursor)
}
requestAnimationFrame(updateCursor)

// ─── Navigation scroll state ────────────────────────────
const nav = document.getElementById('nav')

window.addEventListener('scroll', () => {
  nav.classList.toggle('scrolled', window.scrollY > 50)
}, { passive: true })

// ─── Scroll Reveal ──────────────────────────────────────
const revealElements = document.querySelectorAll('[data-reveal]')

const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      const delay = entry.target.dataset.revealDelay || 0
      setTimeout(() => {
        entry.target.classList.add('revealed')
      }, parseInt(delay))
      revealObserver.unobserve(entry.target)
    }
  })
}, { threshold: 0.15, rootMargin: '0px 0px -40px 0px' })

revealElements.forEach(el => revealObserver.observe(el))

// ─── Luce e inclinazione delle card ─────────────────────
document.querySelectorAll('[data-tilt]').forEach(card => {
  card.addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return
    const rect = card.getBoundingClientRect()
    const x = (e.clientX - rect.left) / rect.width
    const y = (e.clientY - rect.top) / rect.height
    card.style.setProperty('--mx', `${x * 100}%`)
    card.style.setProperty('--my', `${y * 100}%`)
    if (reducedMotion) return

    card.style.transform = `
      perspective(800px)
      rotateX(${(0.5 - y) * 8}deg)
      rotateY(${(x - 0.5) * 8}deg)
      translateY(-4px)
    `
  })

  card.addEventListener('pointerleave', () => {
    card.style.transform = ''
  })
})

// ─── Screenshot ingranditi ──────────────────────────────
const lightbox = document.getElementById('lightbox')

document.querySelectorAll('.feature-card__media').forEach(link => {
  link.addEventListener('click', (e) => {
    // Ctrl, Cmd e Maiusc mantengono l'apertura in una nuova scheda
    if (e.ctrlKey || e.metaKey || e.shiftKey) return
    e.preventDefault()
    const preview = link.querySelector('img')
    const image = lightbox.querySelector('img')
    image.src = preview.src
    image.alt = preview.alt
    lightbox.showModal()
  })
})

// Un clic in qualsiasi punto chiude; Esc è gestito dal browser
lightbox.addEventListener('click', () => lightbox.close())

// ─── Onda dei consumi ───────────────────────────────────
startPowerWave(document.getElementById('heroWave'), reducedMotion)

// ─── Hero Particles ─────────────────────────────────────
function createParticles() {
  const container = document.getElementById('heroParticles')
  if (!container || reducedMotion) return

  const count = window.innerWidth < 768 ? 20 : 40

  for (let i = 0; i < count; i++) {
    const particle = document.createElement('div')
    const size = Math.random() * 3 + 1
    const duration = Math.random() * 15 + 10
    const delay = Math.random() * 10

    Object.assign(particle.style, {
      position: 'absolute',
      width: `${size}px`,
      height: `${size}px`,
      borderRadius: '50%',
      background: Math.random() > 0.5 ? '#00e5ff' : '#ff3d71',
      opacity: (Math.random() * 0.3 + 0.1).toString(),
      left: `${Math.random() * 100}%`,
      top: `${Math.random() * 100}%`,
      animation: `float ${duration}s ${delay}s ease-in-out infinite`,
      pointerEvents: 'none'
    })

    container.appendChild(particle)
  }

  // Inject floating keyframe
  if (!document.getElementById('particleStyles')) {
    const style = document.createElement('style')
    style.id = 'particleStyles'
    style.textContent = `
      @keyframes float {
        0%, 100% { transform: translate(0, 0) scale(1); opacity: 0.15; }
        25% { transform: translate(${rand()}px, ${rand()}px) scale(1.2); opacity: 0.3; }
        50% { transform: translate(${rand()}px, ${rand()}px) scale(0.8); opacity: 0.1; }
        75% { transform: translate(${rand()}px, ${rand()}px) scale(1.1); opacity: 0.25; }
      }
    `
    document.head.appendChild(style)
  }
}

function rand() {
  return Math.round((Math.random() - 0.5) * 80)
}

createParticles()

// ─── Floating Counter ────────────────────────────────────
const floatingCounter = document.getElementById('floatingCounter')
const floatingValue = document.getElementById('floatingValue')

// Mostra/nascondi il floating counter in base alla visibilita della sezione power
function updateFloatingCounter(power, maxPower) {
  if (!floatingCounter || !floatingValue) return
  floatingValue.textContent = Math.round(power)

  const pct = power / maxPower
  floatingCounter.classList.remove('danger', 'safe')
  if (pct > 0.9) {
    floatingCounter.classList.add('danger')
  } else if (pct < 0.6 && power > 0) {
    floatingCounter.classList.add('safe')
  }
}

// ─── Power Meter Animation (scroll-driven) ──────────────
const meterFill = document.getElementById('meterFill')
const meterValue = document.getElementById('meterValue')
const powerSection = document.getElementById('powerViz')

if (powerSection && meterFill && meterValue) {
  const maxPower = 3300
  const statusAlert = document.getElementById('statusAlert')
  const statusOk = document.getElementById('statusOk')
  const badges = document.querySelectorAll('.power-viz__badge')

  // Mostra il floating counter quando la sezione power e visibile
  const floatingObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (floatingCounter) {
        floatingCounter.classList.toggle('visible', entry.isIntersecting)
      }
    })
  }, { threshold: 0.1 })

  floatingObserver.observe(powerSection)

  const meterObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        animateMeter()
        meterObserver.unobserve(entry.target)
      }
    })
  }, { threshold: 0.3 })

  meterObserver.observe(powerSection)

  // Gestione visibilita badge e stati
  function showAlert() {
    statusAlert.classList.add('visible')
    statusOk.classList.remove('visible')
  }

  function hideAlert() {
    statusAlert.classList.remove('visible')
  }

  function showOk() {
    statusOk.classList.add('visible')
  }

  function shedDevice(index) {
    if (badges[index]) {
      badges[index].classList.add('shed')
      badges[index].classList.remove('restored')
    }
  }

  function restoreDevices() {
    badges.forEach(b => {
      b.classList.remove('shed')
      b.classList.add('restored')
    })
  }

  function resetBadges() {
    badges.forEach(b => {
      b.classList.remove('shed', 'restored')
    })
    statusAlert.classList.remove('visible')
    statusOk.classList.remove('visible')
  }

  // Watt di ogni dispositivo: Phon 600W, Forno 1200W
  // 3900 - 600 = 3300 (sulla soglia) - 1200 = 2100 (sotto soglia: basta così)
  const deviceWatts = [600, 1200]

  // Aggiorna barra e floating counter dato un valore di potenza
  function updateMeter(power) {
    const pct = Math.max(0, Math.min(100, (power / maxPower) * 100))
    meterFill.style.width = `${pct}%`
    meterValue.textContent = Math.round(power)
    updateFloatingCounter(power, maxPower)

    if (pct > 90) {
      meterFill.style.boxShadow = '0 0 30px rgba(255, 61, 113, 0.6)'
    } else if (pct > 70) {
      meterFill.style.boxShadow = '0 0 20px rgba(255, 170, 0, 0.4)'
    } else {
      meterFill.style.boxShadow = '0 0 20px rgba(0, 230, 118, 0.3)'
    }
  }

  // Animazione smooth della discesa dei W quando un dispositivo viene spento
  function animatePowerDrop(fromPower, dropAmount, duration, callback) {
    const targetPower = fromPower - dropAmount
    const startTime = performance.now()

    function step(now) {
      const elapsed = now - startTime
      const progress = Math.min(1, elapsed / duration)
      const eased = 1 - Math.pow(1 - progress, 3)
      const currentPower = fromPower - (dropAmount * eased)
      updateMeter(currentPower)

      if (progress < 1) {
        requestAnimationFrame(step)
      } else {
        if (callback) callback(targetPower)
      }
    }

    requestAnimationFrame(step)
  }

  // Animazione smooth della salita dei W
  function animatePowerRise(fromPower, targetPower, duration, callback) {
    const amount = targetPower - fromPower
    const startTime = performance.now()

    function step(now) {
      const elapsed = now - startTime
      const progress = Math.min(1, elapsed / duration)
      const eased = 1 - Math.pow(1 - progress, 3)
      const currentPower = fromPower + (amount * eased)
      updateMeter(currentPower)

      if (progress < 1) {
        requestAnimationFrame(step)
      } else {
        if (callback) callback(targetPower)
      }
    }

    requestAnimationFrame(step)
  }

  function animateMeter() {
    let power = 800

    // Fase 1: parte da 800W, sale a step
    updateMeter(power)

    function runCycle() {
      // 800 -> 2900 (salita graduale, ~2s)
      animatePowerRise(800, 2900, 2000, () => {
        power = 2900

        // Pausa a 2900
        setTimeout(() => {
          // 2900 -> 3000 (piccolo step)
          animatePowerRise(2900, 3000, 400, () => {
            power = 3000

            // Pausa a 3000
            setTimeout(() => {
              // 3000 -> 3900 (supera soglia 3300!)
              animatePowerRise(3000, 3900, 800, () => {
                power = 3900

                // DANGER! Alert
                showAlert()

                // Pausa di tensione prima dello shedding
                setTimeout(() => {
                  // Spegni Phon: 3900 - 600 = 3300W
                  shedDevice(0)
                  animatePowerDrop(power, deviceWatts[0], 600, (p1) => {
                    power = p1 // 3300

                    setTimeout(() => {
                      // Spegni Forno: 3300 - 1200 = 2100W
                      shedDevice(1)
                      animatePowerDrop(power, deviceWatts[1], 700, (p2) => {
                        power = p2 // 2100

                        // Sotto soglia, stabile
                        setTimeout(() => {
                          hideAlert()
                          restoreDevices()

                          setTimeout(() => {
                            showOk()

                            // Reset e ricomincia il loop
                            setTimeout(() => {
                              resetBadges()
                              power = 800
                              updateMeter(800)
                              setTimeout(runCycle, 1500)
                            }, 3500)
                          }, 800)
                        }, 1000)
                      })
                    }, 800)
                  })
                }, 2000)
              })
            }, 600)
          })
        }, 500)
      })
    }

    runCycle()
  }
}

// ─── Timeline Line Animation ────────────────────────────
const timelineLine = document.getElementById('timelineLine')

if (timelineLine) {
  window.addEventListener('scroll', () => {
    const rect = timelineLine.parentElement.getBoundingClientRect()
    const windowH = window.innerHeight
    const progress = Math.max(0, Math.min(1,
      (windowH - rect.top) / (rect.height + windowH * 0.5)
    ))
    const afterEl = timelineLine.querySelector('::after') // can't access pseudo, use style
    timelineLine.style.setProperty('--line-progress', `${progress * 100}%`)
  }, { passive: true })

  // Use CSS custom property for the line
  const lineStyle = document.createElement('style')
  lineStyle.textContent = `
    .timeline__line::after {
      height: var(--line-progress, 0%) !important;
    }
  `
  document.head.appendChild(lineStyle)
}

// ─── Parallax on scroll ─────────────────────────────────
const heroContent = document.querySelector('.hero__content')
const scrollIndicator = document.getElementById('scrollIndicator')

window.addEventListener('scroll', () => {
  const scrollY = window.scrollY
  const vh = window.innerHeight

  // Parallax hero content
  if (heroContent && scrollY < vh) {
    const progress = scrollY / vh
    heroContent.style.transform = `translateY(${scrollY * 0.3}px)`
    heroContent.style.opacity = 1 - progress * 1.2
  }

  // Fade scroll indicator
  if (scrollIndicator) {
    scrollIndicator.style.opacity = Math.max(0, 0.4 - (scrollY / vh) * 2)
  }
}, { passive: true })

// ─── Smooth anchor scrolling ────────────────────────────
document.querySelectorAll('a[href^="#"]').forEach(link => {
  link.addEventListener('click', (e) => {
    const target = document.querySelector(link.getAttribute('href'))
    if (target) {
      e.preventDefault()
      target.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' })
    }
  })
})
