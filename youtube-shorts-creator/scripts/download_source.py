#!/usr/bin/env python3
"""Download a source video for the youtube-shorts-creator pipeline.

Wraps yt-dlp. Picks 1080p (or best <=1080p) MP4 by default so the vertical
crop has enough pixels. Writes the video and a sidecar info.json that
downstream scripts use to name and tag clips.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def ensure_yt_dlp() -> None:
    if shutil.which("yt-dlp"):
        return
    print("yt-dlp not found. Installing...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet", "--break-system-packages", "yt-dlp"],
        check=True,
    )


def ensure_ffmpeg() -> None:
    if shutil.which("ffmpeg"):
        return
    sys.exit(
        "ffmpeg is required but not found. Install it:\n"
        "  Debian/Ubuntu: sudo apt-get install -y ffmpeg\n"
        "  macOS:         brew install ffmpeg"
    )


def download(url: str, output_dir: Path, max_height: int) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)

    fmt = (
        f"bestvideo[height<={max_height}][ext=mp4]+bestaudio[ext=m4a]/"
        f"best[height<={max_height}][ext=mp4]/best"
    )

    out_template = str(output_dir / "%(title).80s.%(ext)s")

    cmd = [
        "yt-dlp",
        "--no-playlist",
        "-f", fmt,
        "--merge-output-format", "mp4",
        "-o", out_template,
        "--write-info-json",
        "--print", "after_move:filepath",
    ]
    # Sandboxed environments often route through a TLS-inspecting egress proxy
    # whose root cert isn't in certifi's bundle. Honor SSL_CERT_FILE if set;
    # otherwise let yt-dlp accept the proxy chain.
    ca_file = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    if ca_file and Path(ca_file).exists():
        cmd += ["--ca-certificate", ca_file]
    else:
        cmd += ["--no-check-certificates"]
    cmd.append(url)

    print(f"Downloading {url} (<= {max_height}p) to {output_dir}")
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    filepath = result.stdout.strip().splitlines()[-1]

    info_json_path = Path(filepath).with_suffix("").with_suffix(".info.json")
    info = {}
    if info_json_path.exists():
        info = json.loads(info_json_path.read_text())

    summary = {
        "filepath": filepath,
        "title": info.get("title"),
        "uploader": info.get("uploader"),
        "duration_seconds": info.get("duration"),
        "source_url": url,
        "width": info.get("width"),
        "height": info.get("height"),
    }
    (output_dir / "info.json").write_text(json.dumps(summary, indent=2))
    print(f"\n✅ Downloaded: {filepath}")
    print(f"   {summary['title']} ({summary['duration_seconds']}s)")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Source URL (YouTube, Vimeo, Loom, direct mp4, ...)")
    parser.add_argument(
        "-o", "--output",
        default="/mnt/user-data/outputs/_source",
        help="Output directory (default: /mnt/user-data/outputs/_source)",
    )
    parser.add_argument(
        "--max-height",
        type=int,
        default=1080,
        help="Max source resolution (default: 1080). Higher = better crop quality, slower download.",
    )
    args = parser.parse_args()

    ensure_yt_dlp()
    ensure_ffmpeg()
    download(args.url, Path(args.output), args.max_height)


if __name__ == "__main__":
    main()
