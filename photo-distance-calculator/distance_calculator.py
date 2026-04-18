#!/usr/bin/env python3
"""
Photo Distance Calculator

Estimates the distance from the camera to an object in a photo using:
  - Known real-world height of the object
  - Measured pixel height of the object in the image
  - Camera focal length from EXIF metadata (or user-provided)

Uses the pinhole camera model:
    distance = (real_height × focal_length_px) / pixel_height
where:
    focal_length_px = (focal_length_35mm / 24) × image_height_px
    (24mm = 35mm film frame height)
"""

import sys
import math
import json
import argparse
from pathlib import Path

try:
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
except ImportError:
    print("PIL not found. Install with: pip install Pillow")
    sys.exit(1)


# ── Known object presets (real-world heights in metres) ──────────────────────
OBJECT_PRESETS = {
    "hv_tower":    {"label": "High-Voltage Transmission Tower (AU)",  "height": 45.0},
    "storey":      {"label": "One building storey",                    "height": 3.5},
    "person":      {"label": "Average adult person",                   "height": 1.75},
    "car":         {"label": "Standard sedan (height)",                "height": 1.5},
    "bus":         {"label": "Double-decker bus",                      "height": 4.2},
    "phone_tower": {"label": "Mobile phone tower",                     "height": 30.0},
}

# ── EXIF helpers ─────────────────────────────────────────────────────────────

def _rational_to_float(val):
    if isinstance(val, tuple) and len(val) == 2:
        return val[0] / val[1] if val[1] != 0 else 0
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def read_exif(image_path: str) -> dict:
    img = Image.open(image_path)
    raw = {}
    if hasattr(img, "_getexif") and img._getexif():
        for tag_id, value in img._getexif().items():
            tag = TAGS.get(tag_id, tag_id)
            raw[tag] = value
    return raw


def focal_length_mm(exif: dict):
    """Return actual focal length in mm (None if unavailable)."""
    return _rational_to_float(exif.get("FocalLength"))


def focal_length_35mm_equiv(exif: dict):
    """Return 35 mm-equivalent focal length (None if unavailable)."""
    val = exif.get("FocalLengthIn35mmFilm")
    if val:
        return float(val)
    return None


def image_dimensions(image_path: str):
    img = Image.open(image_path)
    return img.width, img.height


def gps_coords(exif: dict):
    """Return (lat, lon) tuple from EXIF GPS data, or None."""
    gps_info = exif.get("GPSInfo")
    if not gps_info:
        return None
    gps = {}
    for key, val in gps_info.items():
        gps[GPSTAGS.get(key, key)] = val

    def parse_dms(dms, ref):
        d = _rational_to_float(dms[0])
        m = _rational_to_float(dms[1])
        s = _rational_to_float(dms[2])
        decimal = d + m / 60 + s / 3600
        if ref in ("S", "W"):
            decimal = -decimal
        return decimal

    try:
        lat = parse_dms(gps["GPSLatitude"], gps.get("GPSLatitudeRef", "N"))
        lon = parse_dms(gps["GPSLongitude"], gps.get("GPSLongitudeRef", "E"))
        return lat, lon
    except (KeyError, TypeError):
        return None


# ── Core calculation ──────────────────────────────────────────────────────────

def calculate_distance(
    real_height_m: float,
    pixel_height: float,
    image_height_px: int,
    focal_length_35mm: float,
) -> float:
    """
    Pinhole camera model distance estimate.

    Args:
        real_height_m:    Known real height of the target object (metres).
        pixel_height:     Measured height of the object in the photo (pixels).
        image_height_px:  Total image height (pixels).
        focal_length_35mm: Focal length in 35 mm equivalent (mm).

    Returns:
        Estimated distance in metres.
    """
    if pixel_height <= 0:
        raise ValueError("pixel_height must be > 0")
    if focal_length_35mm <= 0:
        raise ValueError("focal_length_35mm must be > 0")

    # 35 mm film frame height = 24 mm
    f_px = (focal_length_35mm / 24.0) * image_height_px
    return (real_height_m * f_px) / pixel_height


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    """Distance between two GPS points in metres."""
    R = 6_371_000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ── Report helpers ────────────────────────────────────────────────────────────

def _fmt_distance(d: float) -> str:
    if d >= 1000:
        return f"{d:.0f} m  ({d/1000:.2f} km)"
    return f"{d:.0f} m"


def print_section(title: str):
    print(f"\n{'─'*60}")
    print(f"  {title}")
    print('─' * 60)


# ── Main entry points ─────────────────────────────────────────────────────────

def analyse_single(args):
    """Analyse one image and estimate distance to the target object."""
    print_section(f"Analysing: {args.photo}")

    exif = read_exif(args.photo)
    w, h = image_dimensions(args.photo)
    print(f"  Image size : {w} × {h} px")

    fl_actual = focal_length_mm(exif)
    fl_35 = args.focal_length_35mm or focal_length_35mm_equiv(exif)
    make  = exif.get("Make", "unknown")
    model = exif.get("Model", "unknown")
    print(f"  Camera     : {make} {model}")
    print(f"  Focal len  : {fl_actual} mm  (35 mm equiv: {fl_35} mm)")

    gps = gps_coords(exif)
    if gps:
        print(f"  GPS        : {gps[0]:.6f}, {gps[1]:.6f}")

    # Resolve real object height
    preset = OBJECT_PRESETS.get(args.object_type)
    real_h = args.object_height or (preset["height"] if preset else None)
    if real_h is None:
        print("\n  ERROR: provide --object-height or choose a valid --object-type")
        return

    label = preset["label"] if preset else "custom object"
    print(f"\n  Object     : {label}")
    print(f"  Real height: {real_h} m")

    if args.pixel_height:
        px_h = args.pixel_height
    else:
        pct = args.pixel_percent
        if pct is None:
            print("\n  Provide --pixel-height or --pixel-percent to calculate distance.")
            print(f"  Tip: measure the object height in pixels in your {w}×{h} image.")
            return
        px_h = (pct / 100.0) * h
        print(f"  Object spans {pct}% of image height → {px_h:.0f} px")

    if not fl_35:
        print("\n  ERROR: could not determine focal length. "
              "Provide --focal-length-35mm (e.g. 26 for standard iPhone wide, "
              "65 for telephoto).")
        return

    dist = calculate_distance(real_h, px_h, h, fl_35)
    print(f"\n  ✓ Estimated distance : {_fmt_distance(dist)}")

    # Uncertainty band ±20 %
    low, high = dist * 0.8, dist * 1.2
    print(f"    Uncertainty band   : {low:.0f} – {high:.0f} m  (±20%)")
    return dist


def analyse_two_photos(args):
    """
    Compare the same object in two photos (wide + zoomed) taken from the same
    spot, cross-validate, and report consensus distance.
    """
    print_section("Two-Photo Cross-Validation")

    results = []
    for path, fl_override, px_h_override, px_pct_override in [
        (args.photo1, args.focal_length1, args.pixel_height1, args.pixel_percent1),
        (args.photo2, args.focal_length2, args.pixel_height2, args.pixel_percent2),
    ]:
        exif = read_exif(path)
        w, h = image_dimensions(path)
        fl_35 = fl_override or focal_length_35mm_equiv(exif)
        make  = exif.get("Make", "?")
        model = exif.get("Model", "?")
        gps   = gps_coords(exif)

        preset = OBJECT_PRESETS.get(args.object_type)
        real_h = args.object_height or (preset["height"] if preset else None)

        print(f"\n  Photo : {path}")
        print(f"  Size  : {w} × {h} px  |  Camera: {make} {model}")
        print(f"  35mm FL: {fl_35} mm")
        if gps:
            print(f"  GPS   : {gps[0]:.6f}, {gps[1]:.6f}")

        if px_h_override:
            px_h = px_h_override
        elif px_pct_override:
            px_h = (px_pct_override / 100.0) * h
        else:
            print("  (no pixel measurement provided — skipping distance for this photo)")
            results.append(None)
            continue

        if fl_35 and real_h:
            d = calculate_distance(real_h, px_h, h, fl_35)
            print(f"  Object spans {px_h:.0f} px  →  distance: {_fmt_distance(d)}")
            results.append((d, gps))
        else:
            print("  Missing focal length or object height — skipping.")
            results.append(None)

    valid = [r for r in results if r is not None]
    if len(valid) == 2:
        d1, gps1 = valid[0]
        d2, gps2 = valid[1]
        avg = (d1 + d2) / 2
        spread = abs(d1 - d2) / avg * 100
        print_section("Consensus")
        print(f"  Photo 1 estimate : {_fmt_distance(d1)}")
        print(f"  Photo 2 estimate : {_fmt_distance(d2)}")
        print(f"  Average          : {_fmt_distance(avg)}")
        print(f"  Agreement        : ±{spread:.1f}%")

        if gps1 and gps2:
            gps_dist = haversine_m(*gps1, *gps2)
            print(f"\n  GPS distance between photo locations: {_fmt_distance(gps_dist)}")

        print(f"\n  ✓ Best estimate: {_fmt_distance(avg)}")
    elif len(valid) == 1:
        d, _ = valid[0]
        print_section("Result (single photo)")
        print(f"  ✓ Estimated distance : {_fmt_distance(d)}")


# ── CLI ───────────────────────────────────────────────────────────────────────

def build_parser():
    parser = argparse.ArgumentParser(
        description="Estimate distance to an object from a photo using the pinhole camera model.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples
--------
  # Single photo — tower spans ~70% of image height, telephoto lens
  python distance_calculator.py single photo2.jpg \\
      --object-type hv_tower --pixel-percent 70 --focal-length-35mm 65

  # Two photos cross-validation (same tower, wide + zoomed)
  python distance_calculator.py compare \\
      --photo1 wide.jpg  --focal-length1 26 --pixel-percent1 4 \\
      --photo2 zoom.jpg  --focal-length2 65 --pixel-percent2 70 \\
      --object-type hv_tower

  # List object presets
  python distance_calculator.py presets
""",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ── single ──
    sp = sub.add_parser("single", help="Analyse one photo")
    sp.add_argument("photo", help="Path to the photo")
    sp.add_argument("--object-type", default="hv_tower",
                    choices=list(OBJECT_PRESETS), help="Preset object type")
    sp.add_argument("--object-height", type=float, help="Override real height (m)")
    grp = sp.add_mutually_exclusive_group()
    grp.add_argument("--pixel-height", type=float, help="Object height in pixels")
    grp.add_argument("--pixel-percent", type=float,
                     help="Object height as %% of image height (0–100)")
    sp.add_argument("--focal-length-35mm", type=float,
                    help="35mm-equivalent focal length override (mm)")

    # ── compare ──
    cp = sub.add_parser("compare", help="Cross-validate with two photos")
    cp.add_argument("--photo1", required=True)
    cp.add_argument("--photo2", required=True)
    cp.add_argument("--object-type", default="hv_tower",
                    choices=list(OBJECT_PRESETS))
    cp.add_argument("--object-height", type=float)
    cp.add_argument("--focal-length1", type=float,
                    help="35mm-equiv focal length for photo 1")
    cp.add_argument("--focal-length2", type=float,
                    help="35mm-equiv focal length for photo 2")
    grp1 = cp.add_mutually_exclusive_group()
    grp1.add_argument("--pixel-height1", type=float)
    grp1.add_argument("--pixel-percent1", type=float)
    grp2 = cp.add_mutually_exclusive_group()
    grp2.add_argument("--pixel-height2", type=float)
    grp2.add_argument("--pixel-percent2", type=float)

    # ── presets ──
    sub.add_parser("presets", help="List available object presets")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "presets":
        print_section("Object Presets")
        for key, v in OBJECT_PRESETS.items():
            print(f"  {key:<14}  {v['height']:>5.1f} m  —  {v['label']}")
        return

    if args.command == "single":
        analyse_single(args)
    elif args.command == "compare":
        analyse_two_photos(args)


if __name__ == "__main__":
    main()
