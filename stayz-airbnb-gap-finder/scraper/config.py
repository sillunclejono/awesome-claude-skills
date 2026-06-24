"""Central configuration for the Stayz-Airbnb Gap Finder scrapers and pipeline.

API keys and proxy credentials are read from environment variables so that no
secrets are ever committed to the repository. Copy `.env.example` to `.env` and
fill in your own values, or export the variables in your shell.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Credentials / runtime (read from environment, never hard-coded)
# ---------------------------------------------------------------------------

APIFY_TOKEN = os.environ.get("APIFY_TOKEN", "")
AIRDNA_API_KEY = os.environ.get("AIRDNA_API_KEY", "")

# Residential proxy used to get past Stayz/Vrbo (Akamai) anti-bot protection.
# Format: http://user:pass@host:port
PROXY_URL = os.environ.get("SCRAPER_PROXY_URL", "")

# When MOCK_MODE is truthy the scrapers emit deterministic synthetic data
# instead of hitting the live sites. This lets the full pipeline + dashboard be
# demonstrated end-to-end without credentials or network access.
MOCK_MODE = os.environ.get("GAPFINDER_MOCK_MODE", "1") not in ("0", "false", "False", "")


# ---------------------------------------------------------------------------
# Rate limiting / politeness
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RateLimit:
    requests_per_minute: int = 20
    min_delay_seconds: float = 1.5      # base delay between requests
    max_delay_seconds: float = 4.0      # jittered upper bound
    max_retries: int = 4
    backoff_base_seconds: float = 2.0   # exponential backoff: 2, 4, 8, 16


RATE_LIMIT = RateLimit()


# ---------------------------------------------------------------------------
# Region taxonomy (matches docs/PRD.md)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Region:
    id: str
    name: str
    priority: int            # rollout phase (1 = first)
    key_areas: list[str]
    # Approximate geographic centre + a bounding box used by the Airbnb scraper
    # to subdivide search areas (Airbnb caps results at 300 per query).
    center: tuple[float, float]
    bbox: tuple[float, float, float, float]  # (min_lat, min_lng, max_lat, max_lng)
    stayz_region_id: str = ""  # populated from a live Stayz search if known


REGIONS: dict[str, Region] = {
    "adelaide_metro": Region(
        id="adelaide_metro",
        name="Adelaide Metro",
        priority=1,
        key_areas=["CBD", "Glenelg", "North Adelaide", "Henley Beach", "Semaphore"],
        center=(-34.9285, 138.6007),
        bbox=(-35.05, 138.45, -34.78, 138.70),
    ),
    "adelaide_hills": Region(
        id="adelaide_hills",
        name="Adelaide Hills",
        priority=1,
        key_areas=["Hahndorf", "Stirling", "Mt Lofty", "Crafers", "Lobethal", "Woodside"],
        center=(-35.0270, 138.8000),
        bbox=(-35.15, 138.68, -34.85, 138.95),
    ),
    "barossa_valley": Region(
        id="barossa_valley",
        name="Barossa Valley",
        priority=2,
        key_areas=["Tanunda", "Angaston", "Nuriootpa", "Lyndoch", "Eden Valley"],
        center=(-34.5200, 138.9600),
        bbox=(-34.70, 138.80, -34.35, 139.15),
    ),
    "mclaren_vale_fleurieu": Region(
        id="mclaren_vale_fleurieu",
        name="McLaren Vale / Fleurieu",
        priority=2,
        key_areas=["McLaren Vale", "Victor Harbor", "Goolwa", "Willunga", "Normanville"],
        center=(-35.3500, 138.5400),
        bbox=(-35.60, 138.30, -35.10, 138.70),
    ),
    "yorke_peninsula": Region(
        id="yorke_peninsula",
        name="Yorke Peninsula",
        priority=3,
        key_areas=["Moonta", "Wallaroo", "Port Vincent", "Edithburgh", "Marion Bay"],
        center=(-34.9700, 137.6500),
        bbox=(-35.30, 136.90, -33.90, 138.10),
    ),
    "kangaroo_island": Region(
        id="kangaroo_island",
        name="Kangaroo Island",
        priority=3,
        key_areas=["Kingscote", "Penneshaw", "American River", "Vivonne Bay"],
        center=(-35.7700, 137.3500),
        bbox=(-36.10, 136.50, -35.55, 138.15),
    ),
    "limestone_coast": Region(
        id="limestone_coast",
        name="Limestone Coast",
        priority=3,
        key_areas=["Mt Gambier", "Robe", "Beachport", "Naracoorte", "Coonawarra"],
        center=(-37.0000, 140.4000),
        bbox=(-38.05, 139.70, -36.60, 140.85),
    ),
    "murray_river": Region(
        id="murray_river",
        name="Murray River",
        priority=4,
        key_areas=["Mannum", "Murray Bridge", "Renmark", "Loxton", "Berri"],
        center=(-34.3500, 139.7000),
        bbox=(-35.20, 139.20, -33.90, 141.00),
    ),
    "eyre_peninsula": Region(
        id="eyre_peninsula",
        name="Eyre Peninsula",
        priority=4,
        key_areas=["Port Lincoln", "Coffin Bay", "Ceduna", "Streaky Bay"],
        center=(-34.0000, 135.5000),
        bbox=(-35.00, 132.00, -32.00, 137.00),
    ),
    "flinders_ranges": Region(
        id="flinders_ranges",
        name="Flinders Ranges",
        priority=4,
        key_areas=["Wilpena", "Hawker", "Quorn", "Melrose", "Blinman"],
        center=(-31.8000, 138.6000),
        bbox=(-32.60, 138.00, -30.80, 139.20),
    ),
}


def regions_for_phase(max_priority: int) -> list[Region]:
    """Return regions at or below the given rollout phase, lowest phase first."""
    return sorted(
        (r for r in REGIONS.values() if r.priority <= max_priority),
        key=lambda r: (r.priority, r.name),
    )


# Phase 1 is the current focus: Adelaide Metro + Adelaide Hills.
ACTIVE_PHASE = int(os.environ.get("GAPFINDER_PHASE", "1"))


# Stayz search URL pattern (Vrbo/Expedia backend).
STAYZ_SEARCH_URL = "https://www.stayz.com.au/search?destination={destination}&regionId={region_id}"
