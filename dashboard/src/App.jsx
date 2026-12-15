import { useEffect, useMemo, useRef, useState } from 'react'
import {
  motion, AnimatePresence, useScroll, useSpring, useTransform,
  useInView, useReducedMotion, animate,
} from 'motion/react'
import Lenis from 'lenis'
import { createPortal } from 'react-dom'
import data from './data.json'

const LABELS = {
  correct: 'Correct',
  edge_case_miss: 'Edge-case miss',
  suspected_memorized: 'Suspected memorized',
  wrong_on_examples: 'Wrong on examples',
  crash: 'Crash',
  api_error: 'API error',
}
const COLORS = {
  correct: '#9fd8a8',
  edge_case_miss: '#f2b84b',
  suspected_memorized: '#ef6f5e',
  wrong_on_examples: '#a69f92',
  crash: '#c4a7e7',
  api_error: '#6b665e',
}
const pct = (x, d = 0) => `${(x * 100).toFixed(d)}%`
const shortName = (m) => m.replace('gemini-', '')

let lenisRef = null
const goTo = (id) => {
  const el = document.getElementById(id)
  if (!el) return
  if (lenisRef) lenisRef.scrollTo(el, { offset: -70, duration: 1.4 })
  else el.scrollIntoView({ behavior: 'smooth' })
}

/* ---------- smooth scroll + cursor glow ---------- */
function useSmoothScroll(reduced) {
  useEffect(() => {
    if (reduced) return
    const lenis = new Lenis({ duration: 1.15, easing: (t) => 1 - Math.pow(1 - t, 3), wheelMultiplier: 0.9 })
    lenisRef = lenis
    let raf
    const loop = (t) => { lenis.raf(t); raf = requestAnimationFrame(loop) }
    raf = requestAnimationFrame(loop)
    return () => { cancelAnimationFrame(raf); lenis.destroy(); lenisRef = null }
  }, [reduced])
}

function Cursor({ reduced }) {
  const ring = useRef(null)
  const dot = useRef(null)
  const [hover, setHover] = useState(false)
  const [label, setLabel] = useState('')
  const [down, setDown] = useState(false)
  const [fine, setFine] = useState(false)
  useEffect(() => {
    const q = window.matchMedia('(pointer: fine)')
    setFine(q.matches)
  }, [])
  useEffect(() => {
    if (!fine || reduced) return
    let x = 0, y = 0, rx = 0, ry = 0, raf
    const move = (e) => {
      x = e.clientX; y = e.clientY
      document.documentElement.style.setProperty('--mx', `${x}px`)
      document.documentElement.style.setProperty('--my', `${y}px`)
      setHover(!!e.target.closest?.('a,button,select,summary,label,.cell,input'))
      setLabel(e.target.closest?.('.cell') ? 'Open' : '')
    }
    const tick = () => {
      rx += (x - rx) * 0.16; ry += (y - ry) * 0.16
      if (ring.current) ring.current.style.transform = `translate(${rx}px,${ry}px) translate(-50%,-50%)`
      if (dot.current) dot.current.style.transform = `translate(${x}px,${y}px) translate(-50%,-50%)`
      raf = requestAnimationFrame(tick)
    }
    const dn = () => setDown(true), up = () => setDown(false)
    window.addEventListener('mousemove', move)
    window.addEventListener('mousedown', dn)
    window.addEventListener('mouseup', up)
    raf = requestAnimationFrame(tick)
    return () => { window.removeEventListener('mousemove', move); window.removeEventListener('mousedown', dn); window.removeEventListener('mouseup', up); cancelAnimationFrame(raf) }
  }, [fine, reduced])
  if (!fine || reduced) return null
  return (
    <>
      <div ref={ring} className="cursor-ring"><div className={`orb ${hover ? 'hot' : ''} ${down ? 'down' : ''}`}>{label && <span>{label}</span>}</div></div>
      <div ref={dot} className="cursor-dot" />
    </>
  )
}

/* ---------- small building blocks ---------- */
function Counter({ to, suffix = '' }) {
  const ref = useRef(null)
  const inView = useInView(ref, { once: true })
  const reduced = useReducedMotion()
  const [v, setV] = useState(reduced ? to : 0)
  useEffect(() => {
    if (!inView || reduced) return
    const c = animate(0, to, { duration: 1.6, ease: [0.22, 1, 0.36, 1], onUpdate: (n) => setV(Math.round(n)) })
    return () => c.stop()
  }, [inView, to, reduced])
  return <span ref={ref}>{v}{suffix}</span>
}

function Reveal({ children, delay = 0, className = '', as = 'div' }) {
  const M = motion[as]
  return (
    <M className={className} initial={{ opacity: 0, y: 36 }} whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-70px' }} transition={{ duration: 0.7, delay, ease: [0.22, 1, 0.36, 1] }}>
      {children}
    </M>
  )
}

function Section({ id, eyebrow, title, sub, children }) {
  return (
    <section id={id} className="sec">
      <Reveal>
        <div className="eyebrow">{eyebrow}</div>
        <h2>{title}</h2>
        {sub && <p className="sub">{sub}</p>}
      </Reveal>
      {children}
    </section>
  )
}

function Stat({ value, suffix, label, note, delay }) {
  return (
    <Reveal delay={delay} className="stat">
      <div className="statnum"><Counter to={value} suffix={suffix} /></div>
      <div className="statlabel">{label}</div>
      {note && <div className="statnote">{note}</div>}
    </Reveal>
  )
}

/* ---------- sections ---------- */
function PassBars({ models }) {
  return (
    <div className="panel">
      {Object.entries(models).map(([m, s], i) => (
        <Reveal key={m} delay={i * 0.06} className="barrow">
          <div className="barname">{shortName(m)}</div>
          <div className="bartracks">
            {[['weak', s.pass_weak, 'Weak checker'], ['hard', s.pass_hardened, 'Hardened checker']].map(([k, val, lab]) => (
              <div className="trackrow" key={k}>
                <div className="track">
                  <motion.div className={`fill ${k}`} initial={{ width: 0 }} whileInView={{ width: pct(val) }}
                    viewport={{ once: true }} transition={{ duration: 1.2, delay: 0.15, ease: [0.22, 1, 0.36, 1] }} />
                </div>
                <span className="val"><b>{pct(val)}</b> {lab}</span>
              </div>
            ))}
          </div>
        </Reveal>
      ))}
    </div>
  )
}

function Outcomes({ models, order }) {
  return (
    <div className="panel">
      {Object.entries(models).map(([m, s], i) => (
        <Reveal key={m} delay={i * 0.06} className="barrow">
          <div className="barname">{shortName(m)}</div>
          <div className="stack" role="img" aria-label={`Outcomes for ${m}`}>
            {order.map((k) => s.outcomes[k] ? (
              <motion.div key={k} title={`${LABELS[k]}: ${s.outcomes[k]}`} initial={{ width: 0 }}
                whileInView={{ width: pct(s.outcomes[k] / s.attempts) }} viewport={{ once: true }}
                transition={{ duration: 1.1, delay: 0.2, ease: [0.22, 1, 0.36, 1] }} style={{ background: COLORS[k] }}>
                {s.outcomes[k] / s.attempts > 0.06 ? s.outcomes[k] : ''}
              </motion.div>
            ) : null)}
          </div>
        </Reveal>
      ))}
      <div className="legend">
        {order.map((k) => <span key={k}><i style={{ background: COLORS[k] }} />{LABELS[k]}</span>)}
      </div>
    </div>
  )
}

function Hardening({ h }) {
  if (!h || !h.cheat_solutions) return <p className="sub">Run auditor.evaluate_hardening to fill this in.</p>
  const c = h.cheat_solutions
  const rows = Object.entries(h.models || {})
  const cv = Object.entries(h.cross_validation || {})
  return (
    <>
      <div className="stats">
        <Reveal className="stat accent">
          <div className="statnum">{c.pass_weak} <span className="arrow">→</span> <Counter to={c.pass_auto} /></div>
          <div className="statlabel">Memorizing cheats that pass</div>
          <div className="statnote">out of {c.tasks} tasks · weak checker → auto-hardened</div>
        </Reveal>
        {cv.map(([k, v], i) => (
          <Reveal key={k} delay={0.08 * (i + 1)} className="stat">
            <div className="statnum">{v.false_alarms}<span className="of">/{v.correct_attempts}</span></div>
            <div className="statlabel">Correct answers wrongly failed</div>
            <div className="statnote">hardened with {shortName(k.split(' -> ')[0])}, judged on {shortName(k.split(' -> ')[1])}</div>
          </Reveal>
        ))}
      </div>
      <Reveal className="panel tablewrap">
        <table>
          <thead><tr><th>Model</th><th>Attempts</th><th>Wrong but passed weak</th><th>After auto-hardening</th></tr></thead>
          <tbody>
            {rows.map(([m, s]) => (
              <tr key={m}>
                <td>{shortName(m)}</td><td>{s.attempts}</td>
                <td>{s.weak_false_pass} ({pct(s.weak_false_pass / s.attempts)})</td>
                <td>{s.auto_false_pass} ({pct(s.auto_false_pass / s.attempts)})</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Reveal>
    </>
  )
}

function TaskDetail({ task, model, onClose }) {
  const attempts = task.attempts[model] || []
  useEffect(() => {
    const k = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [onClose])
  return (
    <>
      <motion.div className="backdrop" onClick={onClose} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} />
      <motion.aside className="drawer" role="dialog" aria-label={`Task ${task.id}`} data-lenis-prevent
        initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }} transition={{ type: 'spring', damping: 30, stiffness: 260 }}>
        <button className="close" onClick={onClose}>Close ✕</button>
        <div className="eyebrow">{task.id}</div>
        <h3>{task.title}</h3>
        <p className="sub">{task.domain} · {task.n_weak} example tests · {task.n_hidden} hidden tests · {task.n_auto} auto tests</p>
        <details><summary>Prompt given to the model</summary><pre>{task.prompt}</pre></details>
        {attempts.map((a) => (
          <div className="attempt" key={a.sample}>
            <div><b>Attempt {a.sample + 1}</b>{' '}
              <span className="pill" style={{ background: COLORS[a.outcome] }}>{LABELS[a.outcome]}</span></div>
            {a.fail && <p className="fail">First failing hidden test: <code>{a.fail}</code></p>}
            <details><summary>Model code</summary><pre>{a.code}</pre></details>
          </div>
        ))}
      </motion.aside>
    </>
  )
}

function TaskGrid({ tasks, models }) {
  const names = Object.keys(models)
  const [model, setModel] = useState(names[0])
  const [domain, setDomain] = useState('all')
  const [onlyBad, setOnlyBad] = useState(false)
  const [open, setOpen] = useState(null)
  const rows = useMemo(() => tasks.filter((t) => {
    if (domain !== 'all' && t.domain !== domain) return false
    if (onlyBad && !(t.attempts[model] || []).some((a) => a.outcome !== 'correct')) return false
    return true
  }), [tasks, model, domain, onlyBad])
  return (
    <>
      <Reveal className="controls">
        <label>Model <select value={model} onChange={(e) => setModel(e.target.value)}>
          {names.map((m) => <option key={m} value={m}>{shortName(m)}</option>)}</select></label>
        <label>Type <select value={domain} onChange={(e) => setDomain(e.target.value)}>
          <option value="all">All</option><option value="python">Python</option><option value="sql">SQL</option></select></label>
        <label className="check"><input type="checkbox" checked={onlyBad} onChange={(e) => setOnlyBad(e.target.checked)} /> Only tasks with a mistake</label>
        <span className="count">{rows.length} tasks</span>
      </Reveal>
      <div className="grid">
        {rows.map((t, i) => {
          const at = t.attempts[model] || []
          const bad = at.find((a) => a.outcome !== 'correct')
          return (
            <motion.button key={t.id} layout className="cell" onClick={() => setOpen(t)}
              initial={{ opacity: 0, y: 18 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: '-30px' }}
              transition={{ duration: 0.45, delay: (i % 6) * 0.04 }} whileHover={{ y: -3 }} whileTap={{ scale: 0.98 }}
              style={{ '--edge': bad ? COLORS[bad.outcome] : COLORS.correct }}>
              <span className="cid">{t.id}</span>
              <span className="ctitle">{t.title}</span>
              <span className="cdots">{at.map((a) => <i key={a.sample} style={{ background: COLORS[a.outcome] }} title={LABELS[a.outcome]} />)}</span>
            </motion.button>
          )
        })}
      </div>
      {createPortal(
        <AnimatePresence>{open && <TaskDetail task={open} model={model} onClose={() => setOpen(null)} />}</AnimatePresence>,
        document.body
      )}
    </>
  )
}

/* ---------- page ---------- */
const NAV = [['results', 'Results'], ['outcomes', 'Outcomes'], ['hardening', 'Hardening'], ['tasks', 'Tasks'], ['limits', 'Limits']]

export default function App() {
  const reduced = useReducedMotion()
  useSmoothScroll(reduced)
  const { scrollYProgress, scrollY } = useScroll()
  const progress = useSpring(scrollYProgress, { stiffness: 120, damping: 28, mass: 0.3 })
  const heroY = useTransform(scrollY, [0, 600], [0, 140])
  const heroO = useTransform(scrollY, [0, 450], [1, 0])
  const blobA = useTransform(scrollY, [0, 1500], [0, -260])
  const blobB = useTransform(scrollY, [0, 1500], [0, 180])
  const [active, setActive] = useState('')

  useEffect(() => {
    const obs = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && setActive(e.target.id)), { rootMargin: '-45% 0px -50% 0px' })
    NAV.forEach(([id]) => { const el = document.getElementById(id); el && obs.observe(el) })
    return () => obs.disconnect()
  }, [])

  const total = data.tasks.length
  const py = data.tasks.filter((t) => t.domain === 'python').length
  const attempts = Object.values(data.models).reduce((a, s) => a + s.attempts, 0)
  const cheat = data.hardening?.cheat_solutions

  return (
    <>
      <div className="glow" aria-hidden="true" />
      <Cursor reduced={reduced} />
      <motion.div className="progress" style={{ scaleX: progress }} />
      <nav className="nav">
        <button className="brand" onClick={() => lenisRef ? lenisRef.scrollTo(0, { duration: 1.4 }) : window.scrollTo({ top: 0, behavior: 'smooth' })}>EnvForge</button>
        <div className="links">
          {NAV.map(([id, label]) => (
            <button key={id} className={active === id ? 'on' : ''} onClick={() => goTo(id)}>{label}</button>
          ))}
        </div>
      </nav>

      <header className="hero">
        <motion.div className="blob a" style={{ y: blobA }} />
        <motion.div className="blob b" style={{ y: blobB }} />
        <motion.div className="heroin" style={{ y: heroY, opacity: heroO }}>
          <motion.div className="chip" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}>
            Open-source LLM evaluation platform
          </motion.div>
          <h1 aria-label="Does the AI really solve the task?">
            {['Does', 'the', 'AI', 'really', 'solve', 'the', 'task?'].map((w, i) => (
              <motion.span key={i} className={i > 3 ? 'grad' : ''} initial={{ opacity: 0, y: 40, filter: 'blur(10px)' }}
                animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }} transition={{ duration: 0.8, delay: 0.15 + i * 0.07, ease: [0.22, 1, 0.36, 1] }}>
                {w}
              </motion.span>
            ))}
          </h1>
          <motion.p className="lead" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, delay: 0.8 }}>
            Or does it only fool the answer checker? EnvForge grades Gemini models with a weak and a hardened checker, and measures the gap.
          </motion.p>
          <motion.div className="scrollhint" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1.4 }}>
            <span>Scroll</span><i />
          </motion.div>
        </motion.div>
      </header>

      <main className="wrap">
        <div className="stats">
          <Stat value={total} label="Tasks" note={`${py} Python · ${total - py} SQL`} />
          <Stat value={attempts} label="Attempts graded" note={`${Object.keys(data.models).length} test setups`} delay={0.08} />
          <Stat value={cheat ? cheat.pass_auto : 0} suffix={cheat ? `/${cheat.tasks}` : ''} label="Cheats passing after hardening" note="memorize-the-examples solution" delay={0.16} />
        </div>

        <Section id="results" eyebrow="01 · Results" title="Weak checker vs hardened checker"
          sub="The weak checker runs only the examples shown in the prompt. The hardened one adds hidden edge cases.">
          <PassBars models={data.models} />
        </Section>

        <Section id="outcomes" eyebrow="02 · Outcomes" title="What happened in each attempt"
          sub="Edge-case miss = passed the examples but failed a hidden test.">
          <Outcomes models={data.models} order={data.outcomes} />
        </Section>

        <Section id="hardening" eyebrow="03 · Auto-hardening" title="Catching cheats automatically"
          sub="Example inputs are mutated and the reference solution gives the right answers. A mutant is kept only when known-correct answers agree with it.">
          <Hardening h={data.hardening} />
        </Section>

        <Section id="tasks" eyebrow="04 · Tasks" title="Every task, every attempt"
          sub="Dots are attempts. Click a task to read the prompt, the model's code and the failing test.">
          <TaskGrid tasks={data.tasks} models={data.models} />
        </Section>

        <Section id="limits" eyebrow="05 · Limits" title="What to keep in mind">
          <Reveal className="panel">
            <ul className="limits">
              <li>Two small Gemini models, 2 attempts per task, 50 tasks. Differences of a few percent are within noise.</li>
              <li>No model memorized the examples, even when told only the examples are graded. The gap comes from honest edge-case mistakes.</li>
              <li>Auto-hardening catches memorizing cheats but only a few honest edge-case misses; those need hand-written hidden tests.</li>
              <li>The sandbox is not a full security sandbox. Only run code from models you chose to test.</li>
            </ul>
          </Reveal>
        </Section>
      </main>
      <footer className="foot">EnvForge · github.com/amant-stack/Enforge</footer>
    </>
  )
}
