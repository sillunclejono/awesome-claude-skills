"""Step 3 - Normalise raw Stayz/Airbnb listings into the unified schema.

Reads:  data/raw/stayz/<region>.json, data/raw/airbnb/<region>.json
Writes: data/normalised/<region>.json   (combined list of both sources)

The unified schema is documented in docs/PRD.md ("Schema: Unified Listing
Record"). match_status / match_id / match_confidence are populated later by
the matching step; they are initialised here.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_STAYZ = ROOT / "data" / "raw" / "stayz"
RAW_AIRBNB = ROOT / "data" / "raw" / "airbnb"
OUT_DIR = ROOT / "data" / "normalised"

# Region id -> human readable name (kept here so the pipeline has no hard
# dependency on the scraper package).
REGION_NAMES = {
    "adelaide_metro": "Adelaide Metro",
    "adelaide_hills": "Adelaide Hills",
    "barossa_valley": "Barossa Valley",
    "mclaren_vale_fleurieu": "McLaren Vale / Fleurieu",
    "yorke_peninsula": "Yorke Peninsula",
    "kangaroo_island": "Kangaroo Island",
    "limestone_coast": "Limestone Coast",
    "murray_river": "Murray River",
    "eyre_peninsula": "Eyre Peninsula",
    "flinders_ranges": "Flinders Ranges",
}


def _internal_id(source: str, source_id: str) -> str:
    return "gf_" + hashlib.sha1(f"{source}:{source_id}".encode()).hexdigest()[:16]


def _blank_match_fields() -> dict:
    return {"match_status": "unmatched", "match_id": None, "match_confidence": 0.0}


def _num(value, default=0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def normalise_stayz(raw: dict, region_id: str, scraped_at: str) -> dict:
    geo = raw.get("geoCode", {}) or {}
    addr = raw.get("address", {}) or {}
    price = ((raw.get("priceSummary", {}) or {}).get("averagePerNight", {}) or {})
    source_id = str(raw.get("listingId", ""))
    return {
        "id": _internal_id("stayz", source_id),
        "source": "stayz",
        "source_id": source_id,
        "source_url": raw.get("detailPageUrl", ""),
        "property_name": raw.get("headline", ""),
        "property_type": (raw.get("propertyType") or "").title(),
        "region": REGION_NAMES.get(region_id, region_id),
        "region_id": region_id,
        "suburb": addr.get("city", ""),
        "state": "SA",
        "latitude": _num(geo.get("latitude"), None),
        "longitude": _num(geo.get("longitude"), None),
        "bedrooms": int(_num(raw.get("bedrooms"))),
        "bathrooms": int(_num(raw.get("bathrooms"))),
        "max_guests": int(_num(raw.get("sleeps"))),
        "nightly_rate_aud": round(_num(price.get("amount")), 2),
        # Stayz uses a /10 review scale; convert to the /5 scale Airbnb uses.
        "rating": round(_num(raw.get("reviewScore")) / 2, 2) if raw.get("reviewScore") else None,
        "review_count": int(_num(raw.get("reviewCount"))),
        "amenities": raw.get("spaceAmenities", []) or [],
        "host_name": (raw.get("host", {}) or {}).get("displayName", ""),
        "host_contact": "",
        "scraped_at": scraped_at,
        **_blank_match_fields(),
    }


def normalise_airbnb(raw: dict, region_id: str, scraped_at: str) -> dict:
    price = ((raw.get("pricing", {}) or {}).get("rate", {}) or {})
    source_id = str(raw.get("id", ""))
    return {
        "id": _internal_id("airbnb", source_id),
        "source": "airbnb",
        "source_id": source_id,
        "source_url": raw.get("url", ""),
        "property_name": raw.get("name", ""),
        "property_type": raw.get("propertyType", ""),
        "region": REGION_NAMES.get(region_id, region_id),
        "region_id": region_id,
        "suburb": raw.get("city", ""),
        "state": "SA",
        "latitude": _num(raw.get("lat"), None),
        "longitude": _num(raw.get("lng"), None),
        "bedrooms": int(_num(raw.get("bedrooms"))),
        "bathrooms": int(_num(raw.get("bathrooms"))),
        "max_guests": int(_num(raw.get("persons"))),
        "nightly_rate_aud": round(_num(price.get("amount")), 2),
        "rating": round(_num(raw.get("rating")), 2) if raw.get("rating") else None,
        "review_count": int(_num(raw.get("reviewsCount"))),
        "amenities": raw.get("amenities", []) or [],
        "host_name": (raw.get("host", {}) or {}).get("name", ""),
        "host_contact": "",
        "scraped_at": scraped_at,
        **_blank_match_fields(),
    }


def _load(path: Path) -> list[dict]:
    return json.loads(path.read_text()) if path.exists() else []


def normalise_region(region_id: str, scraped_at: str) -> list[dict]:
    records: list[dict] = []
    for raw in _load(RAW_STAYZ / f"{region_id}.json"):
        records.append(normalise_stayz(raw, region_id, scraped_at))
    for raw in _load(RAW_AIRBNB / f"{region_id}.json"):
        records.append(normalise_airbnb(raw, region_id, scraped_at))
    return records


def discover_regions() -> list[str]:
    ids = set()
    for d in (RAW_STAYZ, RAW_AIRBNB):
        if d.exists():
            ids.update(p.stem for p in d.glob("*.json"))
    return sorted(ids)


def run() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scraped_at = datetime.now(timezone.utc).isoformat()
    regions = discover_regions()
    total = 0
    for region_id in regions:
        records = normalise_region(region_id, scraped_at)
        (OUT_DIR / f"{region_id}.json").write_text(json.dumps(records, indent=2))
        total += len(records)
        print(f"[normalise] {region_id}: {len(records)} records")
    print(f"[normalise] done: {total} records across {len(regions)} region(s)")


if __name__ == "__main__":
    run()
