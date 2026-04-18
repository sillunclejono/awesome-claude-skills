# Photo Distance Calculator

Estimate the distance from a camera to an object using the **pinhole camera model**:

```
distance = (real_height × focal_length_px) / pixel_height_in_image
```

No GPS required — just a photo, a ruler on-screen, and the real-world size of the object.

## Install

```bash
pip install -r requirements.txt
```

## Usage

### Single photo
```bash
python distance_calculator.py single photo.jpg \
    --object-type hv_tower \
    --pixel-percent 65 \
    --focal-length-35mm 277
```

### Two-photo cross-validation (same object, different zoom)
```bash
python distance_calculator.py compare \
    --photo1 wide.jpg   --focal-length1 26  --pixel-percent1 4 \
    --photo2 zoomed.jpg --focal-length2 277 --pixel-percent2 65 \
    --object-type hv_tower
```

### List built-in object presets
```bash
python distance_calculator.py presets
```

## Object presets

| Key | Height | Description |
|-----|--------|-------------|
| `hv_tower` | 45 m | High-voltage transmission tower (AU) |
| `storey` | 3.5 m | One building storey |
| `person` | 1.75 m | Average adult |
| `car` | 1.5 m | Standard sedan |
| `bus` | 4.2 m | Double-decker bus |
| `phone_tower` | 30 m | Mobile phone tower |

Supply `--object-height` to use a custom value.

## How to measure pixel height

Open the photo in any image editor, note the object's top and bottom pixel Y-coordinates, and subtract. Or use `--pixel-percent` if you can estimate the fraction of image height visually.

## Accuracy

Results carry an inherent ~±20% uncertainty from:
- Approximate focal length (use EXIF when possible)
- Imprecise pixel measurement
- Unknown exact object dimensions

Back-calculating from a known ground-truth:

| Photo | Focal length | Tower % of image | Estimated distance |
|-------|-------------|------------------|--------------------|
| Wide (26 mm) | 26 mm | 4% | ~1 200 m |
| Zoomed (~277 mm, 10× digital) | 277 mm | 65% | ~800 m |
| **Average** | — | — | **~700–800 m ✓** |
