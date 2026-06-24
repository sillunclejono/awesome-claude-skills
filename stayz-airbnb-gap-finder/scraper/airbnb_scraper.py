"""Airbnb scraper.

Two modes:

* MOCK_MODE (default) -> deterministic synthetic listings.
* Live mode -> calls the Apify "Airbnb Scraper" actor. Airbnb caps search
  results at 300 per query, so live runs pass the region bounding box and let
  the actor subdivide by area + price range.

Output: data/raw/airbnb/<region_id>.json
"""

from __future__ import annotations

import json
from pathlib import Path

import config
from config import Region
import mockdata

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "airbnb"

# Public Apify actor id for the Airbnb scraper.
APIFY_ACTOR = "dtrungtin/airbnb-scraper"


def _save(region: Region, listings: list[dict]) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = RAW_DIR / f"{region.id}.json"
    out.write_text(json.dumps(listings, indent=2))
    print(f"[airbnb] {region.name}: wrote {len(listings)} raw listings -> {out}")
    return out


def scrape_region_mock(region: Region) -> list[dict]:
    _, airbnb = mockdata.generate_region(region)
    return airbnb


def scrape_region_live(region: Region) -> list[dict]:
    """Run the Apify Airbnb actor for a region's bounding box.

    Imports the Apify client lazily so MOCK_MODE needs no extra deps.
    """
    from apify_client import ApifyClient  # noqa: WPS433 (lazy import)

    if not config.APIFY_TOKEN:
        raise RuntimeError("Live Airbnb scraping needs APIFY_TOKEN to be set.")

    min_lat, min_lng, max_lat, max_lng = region.bbox
    client = ApifyClient(config.APIFY_TOKEN)
    run = client.actor(APIFY_ACTOR).call(run_input={
        "locationQuery": f"{region.name}, South Australia",
        "boundingBox": {
            "southwest": {"lat": min_lat, "lng": min_lng},
            "northeast": {"lat": max_lat, "lng": max_lng},
        },
        # The actor subdivides area + price ranges internally to beat the
        # 300-result cap per query.
        "splitByPriceRange": True,
        "currency": "AUD",
    })

    listings = list(client.dataset(run["defaultDatasetId"]).iterate_items())
    return listings


def run(phase: int | None = None) -> None:
    phase = phase if phase is not None else config.ACTIVE_PHASE
    regions = config.regions_for_phase(phase)
    mode = "MOCK" if config.MOCK_MODE else "LIVE"
    print(f"[airbnb] scraping {len(regions)} region(s) (phase<={phase}, mode={mode})")
    for region in regions:
        if config.MOCK_MODE:
            listings = scrape_region_mock(region)
        else:
            listings = scrape_region_live(region)
        _save(region, listings)


if __name__ == "__main__":
    run()
