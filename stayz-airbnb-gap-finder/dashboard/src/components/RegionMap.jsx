import { MapContainer, TileLayer, CircleMarker, Tooltip } from 'react-leaflet'
import { aud, pct } from '../format.js'

// Colour-code regions by opportunity density (gap count).
function densityColor(gaps) {
  if (gaps >= 20) return '#ff385c'
  if (gaps >= 12) return '#ff7a45'
  if (gaps >= 6) return '#d29922'
  return '#3fb950'
}

export default function RegionMap({ regions, listings, onOpenRegion }) {
  const totalStayz = regions.reduce((s, r) => s + r.total_stayz, 0)
  const totalAirbnb = regions.reduce((s, r) => s + r.total_airbnb, 0)
  const totalGaps = regions.reduce((s, r) => s + r.stayz_only_count, 0)
  const totalUplift = regions.reduce((s, r) => s + r.estimated_revenue_uplift_aud, 0)

  return (
    <div>
      <div className="kpis">
        <div className="kpi"><div className="v">{totalGaps}</div><div className="l">Stayz-only gap properties</div></div>
        <div className="kpi"><div className="v">{totalStayz}</div><div className="l">Stayz listings scraped</div></div>
        <div className="kpi"><div className="v">{totalAirbnb}</div><div className="l">Airbnb listings scraped</div></div>
        <div className="kpi"><div className="v" style={{ color: 'var(--accent)' }}>{aud(totalUplift)}</div><div className="l">Est. annual revenue uplift</div></div>
      </div>

      <div className="panel">
        <h2>Opportunity density — South Australia</h2>
        <MapContainer center={[-35.0, 138.6]} zoom={9} scrollWheelZoom={true}>
          <TileLayer
            attribution='&copy; OpenStreetMap contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {regions.map((r) => (
            <CircleMarker
              key={r.region_id}
              center={r.center}
              radius={Math.max(12, Math.min(40, 10 + r.stayz_only_count))}
              pathOptions={{ color: densityColor(r.stayz_only_count), fillOpacity: 0.55 }}
              eventHandlers={{ click: () => onOpenRegion(r.region_id) }}
            >
              <Tooltip>
                <strong>{r.region}</strong>
                <br />
                {r.stayz_only_count} gap properties
                <br />
                {aud(r.estimated_revenue_uplift_aud)} uplift
              </Tooltip>
            </CircleMarker>
          ))}
        </MapContainer>
        <div className="muted" style={{ fontSize: 12, marginTop: 8 }}>
          Circle size & colour reflect Stayz-only gap density. Click a region (map or card) to drill in.
        </div>
      </div>

      <div className="cards">
        {regions.map((r) => (
          <div key={r.region_id} className="card" onClick={() => onOpenRegion(r.region_id)}>
            <h3>{r.region}</h3>
            <div className="stat-row"><span className="label">Stayz listings</span><span>{r.total_stayz}</span></div>
            <div className="stat-row"><span className="label">Airbnb listings</span><span>{r.total_airbnb}</span></div>
            <div className="stat-row"><span className="label">Stayz-only (gaps)</span><span className="gap-badge">{r.stayz_only_count}</span></div>
            <div className="stat-row"><span className="label">Avg rate differential</span><span>{aud(r.avg_rate_differential_aud)} ({pct(r.avg_rate_differential_pct)})</span></div>
            <div className="big">{aud(r.estimated_revenue_uplift_aud)}</div>
            <div className="muted" style={{ fontSize: 12 }}>est. annual uplift opportunity</div>
          </div>
        ))}
      </div>
    </div>
  )
}
