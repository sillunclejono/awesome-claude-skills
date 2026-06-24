# PRD: Stayz–Airbnb Gap Finder

## Overview

A data pipeline and dashboard that identifies holiday rental properties listed on Stayz (stayz.com.au) but NOT on Airbnb across South Australia. These "gap properties" represent co-hosting prospects — owners who are missing out on Airbnb's audience and pricing premium, and who we can approach to manage their Airbnb listing for a commission.

## Problem

Thousands of holiday rental properties across regional South Australia are listed only on Stayz (Expedia/Vrbo network). Their owners — typically older, less tech-savvy operators — are leaving money on the table by not cross-listing on Airbnb, where nightly rates trend 15–30% higher for comparable properties. There is no easy way to identify these gap properties at scale or to visualise the opportunity by region.

## Solution

Build a system that:

1. Scrapes Stayz and Airbnb listings for defined SA regions
2. Cross-references the two datasets to identify Stayz-only properties
3. Displays results in a regional dashboard with pricing comparisons
4. Generates a prioritised prospect list for outreach

## Users

- **Primary:** Jono (operator) — uses the dashboard to identify and prioritise co-hosting prospects by region
- **Secondary:** Property owners (pitch recipients) — shown region-specific data during the sales conversation to demonstrate the Airbnb revenue opportunity

## Success Metrics

- Number of Stayz-only properties identified per region
- Conversion rate from prospect → signed co-hosting agreement
- Revenue uplift demonstrated (Airbnb price vs Stayz price for comparable properties)

---

## South Australia Region Taxonomy

The system organises all properties into the following regions. Phase 1 focuses on Adelaide Metro and Adelaide Hills. Remaining regions are added incrementally.

| Region | Key Areas | Priority |
|---|---|---|
| Adelaide Metro | CBD, Glenelg, North Adelaide, Henley Beach, Semaphore | Phase 1 |
| Adelaide Hills | Hahndorf, Stirling, Mt Lofty, Crafers, Lobethal, Woodside | Phase 1 |
| Barossa Valley | Tanunda, Angaston, Nuriootpa, Lyndoch, Eden Valley | Phase 2 |
| McLaren Vale / Fleurieu | McLaren Vale, Victor Harbor, Goolwa, Willunga, Normanville | Phase 2 |
| Yorke Peninsula | Moonta, Wallaroo, Port Vincent, Edithburgh, Marion Bay | Phase 3 |
| Kangaroo Island | Kingscote, Penneshaw, American River, Vivonne Bay | Phase 3 |
| Limestone Coast | Mt Gambier, Robe, Beachport, Naracoorte, Coonawarra | Phase 3 |
| Murray River | Mannum, Murray Bridge, Renmark, Loxton, Berri | Phase 4 |
| Eyre Peninsula | Port Lincoln, Coffin Bay, Ceduna, Streaky Bay | Phase 4 |
| Flinders Ranges | Wilpena, Hawker, Quorn, Melrose, Blinman | Phase 4 |

The taxonomy is encoded in `scraper/config.py` (`REGIONS`). `regions_for_phase(n)` returns all regions at or below a rollout phase, so expanding coverage is a config change, not a code change.

---

## Data Architecture

### Data Sources

**Stayz (stayz.com.au)**
- Runs on Vrbo/Expedia backend — use Vrbo-compatible scrapers
- Recommended tool: Apify Vrbo Property Search Scraper or Playwright-based custom scraper
- Search URL pattern: `https://www.stayz.com.au/search?destination={region}&regionId={id}`

**Airbnb (airbnb.com.au)**
- Recommended tool: Apify Airbnb Scraper actor
- Search by destination with location bounding boxes per region
- Note: Airbnb caps search results at 300 per query; scraper handles this by subdividing areas and price ranges

**AirDNA (airdna.co) — supplementary**
- Free tier provides market-level stats (occupancy, ADR, revenue) for Adelaide
- Use for baseline benchmarking, not individual listing data
- Paid tier offers listing-level data if budget allows

### Schema: Unified Listing Record

```
{
  "id": "string",                    // internal unique ID
  "source": "stayz" | "airbnb",      // origin platform
  "source_id": "string",             // platform-specific listing ID
  "source_url": "string",            // direct link to listing
  "property_name": "string",
  "property_type": "string",         // house, apartment, cabin, etc.
  "region": "string",                // from region taxonomy
  "suburb": "string",
  "state": "SA",
  "latitude": "number",
  "longitude": "number",
  "bedrooms": "number",
  "bathrooms": "number",
  "max_guests": "number",
  "nightly_rate_aud": "number",      // base nightly rate
  "rating": "number",
  "review_count": "number",
  "amenities": ["string"],
  "host_name": "string",
  "host_contact": "string",          // if available
  "scraped_at": "ISO8601 datetime",
  "match_status": "stayz_only" | "airbnb_only" | "both" | "unmatched",
  "match_id": "string | null",       // linked listing ID on other platform
  "match_confidence": "number"       // 0-1 fuzzy match score
}
```

This schema is produced by `pipeline/normalise.py`. Stayz and Airbnb arrive in
different raw shapes (nested price objects, `/10` vs `/5` review scales, etc.);
normalisation reconciles them.

### Matching Algorithm

Properties are matched across platforms using a weighted fuzzy match
(implemented in `pipeline/match.py`):

1. **Geolocation proximity** (weight: 40%) — listings within 200m radius
2. **Bedroom/bathroom count** (weight: 25%) — exact match preferred
3. **Property name similarity** (weight: 20%) — Levenshtein or cosine similarity
4. **Max guest capacity** (weight: 15%) — exact or ±1

Match confidence thresholds:
- ≥ 0.85 → auto-matched (status: `both`)
- 0.60–0.84 → flagged for manual review (`both`, `needs_review: true`)
- < 0.60 → treated as unmatched (likely `stayz_only` or `airbnb_only`)

Matching is greedy and one-to-one within a region: candidate pairs scoring at or
above the review floor are sorted best-first and assigned without reuse.

---

## Dashboard Requirements

### Tech Stack

- **Frontend:** React (single-page app, Vite)
- **Visualisation:** Recharts for charts, Leaflet for map view
- **Data storage:** JSON flat files initially, SQLite or Supabase if scaling
- **Deployment:** Vercel or Netlify (static hosting)

### Views

#### 1. Region Overview (landing page) — `components/RegionMap.jsx`
- Map of South Australia with regions colour-coded by opportunity density
- Summary cards per region: total Stayz / Airbnb listings, Stayz-only count,
  average nightly rate differential, estimated revenue uplift opportunity

#### 2. Region Detail View — `components/RegionDetail.jsx`
- Drill-down into a region: sortable/filterable table of all gap properties
  (Stayz-only) with comps, estimated Airbnb rate, and estimated annual uplift
- Filter by suburb, property type, price range, bedroom count

#### 3. Property Comparison View — `components/PropertyComparison.jsx`
- Side-by-side Stayz-only property vs nearest Airbnb comps
- Pricing gap, review-volume gap, visibility gap
- Exportable as a PDF one-pager for outreach (browser print to PDF)

#### 4. Prospect Pipeline — `components/ProspectPipeline.jsx`
- Kanban tracker: Identified → Researched → Contacted → Meeting Booked → Signed → Live on Airbnb
- Notes per prospect, priority scoring, persisted in `localStorage`

---

## Scraping Pipeline

### Schedule
- **Initial run:** Full scrape of Phase 1 regions (Adelaide Metro + Adelaide Hills)
- **Ongoing:** Weekly refresh to catch new/removed listings
- **Rate limiting:** Respect robots.txt, throttle requests, use residential proxies for Stayz/Vrbo

### Pipeline Steps (`run_pipeline.py` orchestrates all six)
1. **Scrape Stayz** → raw JSON per region → `/data/raw/stayz/`
2. **Scrape Airbnb** → raw JSON per region → `/data/raw/airbnb/`
3. **Normalise** → map both to unified schema → `/data/normalised/`
4. **Match** → run matching algorithm → tag each record with match_status → `/data/matched/`
5. **Enrich** → calculate pricing comparisons, revenue estimates → augments `/data/matched/`
6. **Export** → generate dashboard-ready JSON + CSV prospect list → `/data/exports/` and `dashboard/src/data/`

### Directory Structure

```
stayz-airbnb-gap-finder/
├── README.md
├── package.json
├── run_pipeline.py               # one-command end-to-end run
├── .env.example
├── scraper/
│   ├── stayz_scraper.py          # Playwright-based Stayz scraper (+ mock mode)
│   ├── airbnb_scraper.py         # Apify integration (+ mock mode)
│   ├── mockdata.py               # deterministic synthetic data generator
│   ├── config.py                 # region definitions, rate limits, env keys
│   └── requirements.txt
├── pipeline/
│   ├── normalise.py              # Raw → unified schema
│   ├── match.py                  # Cross-platform matching
│   ├── enrich.py                 # Pricing comps, revenue estimates
│   └── export.py                 # Generate dashboard data + CSV
├── data/
│   ├── raw/{stayz,airbnb}/        # (gitignored, regenerated)
│   ├── normalised/               # (gitignored)
│   ├── matched/                  # (gitignored)
│   └── exports/                  # committed sample exports + prospects.csv
├── dashboard/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/{RegionMap,RegionDetail,PropertyComparison,ProspectPipeline}.jsx
│   │   └── data/                 # static JSON consumed by dashboard
│   ├── index.html
│   └── package.json
└── docs/
    ├── PRD.md                    # this document
    └── pitch-template.md         # owner outreach template
```

---

## Outreach Strategy (Built Into Tool)

The dashboard generates a one-page pitch PDF per prospect (Property Comparison
view → "Export pitch PDF", which uses the browser's print-to-PDF). It includes:
current Stayz rate, comparable Airbnb rates in the same suburb, estimated annual
revenue uplift, a "what I do for you" summary, commission structure (15–20%),
and Jono's credentials. See `docs/pitch-template.md`.

---

## Non-Functional Requirements

- Dashboard should load in under 3 seconds on mobile (owners will be shown this in person)
- Scraper must handle Stayz/Vrbo anti-bot protections (Akamai, JS challenges) — residential proxy required for live mode
- All scraped data stored locally — no third-party data sharing
- Prospect pipeline data persisted (localStorage in the MVP)

---

## Out of Scope (Future Phases)

- Automated outreach (email/SMS campaigns to owners)
- Integration with Airbnb's co-host tools or API
- Expanding beyond South Australia (VIC, QLD, WA, TAS)
- Dynamic pricing engine for managed properties
- Integration with PMS (Guesty, Hostaway)
- Booking.com and other platform gap analysis

---

## Open Questions

1. Apify managed scrapers (paid, easier) vs custom Playwright scrapers (free, more control)?
2. AirDNA paid API for enrichment, or estimate revenue from scraped Airbnb comps alone?
3. Commission structure: 15% standard, or tiered by property value?
4. ABN/business registration for the co-hosting entity, or does Pupillae cover this?
5. Public-facing (marketing) vs internal-only (prospecting) dashboard?

> **MVP decisions taken** (revisit as needed): the scrapers support *both* Apify
> and custom Playwright paths; revenue is estimated from scraped Airbnb comps
> (AirDNA optional); commission is presented as a 15–20% range in the pitch; the
> dashboard is built as an internal prospecting tool. Items 3–4 are commercial
> decisions left to the operator.
