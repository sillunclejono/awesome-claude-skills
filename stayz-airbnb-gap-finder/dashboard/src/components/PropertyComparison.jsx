import { aud, audc, pct } from '../format.js'

export default function PropertyComparison({ property: p, onBack }) {
  const comps = p.comps || []
  const avgCompReviews = comps.length
    ? Math.round(comps.reduce((s, c) => s + (c.review_count || 0), 0) / comps.length)
    : 0
  const avgCompRating = comps.length
    ? (comps.reduce((s, c) => s + (c.rating || 0), 0) / comps.length).toFixed(2)
    : '—'

  return (
    <div>
      <span className="back no-print" onClick={onBack}>← Back to region</span>

      <div id="pitch-print">
        <div className="panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 12 }}>
            <div>
              <h2 style={{ marginBottom: 4 }}>{p.property_name}</h2>
              <div className="muted">{p.property_type} · {p.bedrooms} bed · {p.bathrooms} bath · sleeps {p.max_guests} · {p.suburb}, {p.region}</div>
            </div>
            <button className="btn no-print" onClick={() => window.print()}>Export pitch PDF</button>
          </div>

          <div className="uplift-banner">
            <div className="muted">Estimated annual revenue uplift from cross-listing on Airbnb</div>
            <div className="v">{aud(p.estimated_annual_revenue_uplift_aud)}</div>
            <div className="muted" style={{ fontSize: 12 }}>
              Assumes {Math.round((p.assumed_occupancy || 0) * 100)}% occupancy ·{' '}
              {aud(p.pricing_gap_aud)}/night gap × {Math.round(365 * (p.assumed_occupancy || 0))} booked nights
            </div>
          </div>

          <div className="compare-grid">
            <div className="compare-col stayz">
              <h4>Currently on Stayz</h4>
              <div className="compare-metric"><span>Nightly rate</span><strong>{audc(p.nightly_rate_aud)}</strong></div>
              <div className="compare-metric"><span>Reviews</span><strong>{p.review_count}</strong></div>
              <div className="compare-metric"><span>Rating</span><strong>{p.rating ?? '—'}</strong></div>
              <div className="compare-metric"><span>Airbnb presence</span><strong style={{ color: 'var(--stayz)' }}>None</strong></div>
              <a className="no-print" href={p.source_url} target="_blank" rel="noreferrer">View Stayz listing →</a>
            </div>
            <div className="compare-col airbnb">
              <h4>Comparable Airbnb listings nearby</h4>
              <div className="compare-metric"><span>Median nightly rate</span><strong>{audc(p.estimated_airbnb_rate_aud)}</strong></div>
              <div className="compare-metric"><span>Avg reviews</span><strong>{avgCompReviews}</strong></div>
              <div className="compare-metric"><span>Avg rating</span><strong>{avgCompRating}</strong></div>
              <div className="compare-metric"><span>Comps used</span><strong>{p.comp_count} ({p.comp_basis})</strong></div>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12, marginTop: 14 }}>
            <Gap title="Pricing gap" value={`${aud(p.pricing_gap_aud)} / night`} sub={pct(p.pricing_gap_pct)} />
            <Gap title="Review-volume gap" value={`${Math.max(0, avgCompReviews - p.review_count)} reviews`} sub="vs Airbnb comps" />
            <Gap title="Visibility gap" value="Missing audience" sub="Not searchable on Airbnb" />
          </div>

          {comps.length > 0 && (
            <div style={{ marginTop: 16 }}>
              <h4>Nearest Airbnb comparables</h4>
              <table>
                <thead>
                  <tr><th>Property</th><th>Suburb</th><th className="num">Beds</th><th className="num">$/night</th><th className="num">Reviews</th><th className="num">Distance</th></tr>
                </thead>
                <tbody>
                  {comps.map((c) => (
                    <tr key={c.id}>
                      <td>{c.property_name}</td>
                      <td>{c.suburb}</td>
                      <td className="num">{c.bedrooms}</td>
                      <td className="num">{audc(c.nightly_rate_aud)}</td>
                      <td className="num">{c.review_count}</td>
                      <td className="num">{c.distance_m} m</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div style={{ marginTop: 16 }}>
            <h4>What I'd manage for you</h4>
            <p className="muted" style={{ fontSize: 13, lineHeight: 1.5 }}>
              Listing creation & professional photography · guest communications · dynamic pricing optimisation ·
              review management · calendar sync across Stayz and Airbnb. Standard co-hosting commission: 15–20% of
              Airbnb booking revenue. You keep your existing Stayz bookings and add a second high-demand channel.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

function Gap({ title, value, sub }) {
  return (
    <div className="compare-col">
      <div className="muted" style={{ fontSize: 12 }}>{title}</div>
      <div style={{ fontSize: 18, fontWeight: 700, margin: '4px 0' }}>{value}</div>
      <div className="muted" style={{ fontSize: 12 }}>{sub}</div>
    </div>
  )
}
