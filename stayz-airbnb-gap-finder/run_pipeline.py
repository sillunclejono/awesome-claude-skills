#!/usr/bin/env python3
"""Run the full Gap Finder pipeline end-to-end.

    python run_pipeline.py            # scrape (MOCK by default) -> export
    GAPFINDER_MOCK_MODE=0 python run_pipeline.py   # live scrape (needs creds)

Steps: scrape Stayz -> scrape Airbnb -> normalise -> match -> enrich -> export.
Each step is also runnable standalone (e.g. `python pipeline/match.py`).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "pipeline"))

import stayz_scraper          # noqa: E402
import airbnb_scraper         # noqa: E402
import normalise              # noqa: E402
import match                  # noqa: E402
import enrich                 # noqa: E402
import export                 # noqa: E402


def main() -> None:
    print("=" * 60)
    print("Stayz-Airbnb Gap Finder - pipeline run")
    print("=" * 60)
    stayz_scraper.run()
    airbnb_scraper.run()
    normalise.run()
    match.run()
    enrich.run()
    export.run()
    print("=" * 60)
    print("Done. Dashboard data written to dashboard/src/data/.")
    print("Prospect CSV at data/exports/prospects.csv")
    print("=" * 60)


if __name__ == "__main__":
    main()
