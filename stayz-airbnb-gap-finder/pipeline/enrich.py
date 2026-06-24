"""Step 5 - Enrich Stayz-only ("gap") properties.

For every stayz_only listing we:
  * find the nearest comparable Airbnb listings in the same region
    (similar bedroom count, sorted by distance),
  * estimate the Airbnb nightly rate from those comps,
  * compute the pricing gap and an estimated annual revenue uplift, and
  * assign a 0-100 priority score for outreach.

Reads & writes: data/matched/<region>.json  (augments records in place)
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

from match import haversine_m

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "matched"

# Assumptions used for the revenue model (documented so they can be tuned).
ASSUMED_OCCUPANCY = 0.60          # ~219 booked nights / year
COMP_MAX_DISTANCE_M = 5000        # how far to look for comparable Airbnb stock
COMP_BEDROOM_TOLERANCE = 1        # +/- bedrooms considered comparable
MAX_COMPS = 5
FALLBACK_UPLIFT_PCT = 0.18        # if no comps, assume Airbnb ~18% higher


def _comps_for(gap: dict, airbnb: list[dict]) -> list[dict]:
    out = []
    for a in airbnb:
        if abs(a["bedrooms"] - gap["bedrooms"]) > COMP_BEDROOM_TOLERANCE:
            continue
        if None in (gap.get("latitude"), a.get("latitude")):
            continue
        dist = haversine_m(gap["latitude"], gap["longitude"], a["latitude"], a["longitude"])
        if dist <= COMP_MAX_DISTANCE_M:
            out.append((dist, a))
    out.sort(key=lambda t: t[0])
    return [
        {
            "id": a["id"],
            "property_name": a["property_name"],
            "suburb": a["suburb"],
            "bedrooms": a["bedrooms"],
            "nightly_rate_aud": a["nightly_rate_aud"],
            "rating": a["rating"],
            "review_count": a["review_count"],
            "source_url": a["source_url"],
            "distance_m": round(dist),
        }
        for dist, a in out[:MAX_COMPS]
    ]


def _priority_score(gap: dict) -> int:
    """0-100. Weighted: revenue opportunity, property quality, region focus."""
    uplift = gap.get("estimated_annual_revenue_uplift_aud", 0) or 0
    # Revenue component (0-60): full marks at ~$25k/yr uplift.
    rev = min(60.0, uplift / 25000 * 60)
    # Quality component (0-25): rating + review volume.
    rating = gap.get("rating") or 4.0
    reviews = gap.get("review_count") or 0
    quality = (max(0.0, (rating - 3.5)) / 1.5) * 15 + min(10.0, reviews / 100 * 10)
    # Region focus (0-15): Phase 1 regions prioritised.
    focus = 15 if gap.get("region_id") in ("adelaide_metro", "adelaide_hills") else 8
    return int(round(min(100.0, rev + quality + focus)))


def enrich_region(records: list[dict]) -> int:
    airbnb = [r for r in records if r["source"] == "airbnb"]
    region_airbnb_rates = [a["nightly_rate_aud"] for a in airbnb if a["nightly_rate_aud"] > 0]
    region_median = statistics.median(region_airbnb_rates) if region_airbnb_rates else 0

    enriched = 0
    for gap in records:
        if gap["match_status"] != "stayz_only":
            continue
        comps = _comps_for(gap, airbnb)
        if comps:
            est_rate = round(statistics.median(c["nightly_rate_aud"] for c in comps), 2)
            comp_basis = "comps"
        elif region_median:
            est_rate = round(region_median, 2)
            comp_basis = "region_median"
        else:
            est_rate = round(gap["nightly_rate_aud"] * (1 + FALLBACK_UPLIFT_PCT), 2)
            comp_basis = "fallback_pct"

        stayz_rate = gap["nightly_rate_aud"]
        gap_aud = round(est_rate - stayz_rate, 2)
        gap_pct = round((gap_aud / stayz_rate) * 100, 1) if stayz_rate else 0.0
        booked_nights = round(365 * ASSUMED_OCCUPANCY)
        annual_uplift = round(max(0.0, gap_aud) * booked_nights, 2)

        gap.update({
            "comps": comps,
            "comp_count": len(comps),
            "comp_basis": comp_basis,
            "estimated_airbnb_rate_aud": est_rate,
            "pricing_gap_aud": gap_aud,
            "pricing_gap_pct": gap_pct,
            "assumed_occupancy": ASSUMED_OCCUPANCY,
            "estimated_annual_revenue_uplift_aud": annual_uplift,
        })
        gap["priority_score"] = _priority_score(gap)
        enriched += 1
    return enriched


def run() -> None:
    region_files = sorted(DIR.glob("*.json")) if DIR.exists() else []
    total = 0
    for path in region_files:
        records = json.loads(path.read_text())
        n = enrich_region(records)
        path.write_text(json.dumps(records, indent=2))
        total += n
        print(f"[enrich] {path.stem}: enriched {n} gap properties")
    print(f"[enrich] done: {total} gap properties across {len(region_files)} region(s)")


if __name__ == "__main__":
    run()
