import { useEffect, useMemo, useState } from 'react'
import { aud } from '../format.js'

const STAGES = ['Identified', 'Researched', 'Contacted', 'Meeting Booked', 'Signed', 'Live on Airbnb']
const STORE_KEY = 'gapfinder.pipeline.v1'

function loadState() {
  try {
    return JSON.parse(localStorage.getItem(STORE_KEY)) || {}
  } catch {
    return {}
  }
}

export default function ProspectPipeline({ gaps, onOpenProperty }) {
  const [state, setState] = useState(loadState)

  useEffect(() => {
    localStorage.setItem(STORE_KEY, JSON.stringify(state))
  }, [state])

  // Every gap property starts at "Identified" unless tracked otherwise.
  const cards = useMemo(
    () =>
      [...gaps]
        .sort((a, b) => b.priority_score - a.priority_score)
        .map((g) => ({
          ...g,
          stage: state[g.id]?.stage ?? 'Identified',
          notes: state[g.id]?.notes ?? '',
        })),
    [gaps, state],
  )

  function update(id, patch) {
    setState((s) => ({ ...s, [id]: { ...s[id], ...patch } }))
  }

  function move(id, dir) {
    const cur = state[id]?.stage ?? 'Identified'
    const i = STAGES.indexOf(cur)
    const next = STAGES[Math.min(STAGES.length - 1, Math.max(0, i + dir))]
    update(id, { stage: next })
  }

  const byStage = STAGES.map((stage) => ({ stage, items: cards.filter((c) => c.stage === stage) }))
  const signed = cards.filter((c) => c.stage === 'Signed' || c.stage === 'Live on Airbnb').length

  return (
    <div>
      <div className="kpis">
        <div className="kpi"><div className="v">{cards.length}</div><div className="l">Prospects identified</div></div>
        <div className="kpi"><div className="v">{cards.filter((c) => c.stage === 'Contacted' || c.stage === 'Meeting Booked').length}</div><div className="l">In active outreach</div></div>
        <div className="kpi"><div className="v" style={{ color: 'var(--accent)' }}>{signed}</div><div className="l">Signed / live</div></div>
      </div>

      <div className="panel">
        <h2>Outreach pipeline</h2>
        <div className="muted" style={{ fontSize: 12, marginBottom: 10 }}>
          Sorted by priority score. Use ◀ ▶ to advance a prospect through stages — progress is saved in this browser.
        </div>
        <div className="kanban">
          {byStage.map(({ stage, items }) => (
            <div className="kanban-col" key={stage}>
              <h4>{stage} ({items.length})</h4>
              {items.map((c) => (
                <div className="kanban-card" key={c.id}>
                  <div className="nm">
                    <span className={`score ${c.priority_score >= 75 ? 'hi' : c.priority_score >= 45 ? 'mid' : 'lo'}`} style={{ marginRight: 6 }}>{c.priority_score}</span>
                    {c.property_name}
                  </div>
                  <div className="muted">{c.suburb} · {c.bedrooms} bed · {c.region}</div>
                  <div className="muted money">{aud(c.estimated_annual_revenue_uplift_aud)}/yr uplift</div>
                  <textarea
                    rows={2}
                    placeholder="Notes…"
                    value={c.notes}
                    onChange={(e) => update(c.id, { notes: e.target.value })}
                  />
                  <div className="mv">
                    <button className="btn small secondary" onClick={() => move(c.id, -1)} disabled={c.stage === STAGES[0]}>◀</button>
                    <button className="btn small secondary" onClick={() => onOpenProperty(c.id)}>Pitch</button>
                    <button className="btn small secondary" onClick={() => move(c.id, 1)} disabled={c.stage === STAGES[STAGES.length - 1]}>▶</button>
                  </div>
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
