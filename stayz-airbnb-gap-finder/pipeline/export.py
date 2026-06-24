"""Step 6 - Export dashboard-ready data + CSV prospect list.

Reads:  data/matched/<region>.json   (normalised + matched + enriched)
Writes: data/exports/regions.json    region summary cards + map data
        data/exports/gaps.json       all stayz_only gap properties (enriched)
        data/exports/listings.json   light listing index (for the map)
        data/exports/prospects.csv   prospect list, highest priority first
        dashboard/src/data/*.json    same JSON, copied for the React app
"""

from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATCHED = ROOT / "data" / "matched"
EXPORTS = ROOT / "data" / "exports"
DASH_DATA = ROOT / "dashboard" / "src" / "data"

# Region centres + opportunity-density colour buckets are derived at runtime,
# but we keep map centres here so export has no scraper dependency.
REGION_CENTERS = {
    "adelaide_metro": [-34.9285, 138.6007],
    "adelaide_hills": [-35.0270, 138.8000],
    "barossa_valley": [-34.5200, 138.9600],
    "mclaren_vale_fleurieu": [-35.3500, 138.5400],
    "yorke_peninsula": [-34.9700, 137.6500],
    "kangaroo_island": [-35.7700, 137.3500],
    "limestone_coast": [-37.0000, 140.4000],
    "murray_river": [-34.3500, 139.7000],
    "eyre_peninsula": [-34.0000, 135.5000],
    "flinders_ranges": [-31.8000, 138.6000],
}


def _load_all() -> dict[str, list[dict]]:
    out = {}
    for path in sorted(MATCHED.glob("*.json")):
        out[path.stem] = json.loads(path.read_text())
    return out


def _avg(values: list[float]) -> float:
    return round(statistics.mean(values), 2) if values else 0.0


def build_region_summary(region_id: str, records: list[dict]) -> dict:
    stayz = [r for r in records if r["source"] == "stayz"]
    airbnb = [r for r in records if r["source"] == "airbnb"]
    gaps = [r for r in records if r["match_status"] == "stayz_only"]
    both = [r for r in records if r["match_status"] == "both" and r["source"] == "stayz"]

    stayz_rates = [r["nightly_rate_aud"] for r in stayz if r["nightly_rate_aud"] > 0]
    airbnb_rates = [r["nightly_rate_aud"] for r in airbnb if r["nightly_rate_aud"] > 0]
    avg_stayz = _avg(stayz_rates)
    avg_airbnb = _avg(airbnb_rates)

    total_uplift = round(sum(g.get("estimated_annual_revenue_uplift_aud", 0) for g in gaps), 2)

    return {
        "region_id": region_id,
        "region": records[0]["region"] if records else region_id,
        "center": REGION_CENTERS.get(region_id, [-34.9, 138.6]),
        "total_stayz": len(stayz),
        "total_airbnb": len(airbnb),
        "stayz_only_count": len(gaps),
        "both_count": len(both),
        "avg_stayz_rate_aud": avg_stayz,
        "avg_airbnb_rate_aud": avg_airbnb,
        "avg_rate_differential_aud": round(avg_airbnb - avg_stayz, 2),
        "avg_rate_differential_pct": round((avg_airbnb - avg_stayz) / avg_stayz * 100, 1) if avg_stayz else 0.0,
        "estimated_revenue_uplift_aud": total_uplift,
    }


def _gap_record(region_id: str, region_name: str, g: dict) -> dict:
    """Trim a gap property to the fields the dashboard needs."""
    keep = [
        "id", "source_id", "source_url", "property_name", "property_type",
        "suburb", "latitude", "longitude", "bedrooms", "bathrooms", "max_guests",
        "nightly_rate_aud", "rating", "review_count", "amenities", "host_name",
        "comps", "comp_count", "comp_basis", "estimated_airbnb_rate_aud",
        "pricing_gap_aud", "pricing_gap_pct", "assumed_occupancy",
        "estimated_annual_revenue_uplift_aud", "priority_score",
    ]
    rec = {k: g.get(k) for k in keep}
    rec["region_id"] = region_id
    rec["region"] = region_name
    return rec


def run() -> None:
    EXPORTS.mkdir(parents=True, exist_ok=True)
    DASH_DATA.mkdir(parents=True, exist_ok=True)

    by_region = _load_all()
    regions_summary = []
    all_gaps = []
    listing_index = []

    for region_id, records in by_region.items():
        region_name = records[0]["region"] if records else region_id
        regions_summary.append(build_region_summary(region_id, records))
        for r in records:
            listing_index.append({
                "id": r["id"], "source": r["source"], "region_id": region_id,
                "suburb": r["suburb"], "latitude": r["latitude"], "longitude": r["longitude"],
                "match_status": r["match_status"], "nightly_rate_aud": r["nightly_rate_aud"],
                "property_name": r["property_name"],
            })
        for g in records:
            if g["match_status"] == "stayz_only":
                all_gaps.append(_gap_record(region_id, region_name, g))

    all_gaps.sort(key=lambda g: g.get("priority_score", 0), reverse=True)
    regions_summary.sort(key=lambda r: r["estimated_revenue_uplift_aud"], reverse=True)

    payloads = {
        "regions.json": regions_summary,
        "gaps.json": all_gaps,
        "listings.json": listing_index,
    }
    for name, payload in payloads.items():
        text = json.dumps(payload, indent=2)
        (EXPORTS / name).write_text(text)
        (DASH_DATA / name).write_text(text)

    _write_prospects_csv(all_gaps)

    print(f"[export] {len(regions_summary)} region(s), {len(all_gaps)} gap properties, "
          f"{len(listing_index)} listings")
    print(f"[export] dashboard data -> {DASH_DATA}")


def _write_prospects_csv(gaps: list[dict]) -> None:
    cols = [
        "priority_score", "property_name", "region", "suburb", "property_type",
        "bedrooms", "max_guests", "nightly_rate_aud", "estimated_airbnb_rate_aud",
        "pricing_gap_aud", "pricing_gap_pct", "estimated_annual_revenue_uplift_aud",
        "host_name", "review_count", "rating", "source_url",
    ]
    path = EXPORTS / "prospects.csv"
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        for g in gaps:
            writer.writerow(g)
    print(f"[export] prospect list -> {path}")


if __name__ == "__main__":
    run()
