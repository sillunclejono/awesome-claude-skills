# Stayz–Airbnb Gap Finder

Find holiday rentals listed on **Stayz** (Vrbo/Expedia) but **not on Airbnb**
across South Australia, then prioritise the owners as co-hosting prospects. The
opportunity: comparable Airbnb listings trend 15–30% higher per night, so a
Stayz-only owner is leaving money on the table — and is a candidate for a
managed Airbnb listing on commission.

Full spec: [`docs/PRD.md`](docs/PRD.md).

```
scrape Stayz ─┐
              ├─► normalise ─► match ─► enrich ─► export ─► dashboard + CSV
scrape Airbnb ┘
```

## Quick start

The pipeline ships in **MOCK_MODE** by default: it generates deterministic,
realistic synthetic listings for the Phase 1 regions (Adelaide Metro + Adelaide
Hills), so you can run everything end-to-end with **no credentials and no network**.

### 1. Run the data pipeline

```bash
cd stayz-airbnb-gap-finder
python3 run_pipeline.py
```

This scrapes (mock) → normalises → matches → enriches → exports. Outputs:

- `data/exports/regions.json` — per-region summary cards + map data
- `data/exports/gaps.json` — every Stayz-only gap property, enriched
- `data/exports/prospects.csv` — prospect list, highest priority first
- `dashboard/src/data/*.json` — same JSON, wired into the dashboard

Each step is also runnable standalone, e.g. `python3 pipeline/match.py`.

### 2. Run the dashboard

```bash
cd dashboard
npm install
npm run dev        # http://localhost:5173
```

Four views:
- **Region Overview** — SA map colour-coded by opportunity density + summary cards
- **Region Detail** — sortable/filterable table of gap properties + uplift-by-suburb chart
- **Property Comparison** — Stayz vs nearest Airbnb comps; **Export pitch PDF** (print)
- **Prospect Pipeline** — Kanban (Identified → … → Live on Airbnb), notes saved to `localStorage`

`npm run build` produces a static bundle for Vercel/Netlify.

## Going live (real scraping)

1. `cp .env.example .env` and fill in credentials.
2. Set `GAPFINDER_MOCK_MODE=0`.
3. Provide:
   - `APIFY_TOKEN` — for the Airbnb scraper actor (`airbnb_scraper.py`).
   - `SCRAPER_PROXY_URL` — a **residential** proxy. Stayz/Vrbo sits behind
     Akamai with JS challenges; datacentre IPs get blocked
     (`stayz_scraper.py` uses Playwright).
4. `pip install -r scraper/requirements.txt && python -m playwright install chromium`
5. `python3 run_pipeline.py`

Be a good citizen: respect `robots.txt`, throttle requests (see
`RATE_LIMIT` in `config.py`), and run the weekly refresh off-peak.

## Configuration

All regions, rate limits, and bounding boxes live in
[`scraper/config.py`](scraper/config.py). `GAPFINDER_PHASE` controls how many
regions are scraped (1 = Adelaide Metro + Adelaide Hills). Adding later phases
is a config change, not a code change.

## How the numbers are derived

- **Matching** (`pipeline/match.py`): weighted fuzzy match — geolocation 40%,
  bed/bath 25%, name similarity 20%, guests 15%. ≥0.85 auto-matches; 0.60–0.84
  flags for review; below that is treated as platform-only (the gap signal).
- **Revenue estimate** (`pipeline/enrich.py`): for each gap property, the
  estimated Airbnb rate is the median of nearby comparable Airbnb listings;
  annual uplift = nightly gap × booked nights at an assumed 60% occupancy.
  Assumptions are constants at the top of the file — tune them freely.

> These are estimates from publicly listed comps, intended for prioritisation
> and pitching, not as financial guarantees.

## Layout

See the directory tree in [`docs/PRD.md`](docs/PRD.md#directory-structure).
