"""Deterministic synthetic-listing generator used in MOCK_MODE.

The generator builds a hidden "ground truth" pool of real-world properties per
region. Each property is then probabilistically published to Stayz, Airbnb, or
both. The two scrapers emit their platform's *distinct* raw shape (different
field names, nested price objects, etc.) so the normalisation step has real
work to do, and the matching step has genuine cross-platform pairs to find.

Stayz-only properties are the "gap" opportunities the whole tool is about, so
the generator intentionally biases the pool towards them.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from config import Region


PROPERTY_TYPES = ["House", "Apartment", "Cabin", "Cottage", "Townhouse", "Bungalow", "Studio"]

NAME_PREFIXES = ["Seaside", "Hilltop", "The Old", "Vintage", "Sunny", "Tranquil", "Coastal",
                 "Heritage", "Cosy", "Riverside", "Garden", "Cliffside", "The", "Little"]
NAME_NOUNS = ["Retreat", "Cottage", "Escape", "Hideaway", "Haven", "House", "Villa", "Shack",
              "Lodge", "Nook", "Bungalow", "Stay", "Rest", "Quarters"]

AMENITIES_POOL = ["WiFi", "Air conditioning", "Heating", "Kitchen", "Free parking", "Pool",
                  "Hot tub", "Pet friendly", "Washer", "BBQ", "Fireplace", "Ocean view",
                  "EV charger", "Dishwasher", "Garden"]

# Per-region suburb -> approximate (lat, lng) anchors for plausible geolocation.
REGION_SUBURBS: dict[str, dict[str, tuple[float, float]]] = {
    "adelaide_metro": {
        "Adelaide CBD": (-34.9285, 138.6007),
        "Glenelg": (-34.9805, 138.5145),
        "North Adelaide": (-34.9066, 138.5945),
        "Henley Beach": (-34.9190, 138.4930),
        "Semaphore": (-34.8390, 138.4830),
    },
    "adelaide_hills": {
        "Hahndorf": (-35.0270, 138.8090),
        "Stirling": (-35.0030, 138.7190),
        "Mount Lofty": (-34.9760, 138.7090),
        "Crafers": (-34.9930, 138.7050),
        "Lobethal": (-34.9020, 138.8720),
        "Woodside": (-34.9670, 138.8770),
    },
}

# Rough average nightly base rate (AUD) per region, used to anchor pricing.
REGION_BASE_RATE = {
    "adelaide_metro": 215,
    "adelaide_hills": 245,
}


@dataclass
class GroundTruthProperty:
    name: str
    property_type: str
    region_id: str
    suburb: str
    latitude: float
    longitude: float
    bedrooms: int
    bathrooms: int
    max_guests: int
    base_rate: int          # the property's "true" nightly value
    rating: float
    review_count: int
    amenities: list[str]
    host_name: str
    on_stayz: bool
    on_airbnb: bool


def _gen_name(rng: random.Random) -> str:
    return f"{rng.choice(NAME_PREFIXES)} {rng.choice(NAME_NOUNS)}"


def _ground_truth(region: Region, rng: random.Random, count: int) -> list[GroundTruthProperty]:
    suburbs = REGION_SUBURBS[region.id]
    base = REGION_BASE_RATE[region.id]
    props: list[GroundTruthProperty] = []

    for _ in range(count):
        suburb, (slat, slng) = rng.choice(list(suburbs.items()))
        # jitter within ~1.5km of the suburb anchor
        lat = round(slat + rng.uniform(-0.012, 0.012), 6)
        lng = round(slng + rng.uniform(-0.012, 0.012), 6)
        bedrooms = rng.choices([1, 2, 3, 4, 5], weights=[10, 30, 35, 18, 7])[0]
        bathrooms = max(1, min(bedrooms, rng.choice([1, 1, 2, 2, 3])))
        max_guests = bedrooms * 2 + rng.choice([0, 0, 1, 2])
        rate = int(base + (bedrooms - 2) * 55 + rng.uniform(-40, 60))

        # Publication mix, biased towards Stayz-only (the opportunity).
        roll = rng.random()
        if roll < 0.45:           # Stayz only  -> the gap
            on_stayz, on_airbnb = True, False
        elif roll < 0.75:         # both platforms
            on_stayz, on_airbnb = True, True
        else:                     # Airbnb only
            on_stayz, on_airbnb = False, True

        props.append(GroundTruthProperty(
            name=_gen_name(rng),
            property_type=rng.choice(PROPERTY_TYPES),
            region_id=region.id,
            suburb=suburb,
            latitude=lat,
            longitude=lng,
            bedrooms=bedrooms,
            bathrooms=bathrooms,
            max_guests=max_guests,
            base_rate=max(95, rate),
            rating=round(rng.uniform(4.0, 5.0), 2),
            review_count=rng.randint(0, 180),
            amenities=sorted(rng.sample(AMENITIES_POOL, rng.randint(4, 9))),
            host_name=rng.choice(["Margaret", "Geoff", "Sue", "David", "Helen", "Trevor",
                                   "Barbara", "Ron", "Julie", "Ken", "Dawn", "Brian"]) + " "
                      + rng.choice(["W.", "T.", "M.", "S.", "H.", "B.", "C.", "P."]),
            on_stayz=on_stayz,
            on_airbnb=on_airbnb,
        ))
    return props


def _stayz_raw(p: GroundTruthProperty, idx: int) -> dict:
    """Emit a property in Stayz/Vrbo-flavoured raw shape."""
    # Stayz typically lists slightly lower than Airbnb for comparable stock.
    rate = int(p.base_rate * 0.88)
    return {
        "listingId": f"sz-{p.region_id}-{idx:04d}",
        "headline": p.name,
        "propertyType": p.property_type.lower(),
        "geoCode": {"latitude": p.latitude, "longitude": p.longitude},
        "address": {"city": p.suburb, "stateProvinceCode": "SA", "country": "AU"},
        "bedrooms": p.bedrooms,
        "bathrooms": p.bathrooms,
        "sleeps": p.max_guests,
        "priceSummary": {"averagePerNight": {"amount": rate, "currency": "AUD"}},
        "reviewScore": round(p.rating * 2, 1),   # Stayz uses a /10 scale
        "reviewCount": p.review_count,
        "spaceAmenities": p.amenities,
        "host": {"displayName": p.host_name},
        "detailPageUrl": f"https://www.stayz.com.au/holiday-rental/p{abs(hash(p.name)) % 9000000 + 1000000}",
    }


def _airbnb_raw(p: GroundTruthProperty, idx: int) -> dict:
    """Emit a property in Airbnb-scraper-flavoured raw shape."""
    # Airbnb comparable rate trends 15-30% higher than Stayz for like stock.
    rate = int(p.base_rate * 1.0)
    return {
        "id": f"ab-{p.region_id}-{idx:04d}",
        "name": p.name,
        "roomType": "Entire home/apt",
        "propertyType": p.property_type,
        "lat": p.latitude,
        "lng": p.longitude,
        "city": p.suburb,
        "state": "South Australia",
        "bedrooms": p.bedrooms,
        "bathrooms": p.bathrooms,
        "persons": p.max_guests,
        "pricing": {"rate": {"amount": rate, "currency": "AUD"}},
        "rating": p.rating,
        "reviewsCount": p.review_count,
        "amenities": p.amenities,
        "host": {"name": p.host_name},
        "url": f"https://www.airbnb.com.au/rooms/{abs(hash(p.name + 'ab')) % 90000000 + 10000000}",
    }


def generate_region(region: Region, count: int = 40, seed: int | None = None):
    """Return (stayz_raw_listings, airbnb_raw_listings) for a region.

    The same ground-truth property published to both platforms produces a
    matching pair (with small, realistic discrepancies) so the matcher has
    genuine cross-platform links to discover.
    """
    rng = random.Random(seed if seed is not None else hash(region.id) & 0xFFFFFFFF)
    truth = _ground_truth(region, rng, count)

    stayz, airbnb = [], []
    for i, p in enumerate(truth):
        if p.on_stayz:
            stayz.append(_stayz_raw(p, i))
        if p.on_airbnb:
            airbnb.append(_airbnb_raw(p, i))
    return stayz, airbnb
