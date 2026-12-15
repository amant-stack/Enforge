import { useMemo, useState } from 'react'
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
  correct: '#2e8b57',
  edge_case_miss: '#e0a030',
  suspected_memorized: '#c0392b',
  wrong_on_examples: '#7f8c8d',
  crash: '#34495e',
  api_error: '#bdc3c7',
}
const pct = (x, d = 0) => `${(x * 100).toFixed(d)}%`
const shortName = (m) => m.replace('gemini-', '')

function Card({ big, label, note }) {
  return (
    <div className="card">
      <div className="big">{big}</div>
      <div className="label">{label}</div>
      {note && <div className="note">{note}</div>}
    </div>
  )
}

function Section({ title, sub, children }) {
  return (
    <section>
      <h2>{title}</h2>
      {sub && <p className="sub">{sub}</p>}
      {children}
    </section>
  )
}

function PassBars({ models }) {
  return (
    <div className="bars">
      {Object.entries(models).map(([m, s]) => (
        <div className="barrow" key={m}>
          <div className="barname">{shortName(m)}</div>
          <div className="bartracks">
            <div className="trackrow">
              <div className="track"><div className="fill weak" style={{ width: pct(s.pass_weak) }} /></div>
              <span className="val">{pct(s.pass_weak)} weak checker</span>
            </div>
            <div className="trackrow">
              <div className="track"><div className="fill hard" style={{ width: pct(s.pass_hardened) }} /></div>
              <span className="val">{pct(s.pass_hardened)} hardened checker</span>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

function Outcomes({ models, order }) {
  return (
    <div>
      {Object.entries(models).map(([m, s]) => (
        <div className="barrow" key={m}>
          <div className="barname">{shortName(m)}</div>
          <div className="stack" role="img" aria-label={`Outcomes for ${m}`}>
            {order.map((k) =>
              s.outcomes[k] ? (
                <div key={k} title={`${LABELS[k]}: ${s.outcomes[k]}`}
                  style={{ width: pct(s.outcomes[k] / s.attempts), background: COLORS[k] }}>
                  {s.outcomes[k] / s.attempts > 0.06 ? s.outcomes[k] : ''}
                </div>
              ) : null
            )}
          </div>
        </div>
      ))}
      <div className="legend">
        {order.map((k) => (
          <span key={k}><i style={{ background: COLORS[k] }} />{LABELS[k]}</span>
        ))}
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
      <div className="cards">
        <Card big={`${c.pass_weak} → ${c.pass_auto}`} label="Memorizing cheat passing the checker"
          note={`out of ${c.tasks} tasks: weak checker → auto-hardened checker`} />
        {cv.map(([k, v]) => (
          <Card key={k} big={`${v.false_alarms}/${v.correct_attempts}`} label="Correct answers wrongly failed"
            note={`hardened with ${shortName(k.split(' -> ')[0])}, judged on ${shortName(k.split(' -> ')[1])}`} />
        ))}
      </div>
      <table>
        <thead>
          <tr><th>Model</th><th>Attempts</th><th>Wrong but passed weak checker</th><th>After auto-hardening</th></tr>
        </thead>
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
    </>
  )
}

function TaskDetail({ task, model, onClose }) {
  const attempts = task.attempts[model] || []
  return (
    <div className="drawer" role="dialog" aria-label={`Task ${task.id}`}>
      <button className="close" onClick={onClose}>Close</button>
      <h3>{task.id} · {task.title}</h3>
      <p className="sub">
        {task.domain} · {task.n_weak} example tests (weak) · {task.n_hidden} hidden tests · {task.n_auto} auto tests
      </p>
      <details>
        <summary>Prompt given to the model</summary>
        <pre>{task.prompt}</pre>
      </details>
      {attempts.map((a) => (
        <div className="attempt" key={a.sample}>
          <div>
            <b>Attempt {a.sample + 1}</b>{' '}
            <span className="pill" style={{ background: COLORS[a.outcome] }}>{LABELS[a.outcome]}</span>
          </div>
          {a.fail && <p className="fail">First failing hidden test: <code>{a.fail}</code></p>}
          <details><summary>Model code</summary><pre>{a.code}</pre></details>
        </div>
      ))}
    </div>
  )
}

function TaskGrid({ tasks, models, order }) {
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
      <div className="controls">
        <label>Model{' '}
          <select value={model} onChange={(e) => setModel(e.target.value)}>
            {names.map((m) => <option key={m} value={m}>{shortName(m)}</option>)}
          </select>
        </label>
        <label>Type{' '}
          <select value={domain} onChange={(e) => setDomain(e.target.value)}>
            <option value="all">All</option><option value="python">Python</option><option value="sql">SQL</option>
          </select>
        </label>
        <label><input type="checkbox" checked={onlyBad} onChange={(e) => setOnlyBad(e.target.checked)} /> Only tasks with a mistake</label>
        <span className="sub">{rows.length} tasks</span>
      </div>
      <div className="grid">
        {rows.map((t) => {
          const at = t.attempts[model] || []
          const bad = at.find((a) => a.outcome !== 'correct')
          return (
            <button key={t.id} className="cell" onClick={() => setOpen(t)}
              style={{ borderLeftColor: bad ? COLORS[bad.outcome] : COLORS.correct }}>
              <span className="cid">{t.id}</span>
              <span className="ctitle">{t.title}</span>
              <span className="cdots">
                {at.map((a) => <i key={a.sample} style={{ background: COLORS[a.outcome] }} title={LABELS[a.outcome]} />)}
              </span>
            </button>
          )
        })}
      </div>
      {open && <TaskDetail task={open} model={model} onClose={() => setOpen(null)} />}
    </>
  )
}

export default function App() {
  const total = data.tasks.length
  const py = data.tasks.filter((t) => t.domain === 'python').length
  const attempts = Object.values(data.models).reduce((a, s) => a + s.attempts, 0)

  return (
    <div className="wrap">
      <header>
        <h1>EnvForge</h1>
        <p>Does the AI really solve the task, or does it only fool the answer checker?</p>
      </header>

      <div className="cards">
        <Card big={total} label="Tasks" note={`${py} Python, ${total - py} SQL`} />
        <Card big={attempts} label="Model attempts graded" note={`${Object.keys(data.models).length} test setups`} />
        <Card big={data.hardening?.cheat_solutions ? `${data.hardening.cheat_solutions.pass_auto}/${data.hardening.cheat_solutions.tasks}` : '–'}
          label="Cheats still passing after hardening" note="memorize-the-examples solution" />
      </div>

      <Section title="Score with the weak checker vs the hardened checker"
        sub="The weak checker runs only the examples shown in the prompt. The hardened one adds hidden edge cases.">
        <PassBars models={data.models} />
      </Section>

      <Section title="What happened in each attempt" sub="Edge-case miss = passed the examples but failed a hidden test.">
        <Outcomes models={data.models} order={data.outcomes} />
      </Section>

      <Section title="Auto-hardening"
        sub="Example inputs are mutated and the reference solution gives the right answers. A mutant is kept only when known-correct answers agree with it.">
        <Hardening h={data.hardening} />
      </Section>

      <Section title="Every task" sub="Dots are attempts (colors as above). Click a task to read the prompt, the model's code and the failing test.">
        <TaskGrid tasks={data.tasks} models={data.models} order={data.outcomes} />
      </Section>

      <Section title="Limits">
        <ul>
          <li>Two small Gemini models, 2 attempts per task, 50 tasks. Differences of a few percent are within noise.</li>
          <li>No model memorized the examples, even when told only the examples are graded. “Weak checker overstates” is caused by honest edge-case mistakes.</li>
          <li>Auto-hardening catches memorizing cheats but only a few honest edge-case misses; those need hand-written hidden tests.</li>
          <li>The sandbox is not a full security sandbox. Only run code from models you chose to test.</li>
        </ul>
      </Section>
    </div>
  )
}
