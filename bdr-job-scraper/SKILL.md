---
name: bdr-job-scraper
description: Scrapes BDR/SDR/Business Development Representative jobs globally from builtin.com, prioritises Australian listings, and exports a CSV ready for Notion import. Use when a user wants to find and track BDR, SDR, or sales development job opportunities.
---

# BDR Job Scraper

Scrapes all BDR (Business Development Representative), SDR (Sales Development Representative), and related sales roles globally from builtin.com. Australia-based listings are automatically flagged and sorted to the top. Output is a dated CSV file pre-formatted for direct Notion import, including helper Google search URLs for finding the company listing and the relevant hiring manager.

## When to Use This Skill

- Finding BDR/SDR/sales development job openings globally
- Building a prioritised job list for Australian-based roles
- Exporting job leads into Notion for outreach tracking
- Researching companies actively hiring for sales roles
- Automating recurring job search and pipeline management

## Prerequisites

```bash
pip install requests beautifulsoup4
```

Python 3.8+ is required.

## How to Use

### Run the scraper

```bash
python scripts/bdr_scraper.py
```

This will:
1. Search builtin.com for all configured search terms across all pages
2. Deduplicate results by URL
3. Sort with Australian listings first
4. Export a dated CSV: `bdr_jobs_YYYY-MM-DD.csv`

### Import into Notion

1. Open Notion → your job-tracking database
2. Click **⋮** → **Import** → **CSV**
3. Select the generated CSV file
4. Map columns: title, company, location, builtin_url, status, etc.

## Configuration

Edit the top of `scripts/bdr_scraper.py` to customise behaviour:

| Setting | Default | Description |
|---|---|---|
| `SEARCH_TERMS` | BDR, SDR, etc. | Job titles to search |
| `BASE_URL` | `https://builtin.com` | Target site |
| `OUTPUT_FILE` | `bdr_jobs_<date>.csv` | Output filename |
| `HEADERS` | Mobile user-agent | HTTP request headers |

### Add search terms

```python
SEARCH_TERMS = [
    "business development representative",
    "BDR",
    "sales development representative",
    "SDR",
    "account development representative",  # add more here
]
```

## Output Columns

| Column | Description |
|---|---|
| `australia_priority` | `YES 🇦🇺` for AU roles, `No` otherwise |
| `title` | Job title |
| `company` | Hiring company name |
| `location` | Job location string |
| `country` | `Australia` or `Global` |
| `builtin_url` | Direct link to the job listing |
| `company_listing_search` | Google search URL for the company + role |
| `hiring_manager_search` | Google search URL for sales manager/VP at company |
| `date_scraped` | ISO date the row was scraped |
| `status` | Always `New` on first run — update manually in Notion |
| `search_term` | Which search term surfaced this result |

## Instructions for Claude

When a user asks to find BDR/SDR jobs or run the job scraper:

1. **Check prerequisites** — confirm `requests` and `beautifulsoup4` are installed, offer to install them if not.

2. **Run the scraper** using the Bash tool:
   ```bash
   cd <skill-directory> && python scripts/bdr_scraper.py
   ```

3. **Report results** — summarise total jobs found, Australian vs global split, and the output filename.

4. **Offer next steps**:
   - Open the CSV to review or filter results
   - Help draft a Notion import workflow
   - Suggest refining `SEARCH_TERMS` if results are too broad or too narrow
   - Offer to re-run with different configuration

5. **Handle errors gracefully**:
   - If no jobs are found, explain that builtin.com may have changed its HTML structure and suggest checking the site manually or updating the CSS selectors in `parse_jobs()`.
   - If a network error occurs, suggest retrying or checking internet connectivity.
   - If the site returns a non-200 response, suggest trying with a VPN or different `User-Agent` header.

## Troubleshooting

**No jobs found**
builtin.com may render job cards with different CSS classes than expected. Inspect the page source and update the selectors in `parse_jobs()`:
- `soup.find_all("div", {"data-id": True})` — primary selector
- `soup.find_all("article")` — secondary fallback
- Link-level fallback for `/job/` hrefs as a last resort

**HTTP errors / rate limiting**
Increase the `time.sleep()` delays in `scrape_all()` or use a rotating proxy.

**Missing company / location fields**
The CSS class names used for extraction (`"company"`, `"location"`, `"title"`) are heuristic. If the site changes, update the `class_=lambda` filters in `parse_jobs()`.
