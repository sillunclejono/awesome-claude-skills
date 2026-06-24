"""Step 4 - Cross-platform matching.

Pairs Stayz listings with Airbnb listings within the same region using the
weighted fuzzy match defined in docs/PRD.md:

    geolocation proximity   40%   (listings within ~200m)
    bedroom/bathroom count  25%   (exact preferred)
    property-name similarity 20%  (SequenceMatcher / Levenshtein-style ratio)
    max guest capacity      15%   (exact or +/-1)

Confidence thresholds:
    >= 0.85          -> auto matched         (match_status = "both")
    0.60 - 0.84      -> flagged for review    (match_status = "both", needs_review)
    <  0.60          -> unmatched -> stayz_only / airbnb_only

Reads:  data/normalised/<region>.json
Writes: data/matched/<region>.json
"""

from __future__ import annotations

import json
import math
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IN_DIR = ROOT / "data" / "normalised"
OUT_DIR = ROOT / "data" / "matched"

W_GEO, W_BEDBATH, W_NAME, W_GUEST = 0.40, 0.25, 0.20, 0.15
AUTO_MATCH = 0.85
REVIEW_FLOOR = 0.60


def haversine_m(lat1, lng1, lat2, lng2) -> float:
    """Great-circle distance in metres."""
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _geo_score(a: dict, b: dict) -> float:
    if None in (a.get("latitude"), a.get("longitude"), b.get("latitude"), b.get("longitude")):
        return 0.0
    dist = haversine_m(a["latitude"], a["longitude"], b["latitude"], b["longitude"])
    # 0m -> 1.0, ~200m -> 0.6, >=500m -> 0.0
    return max(0.0, 1.0 - dist / 500.0)


def _count_score(x: int, y: int) -> float:
    if x == y:
        return 1.0
    if abs(x - y) == 1:
        return 0.5
    return 0.0


def _bedbath_score(a: dict, b: dict) -> float:
    return 0.6 * _count_score(a["bedrooms"], b["bedrooms"]) + 0.4 * _count_score(a["bathrooms"], b["bathrooms"])


def _name_score(a: dict, b: dict) -> float:
    return SequenceMatcher(None, a["property_name"].lower(), b["property_name"].lower()).ratio()


def _guest_score(a: dict, b: dict) -> float:
    if a["max_guests"] == b["max_guests"]:
        return 1.0
    if abs(a["max_guests"] - b["max_guests"]) == 1:
        return 0.7
    return 0.0


def confidence(stayz: dict, airbnb: dict) -> float:
    return round(
        W_GEO * _geo_score(stayz, airbnb)
        + W_BEDBATH * _bedbath_score(stayz, airbnb)
        + W_NAME * _name_score(stayz, airbnb)
        + W_GUEST * _guest_score(stayz, airbnb),
        4,
    )


def match_region(records: list[dict]) -> dict:
    """Mutate records in place with match fields. Returns a small summary."""
    stayz = [r for r in records if r["source"] == "stayz"]
    airbnb = [r for r in records if r["source"] == "airbnb"]

    # Score every candidate pair, then greedily assign best-first, one-to-one.
    pairs = []
    for s in stayz:
        for a in airbnb:
            c = confidence(s, a)
            if c >= REVIEW_FLOOR:
                pairs.append((c, s["id"], a["id"]))
    pairs.sort(reverse=True)

    by_id = {r["id"]: r for r in records}
    used: set[str] = set()
    matched = review = 0

    for c, sid, aid in pairs:
        if sid in used or aid in used:
            continue
        used.add(sid)
        used.add(aid)
        s, a = by_id[sid], by_id[aid]
        for left, right in ((s, a), (a, s)):
            left["match_status"] = "both"
            left["match_id"] = right["id"]
            left["match_confidence"] = c
            left["needs_review"] = c < AUTO_MATCH
        if c < AUTO_MATCH:
            review += 1
        else:
            matched += 1

    # Everything left unmatched gets the platform-only status (the gap signal).
    stayz_only = airbnb_only = 0
    for r in records:
        if r["id"] in used:
            continue
        r["match_status"] = "stayz_only" if r["source"] == "stayz" else "airbnb_only"
        r["needs_review"] = False
        if r["source"] == "stayz":
            stayz_only += 1
        else:
            airbnb_only += 1

    return {
        "auto_matched_pairs": matched,
        "review_pairs": review,
        "stayz_only": stayz_only,
        "airbnb_only": airbnb_only,
    }


def run() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    region_files = sorted(IN_DIR.glob("*.json")) if IN_DIR.exists() else []
    for path in region_files:
        records = json.loads(path.read_text())
        summary = match_region(records)
        (OUT_DIR / path.name).write_text(json.dumps(records, indent=2))
        print(f"[match] {path.stem}: {summary}")
    print(f"[match] done: {len(region_files)} region(s)")


if __name__ == "__main__":
    run()
