import { useState } from 'react'
import RegionMap from './components/RegionMap.jsx'
import RegionDetail from './components/RegionDetail.jsx'
import PropertyComparison from './components/PropertyComparison.jsx'
import ProspectPipeline from './components/ProspectPipeline.jsx'

import regions from './data/regions.json'
import gaps from './data/gaps.json'
import listings from './data/listings.json'

const TABS = [
  { id: 'overview', label: 'Region Overview' },
  { id: 'pipeline', label: 'Prospect Pipeline' },
]

export default function App() {
  const [tab, setTab] = useState('overview')
  const [regionId, setRegionId] = useState(null) // drill-down
  const [propertyId, setPropertyId] = useState(null) // comparison view

  const selectedProperty = gaps.find((g) => g.id === propertyId)
  const selectedRegion = regions.find((r) => r.region_id === regionId)

  function openRegion(id) {
    setRegionId(id)
    setPropertyId(null)
  }

  let body
  if (propertyId && selectedProperty) {
    body = (
      <PropertyComparison
        property={selectedProperty}
        onBack={() => setPropertyId(null)}
      />
    )
  } else if (tab === 'overview' && regionId && selectedRegion) {
    body = (
      <RegionDetail
        region={selectedRegion}
        gaps={gaps.filter((g) => g.region_id === regionId)}
        onBack={() => setRegionId(null)}
        onOpenProperty={setPropertyId}
      />
    )
  } else if (tab === 'overview') {
    body = (
      <RegionMap
        regions={regions}
        listings={listings}
        onOpenRegion={openRegion}
      />
    )
  } else {
    body = <ProspectPipeline gaps={gaps} onOpenProperty={setPropertyId} />
  }

  const totalGaps = regions.reduce((s, r) => s + r.stayz_only_count, 0)
  const totalUplift = regions.reduce((s, r) => s + r.estimated_revenue_uplift_aud, 0)

  return (
    <div className="app">
      <header className="topbar no-print">
        <div>
          <h1>Stayz–Airbnb Gap Finder</h1>
          <div className="sub">
            South Australia · {regions.length} region(s) live · {totalGaps} gap properties ·{' '}
            {new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', maximumFractionDigits: 0 }).format(totalUplift)} est. annual uplift
          </div>
        </div>
        <nav className="tabs">
          {TABS.map((t) => (
            <button
              key={t.id}
              className={tab === t.id && !propertyId ? 'active' : ''}
              onClick={() => {
                setTab(t.id)
                setRegionId(null)
                setPropertyId(null)
              }}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>
      {body}
    </div>
  )
}
