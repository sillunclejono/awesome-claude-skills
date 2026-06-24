"""Stayz (Vrbo/Expedia backend) scraper.

Two modes:

* MOCK_MODE (default) -> emits deterministic synthetic listings so the rest of
  the pipeline and the dashboard can be demonstrated without credentials.
* Live mode -> a Playwright-based scraper scaffold. Stayz sits behind Akamai
  with JS challenges, so live scraping requires a residential proxy
  (SCRAPER_PROXY_URL) and realistic pacing. The selectors below are indicative
  and will need maintenance as the site changes.

Output: data/raw/stayz/<region_id>.json
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import config
from config import REGIONS, Region, RATE_LIMIT
import mockdata

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "stayz"


def _save(region: Region, listings: list[dict]) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = RAW_DIR / f"{region.id}.json"
    out.write_text(json.dumps(listings, indent=2))
    print(f"[stayz] {region.name}: wrote {len(listings)} raw listings -> {out}")
    return out


def scrape_region_mock(region: Region) -> list[dict]:
    stayz, _ = mockdata.generate_region(region)
    return stayz


def scrape_region_live(region: Region) -> list[dict]:
    """Playwright scaffold for live Stayz scraping.

    Imports Playwright lazily so MOCK_MODE has zero extra dependencies.
    """
    from playwright.sync_api import sync_playwright  # noqa: WPS433 (lazy import)

    if not config.PROXY_URL:
        raise RuntimeError(
            "Live Stayz scraping needs a residential proxy. Set SCRAPER_PROXY_URL "
            "(Stayz/Vrbo is protected by Akamai and will block datacentre IPs)."
        )

    listings: list[dict] = []
    url = config.STAYZ_SEARCH_URL.format(
        destination=region.name.replace(" ", "+"),
        region_id=region.stayz_region_id,
    )

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            proxy={"server": config.PROXY_URL},
        )
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")

        # Paginate through results, respecting rate limits.
        while True:
            page.wait_for_selector("[data-stid='property-listing']", timeout=30_000)
            cards = page.query_selector_all("[data-stid='property-listing']")
            for card in cards:
                # NOTE: selectors are indicative; verify against live DOM.
                listings.append(_parse_card(card))

            next_btn = page.query_selector("[data-stid='next-page']")
            if not next_btn or next_btn.is_disabled():
                break
            next_btn.click()
            time.sleep(RATE_LIMIT.min_delay_seconds)

        browser.close()
    return listings


def _parse_card(card) -> dict:  # pragma: no cover - depends on live DOM
    """Extract a raw listing dict from a Stayz search result card."""
    return {
        "listingId": card.get_attribute("data-listing-id"),
        "headline": (card.query_selector("h3") or _Empty()).inner_text(),
        "detailPageUrl": (card.query_selector("a") or _Empty()).get_attribute("href"),
        # ... remaining fields parsed from the card / detail page ...
    }


class _Empty:  # pragma: no cover
    def inner_text(self):
        return ""

    def get_attribute(self, _):
        return ""


def run(phase: int | None = None) -> None:
    phase = phase if phase is not None else config.ACTIVE_PHASE
    regions = config.regions_for_phase(phase)
    mode = "MOCK" if config.MOCK_MODE else "LIVE"
    print(f"[stayz] scraping {len(regions)} region(s) (phase<={phase}, mode={mode})")
    for region in regions:
        if config.MOCK_MODE:
            listings = scrape_region_mock(region)
        else:
            listings = scrape_region_live(region)
        _save(region, listings)


if __name__ == "__main__":
    run()
