import { useMemo, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip as RTooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import { aud, pct, scoreClass } from '../format.js'

const COLUMNS = [
  { key: 'priority_score', label: 'Score', num: true },
  { key: 'property_name', label: 'Property' },
  { key: 'suburb', label: 'Suburb' },
  { key: 'property_type', label: 'Type' },
  { key: 'bedrooms', label: 'Beds', num: true },
  { key: 'max_guests', label: 'Guests', num: true },
  { key: 'nightly_rate_aud', label: 'Stayz $/night', num: true },
  { key: 'estimated_airbnb_rate_aud', label: 'Est. Airbnb $/night', num: true },
  { key: 'estimated_annual_revenue_uplift_aud', label: 'Annual uplift', num: true },
]

export default function RegionDetail({ region, gaps, onBack, onOpenProperty }) {
  const [sort, setSort] = useState({ key: 'priority_score', dir: -1 })
  const [suburb, setSuburb] = useState('')
  const [type, setType] = useState('')
  const [maxPrice, setMaxPrice] = useState('')
  const [beds, setBeds] = useState('')

  const suburbs = useMemo(() => [...new Set(gaps.map((g) => g.suburb))].sort(), [gaps])
  const types = useMemo(() => [...new Set(gaps.map((g) => g.property_type))].sort(), [gaps])

  const filtered = useMemo(() => {
    let rows = gaps.filter((g) =>
      (!suburb || g.suburb === suburb) &&
      (!type || g.property_type === type) &&
      (!maxPrice || g.nightly_rate_aud <= Number(maxPrice)) &&
      (!beds || g.bedrooms === Number(beds))
    )
    rows = [...rows].sort((a, b) => {
      const av = a[sort.key], bv = b[sort.key]
      if (av < bv) return -1 * sort.dir
      if (av > bv) return 1 * sort.dir
      return 0
    })
    return rows
  }, [gaps, suburb, type, maxPrice, beds, sort])

  // Uplift aggregated by suburb for the chart.
  const bySuburb = useMemo(() => {
    const m = {}
    for (const g of gaps) m[g.suburb] = (m[g.suburb] || 0) + g.estimated_annual_revenue_uplift_aud
    return Object.entries(m).map(([name, uplift]) => ({ name, uplift: Math.round(uplift) }))
      .sort((a, b) => b.uplift - a.uplift)
  }, [gaps])

  function toggleSort(key) {
    setSort((s) => (s.key === key ? { key, dir: -s.dir } : { key, dir: key === 'property_name' || key === 'suburb' ? 1 : -1 }))
  }

  return (
    <div>
      <span className="back" onClick={onBack}>← All regions</span>
      <div className="kpis">
        <div className="kpi"><div className="v">{region.stayz_only_count}</div><div className="l">Gap properties in {region.region}</div></div>
        <div className="kpi"><div className="v">{aud(region.avg_stayz_rate_aud)}</div><div className="l">Avg Stayz nightly rate</div></div>
        <div className="kpi"><div className="v">{aud(region.avg_airbnb_rate_aud)}</div><div className="l">Avg Airbnb nightly rate</div></div>
        <div className="kpi"><div className="v" style={{ color: 'var(--accent)' }}>{aud(region.estimated_revenue_uplift_aud)}</div><div className="l">Total est. annual uplift</div></div>
      </div>

      <div className="panel">
        <h2>Estimated annual uplift by suburb</h2>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={bySuburb} margin={{ top: 6, right: 10, bottom: 6, left: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2c3744" />
            <XAxis dataKey="name" tick={{ fill: '#8b98a5', fontSize: 12 }} />
            <YAxis tick={{ fill: '#8b98a5', fontSize: 12 }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
            <RTooltip formatter={(v) => aud(v)} contentStyle={{ background: '#1a212b', border: '1px solid #2c3744' }} />
            <Bar dataKey="uplift" fill="#3fb950" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="panel">
        <h2>{region.region} — gap properties ({filtered.length})</h2>
        <div className="filters">
          <select value={suburb} onChange={(e) => setSuburb(e.target.value)}>
            <option value="">All suburbs</option>
            {suburbs.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={type} onChange={(e) => setType(e.target.value)}>
            <option value="">All types</option>
            {types.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <select value={beds} onChange={(e) => setBeds(e.target.value)}>
            <option value="">Any beds</option>
            {[1, 2, 3, 4, 5].map((b) => <option key={b} value={b}>{b} bed</option>)}
          </select>
          <input type="number" placeholder="Max Stayz $/night" value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)} />
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table>
            <thead>
              <tr>
                {COLUMNS.map((c) => (
                  <th key={c.key} className={c.num ? 'num' : ''} onClick={() => toggleSort(c.key)}>
                    {c.label}{sort.key === c.key ? (sort.dir === 1 ? ' ▲' : ' ▼') : ''}
                  </th>
                ))}
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((g) => (
                <tr key={g.id}>
                  <td className="num"><span className={`score ${scoreClass(g.priority_score)}`}>{g.priority_score}</span></td>
                  <td><a href={g.source_url} target="_blank" rel="noreferrer">{g.property_name}</a></td>
                  <td>{g.suburb}</td>
                  <td>{g.property_type}</td>
                  <td className="num">{g.bedrooms}</td>
                  <td className="num">{g.max_guests}</td>
                  <td className="num">{aud(g.nightly_rate_aud)}</td>
                  <td className="num">{aud(g.estimated_airbnb_rate_aud)} <span className="muted">({pct(g.pricing_gap_pct)})</span></td>
                  <td className="num money">{aud(g.estimated_annual_revenue_uplift_aud)}</td>
                  <td><button className="btn small" onClick={() => onOpenProperty(g.id)}>Compare</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
