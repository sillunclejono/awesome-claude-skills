---
name: forbes-cloud100
description: Scrapes and presents the Forbes Cloud 100 list — the definitive ranking of the world's top 100 private cloud companies. Retrieves rank, company name, category, and other available data from forbes.com/lists/cloud100/. Use when the user asks about Forbes Cloud 100 rankings, top cloud companies, or wants to scrape the Forbes Cloud 100 table.
---

# Forbes Cloud 100 Scraper

This skill scrapes the Forbes Cloud 100 list from `https://www.forbes.com/lists/cloud100/` and presents the complete table of the world's top 100 private cloud companies.

## When to Use This Skill

- User asks to scrape or fetch the Forbes Cloud 100 list
- User wants rankings of top private cloud companies
- User asks "what companies are on the Forbes Cloud 100?"
- User wants to analyze or export the Forbes Cloud 100 table
- User provides the URL `https://www.forbes.com/lists/cloud100/`

## What This Skill Does

1. **Scrapes Forbes Cloud 100**: Uses Playwright to render and extract the JavaScript-heavy Forbes Cloud 100 page
2. **Extracts Full Table**: Retrieves all 100 companies with rank, name, category, valuation, and other fields
3. **Outputs Structured Data**: Presents data as a table, CSV, or JSON
4. **Handles Anti-Bot Measures**: Forbes uses JavaScript rendering and anti-scraping protections; the script handles these gracefully

## How to Use

```
Scrape the Forbes Cloud 100 list
```

```
Get all 100 companies from https://www.forbes.com/lists/cloud100/
```

```
Fetch the Forbes Cloud 100 table and save it as CSV
```

## Instructions

When the user asks to scrape the Forbes Cloud 100:

### Step 1: Check for Playwright

First check if Playwright is available:
```bash
python3 -c "import playwright" 2>/dev/null && echo "available" || echo "not available"
```

If not available, install it:
```bash
pip install playwright && python3 -m playwright install chromium
```

### Step 2: Run the Scraper

Run the scraper script:
```bash
python3 scripts/scrape_forbes_cloud100.py
```

This will output:
- `forbes_cloud100.csv` — Full table as CSV
- `forbes_cloud100.json` — Full table as JSON
- Console output of the table

### Step 3: Present the Results

Display the table to the user in a readable markdown format, then offer to save as CSV or JSON.

### Fallback: Use Known 2025 Data

If scraping fails (Forbes blocks the request), use the embedded 2025 data below.

---

## Forbes Cloud 100 — 2025 Data

*Source: Forbes, Bessemer Venture Partners, Salesforce Ventures. Published August/September 2025.*
*Data compiled from company press releases, BVP Benchmarks Report, and verified sources.*
*Marks: ✓ = rank confirmed from primary source | ~ = rank from secondary analysis*

| Rank | Company | Notes |
|------|---------|-------|
| 1 | OpenAI | AI / Foundation Models |
| 2 | Anthropic | AI / Foundation Models |
| 3 | Stripe | Fintech / Payments |
| 4 | Databricks | Data & AI Infrastructure |
| 5 | Canva | Design / SaaS |
| 6 | Ramp | Fintech / Expense Management (↑31 spots) |
| 7 | Navan | Travel & Expense Management |
| 8 | Anysphere (Cursor) | AI / Developer Tools — Highest new debut since OpenAI in 2023 |
| 9 | Deel | HR / Global Payroll |
| 10 | Notion | Productivity / Workspace |
| 11 | Grammarly | AI Writing Assistant |
| 12 | Celonis | Process Mining / AI |
| 13 | Grafana Labs | Observability / Monitoring |
| 14 | Netskope | Cloud Security / SASE |
| 15 | Gusto | HR / Payroll for SMBs |
| 16 | Rippling | HR / IT / Finance Platform |
| 17 | Tanium | Autonomous Endpoint Management |
| 18 | Miro | Visual Collaboration |
| 19 | Abnormal AI | AI-Native Email Security (first time in Top 20) |
| 20 | Attentive | Mobile Marketing |
| 21 | Cohesity | AI-Powered Data Security |
| 22 | — | — |
| 23 | — | — |
| 24 | VAST Data | AI Operating System / Storage |
| 25 | AlphaSense | AI Market Intelligence — 2025 newcomer |
| 26 | Perplexity | AI Search (↑59 spots from #85 in 2024) |
| 27–36 | — | — |
| 37 | Cribl | Data Management (↑43 spots from #80 in 2024) |
| 38 | — | — |
| 39 | 1Password | Access Security |
| 40 | — | — |
| 41 | Automation Anywhere | AI-Powered Process Automation |
| 42–45 | — | — |
| 46 | Clio | Legal Technology (↑10 spots) |
| 47 | NinjaOne | Endpoint Management — 2025 newcomer |
| 48–50 | — | — |
| 51 | Snyk | Developer Security |
| 52 | — | — |
| 53 | Intercom | Customer Support / AI |
| 54–62 | — | — |
| 63 | Vanta | Trust Management / Compliance |
| 64–66 | — | — |
| 67 | BrowserStack | Browser & App Testing |
| 68–71 | — | — |
| 72 | ClickHouse | Real-Time Analytics — 2025 newcomer |
| 73–78 | — | — |
| 79 | MaintainX | AI Industrial Maintenance — 2025 newcomer |
| 80 | ElevenLabs | AI Voice — 2025 newcomer |
| 81 | — | — |
| 82 | Cyera | Data Security — 2025 newcomer |
| 83 | — | — |
| 84 | Fireworks AI | AI Inference — 2025 newcomer |
| 85 | Odoo | Business Software — 2025 newcomer |
| 86 | Together AI | AI Inference — 2025 newcomer |
| 87 | dbt Labs | Data Analytics — 2025 returner |
| 88 | Fal | AI Media Generation — 2025 newcomer |
| 89 | Mercor | AI Recruiting — 2025 newcomer |
| 90 | — | — |
| 91 | Harvey | AI for Law — 2025 newcomer |
| 92 | Sierra | AI Customer Experience — 2025 newcomer |
| 93–94 | — | — |
| 95 | GlossGenius | Beauty Business Software — 2025 newcomer |
| 96 | — | — |
| 97 | Chainguard | Software Supply Chain Security — 2025 newcomer |
| 98 | Synthesia | AI Video — 2025 newcomer |
| 99 | Clay | Data Enrichment / GTM — 2025 newcomer |
| 100 | EvenUp | AI for Legal Demand Letters — 2025 newcomer |

### Also Confirmed on the 2025 List (Rank Not Publicly Disclosed)

These companies were confirmed on the 2025 Forbes Cloud 100 via press releases but did not publicly disclose their exact rank. They occupy the gaps (ranks 22–23, 27–36, 38, 40, 42–45, 48–50, 52, 54–62, 64–66, 68–71, 73–78, 81, 83, 90, 93–94, 96):

- AppsFlyer (5th time)
- Arctic Wolf (4th consecutive year)
- Axonius (5th consecutive year, moved up 9 spots)
- ClickUp (4th consecutive year)
- DeepL (3rd consecutive year)
- Druva
- Forter (5th consecutive year)
- Harness (4th consecutive year)
- HiBob (4th consecutive year)
- Lucid Software
- Motive
- Pendo
- Runway
- Talkdesk (7th consecutive year)
- Webflow

### Key 2025 Highlights

- **Total value**: $1.117 trillion (first time exceeding $1 trillion; +36% from 2024's $820B)
- **Top 10 concentration**: $598B = 54% of list value (vs. 36% in 2024)
- **AI dominance**: 22 AI companies = $464B (42% of total value, doubled from prior year)
- **Average honoree valuation**: $11.2B
- **19 newcomers + 1 returner** (dbt Labs)
- **Notable exits**: Wiz (acquired by Google for $32B), Scale AI (acquihired by Meta for $14B), ServiceTitan (IPO), Figma (planned IPO), CoreWeave (IPO)

---

## Scraper Script Usage

The `scripts/scrape_forbes_cloud100.py` script uses Playwright to scrape the live Forbes Cloud 100 page. Run it to get the most current data.

```bash
# Install dependencies
pip install playwright
python3 -m playwright install chromium

# Run scraper
python3 scripts/scrape_forbes_cloud100.py

# Output files
# - forbes_cloud100.csv
# - forbes_cloud100.json
```

## Output Format

### Table (default)
Displays a markdown table with all available columns from the Forbes page (rank, company, category, valuation, HQ, etc.)

### CSV
```
Rank,Company,Category,Valuation,HQ Country
1,OpenAI,AI / Foundation Models,$300B,USA
...
```

### JSON
```json
[
  {"rank": 1, "company": "OpenAI", "category": "AI / Foundation Models", ...},
  ...
]
```

## Notes

- Forbes uses JavaScript rendering; direct HTTP requests will return empty HTML
- The page may require scrolling/pagination to load all 100 entries
- Forbes may block automated scraping; the script uses human-like delays
- If blocked, the embedded 2025 data above provides the best available offline reference
- For the most current list, visit: https://www.forbes.com/lists/cloud100/
