"""
BDR Job Scraper - builtin.com
Scrapes all BDR/Business Development Representative jobs globally
Australia prioritised in output
Exports to CSV ready for Notion import

Run: python bdr_scraper.py
"""

import requests
from bs4 import BeautifulSoup
import csv
import time
import datetime
from urllib.parse import urljoin, quote

# ─────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────

SEARCH_TERMS = [
    "business development representative",
    "BDR",
    "sales development representative",
    "SDR"
]

BASE_URL = "https://builtin.com"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
}

OUTPUT_FILE = f"bdr_jobs_{datetime.date.today()}.csv"

# ─────────────────────────────────────────
# SCRAPER
# ─────────────────────────────────────────

def search_builtin(search_term, page=1):
    """Search builtin.com for jobs matching search term"""
    url = f"{BASE_URL}/jobs/search?search={quote(search_term)}&page={page}"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"  Error fetching page {page} for '{search_term}': {e}")
        return None


def parse_jobs(html, search_term):
    """Parse job listings from search results page"""
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    jobs = []

    # builtin.com job cards
    job_cards = soup.find_all("div", {"data-id": True}) or \
                soup.find_all("article") or \
                soup.find_all("div", class_=lambda x: x and "job" in x.lower())

    # fallback: find all links that look like job listings
    if not job_cards:
        job_links = soup.find_all("a", href=lambda x: x and "/job/" in str(x))
        for link in job_links:
            title = link.get_text(strip=True)
            if title and len(title) > 5:
                jobs.append({
                    "title": title,
                    "company": "See listing",
                    "location": "See listing",
                    "country": "Global",
                    "australia_priority": "No",
                    "builtin_url": urljoin(BASE_URL, link["href"]),
                    "company_listing_search": "",
                    "hiring_manager_search": "",
                    "date_scraped": str(datetime.date.today()),
                    "search_term": search_term,
                    "status": "New"
                })
        return jobs

    for card in job_cards:
        try:
            # Extract title
            title_el = card.find(["h2", "h3", "a"], class_=lambda x: x and "title" in str(x).lower())
            title = title_el.get_text(strip=True) if title_el else "Unknown"

            # Extract company
            company_el = card.find(class_=lambda x: x and "company" in str(x).lower())
            company = company_el.get_text(strip=True) if company_el else "Unknown"

            # Extract location
            location_el = card.find(class_=lambda x: x and "location" in str(x).lower())
            location = location_el.get_text(strip=True) if location_el else "Unknown"

            # Extract URL
            link_el = card.find("a", href=True)
            job_url = urljoin(BASE_URL, link_el["href"]) if link_el else ""

            # Detect Australia
            is_australia = any(x in location.lower() for x in ["australia", "sydney", "melbourne", "brisbane", "perth", "adelaide"])

            # Build helper search URLs
            company_search = f"https://www.google.com/search?q={quote(company + ' ' + title + ' job listing')}"
            hm_search = f"https://www.google.com/search?q={quote(company + ' head of sales OR sales manager OR VP sales' + (' Australia' if is_australia else ''))}"

            jobs.append({
                "title": title,
                "company": company,
                "location": location,
                "country": "Australia" if is_australia else "Global",
                "australia_priority": "YES 🇦🇺" if is_australia else "No",
                "builtin_url": job_url,
                "company_listing_search": company_search,
                "hiring_manager_search": hm_search,
                "date_scraped": str(datetime.date.today()),
                "search_term": search_term,
                "status": "New"
            })

        except Exception as e:
            print(f"  Error parsing card: {e}")
            continue

    return jobs


def scrape_all():
    """Main scraper - runs all search terms, paginates, deduplicates"""
    all_jobs = []
    seen_urls = set()

    for term in SEARCH_TERMS:
        print(f"\n🔍 Searching: '{term}'")
        page = 1

        while True:
            print(f"  Page {page}...")
            html = search_builtin(term, page)

            if not html:
                break

            jobs = parse_jobs(html, term)

            if not jobs:
                print(f"  No more results for '{term}'")
                break

            # Deduplicate by URL
            new_jobs = []
            for job in jobs:
                if job["builtin_url"] not in seen_urls:
                    seen_urls.add(job["builtin_url"])
                    new_jobs.append(job)

            all_jobs.extend(new_jobs)
            print(f"  Found {len(new_jobs)} new jobs (total: {len(all_jobs)})")

            # Check if there's a next page
            soup = BeautifulSoup(html, "html.parser")
            next_btn = soup.find("a", {"aria-label": "Next"}) or \
                       soup.find("a", string=lambda x: x and "next" in x.lower())

            if not next_btn:
                break

            page += 1
            time.sleep(1.5)  # polite delay

        time.sleep(2)

    return all_jobs


def sort_and_export(jobs):
    """Sort with Australia first, export to CSV"""
    if not jobs:
        print("\n⚠️  No jobs found. builtin.com may require different selectors.")
        print("    Try running with a VPN or check if the site structure has changed.")
        return

    # Sort: Australia first, then rest
    sorted_jobs = sorted(jobs, key=lambda x: (0 if x["australia_priority"].startswith("YES") else 1, x["company"]))

    fieldnames = [
        "australia_priority", "title", "company", "location", "country",
        "builtin_url", "company_listing_search", "hiring_manager_search",
        "date_scraped", "status", "search_term"
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sorted_jobs)

    print(f"\n✅ Done! {len(sorted_jobs)} jobs exported to: {OUTPUT_FILE}")
    print(f"   🇦🇺 Australia jobs: {sum(1 for j in sorted_jobs if j['australia_priority'].startswith('YES'))}")
    print(f"   🌍 Global jobs: {sum(1 for j in sorted_jobs if not j['australia_priority'].startswith('YES'))}")
    print(f"\n📋 Next step: Import {OUTPUT_FILE} into Notion")
    print(f"   Columns ready: title, company, location, builtin URL, company search, hiring manager search, status")


# ─────────────────────────────────────────
# RUN
# ─────────────────────────────────────────

if __name__ == "__main__":
    print("🚀 BDR Job Scraper - builtin.com")
    print(f"   Date: {datetime.date.today()}")
    print(f"   Searching for: {', '.join(SEARCH_TERMS)}")
    print("=" * 50)

    jobs = scrape_all()
    sort_and_export(jobs)
