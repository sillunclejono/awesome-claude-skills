#!/usr/bin/env python3
"""Cut, reframe, and caption a single vertical short.

Reads the source video + word-level transcript, extracts [start, end],
reframes to 9:16, and burns TikTok-style word-highlighted captions.

Output: <output>/clip_NN_<slug>.mp4  (+ .srt, .thumbnail.jpg)
"""

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TARGET_W = 1080
TARGET_H = 1920  # 9:16


def sh(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, **kw)


def ensure_ffmpeg() -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ffmpeg/ffprobe required. apt-get install -y ffmpeg")


def ensure_opencv() -> None:
    try:
        import cv2  # noqa: F401
    except ImportError:
        print("Installing opencv-python-headless...")
        sh([sys.executable, "-m", "pip", "install", "--quiet", "--break-system-packages",
            "opencv-python-headless", "numpy"])


def probe_dims(path: Path) -> tuple[int, int]:
    out = sh(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height",
         "-of", "csv=p=0:s=x", str(path)],
        capture_output=True, text=True,
    ).stdout.strip()
    w, h = out.split("x")
    return int(w), int(h)


def slugify(s: str, maxlen: int = 40) -> str:
    s = re.sub(r"[^\w\s-]", "", s.lower())
    s = re.sub(r"[\s_-]+", "-", s).strip("-")
    return s[:maxlen] or "clip"


# ---------- caption (ASS) ----------

def ass_ts(seconds: float) -> str:
    cs = int(round(seconds * 100))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def words_in_range(transcript: dict, start: float, end: float) -> list[dict]:
    words = []
    for seg in transcript["segments"]:
        for w in seg.get("words") or []:
            if w["end"] <= start or w["start"] >= end:
                continue
            words.append({
                "word": w["word"].strip(),
                "start": max(w["start"], start) - start,
                "end": min(w["end"], end) - start,
            })
    return [w for w in words if w["word"]]


def group_caption_lines(words: list[dict], max_chars: int = 18) -> list[list[dict]]:
    """Group words into short on-screen chunks (TikTok-style: 2–4 words at a time)."""
    groups: list[list[dict]] = []
    current: list[dict] = []
    cur_len = 0
    for w in words:
        wl = len(w["word"])
        if current and (cur_len + 1 + wl > max_chars or len(current) >= 4):
            groups.append(current)
            current = []
            cur_len = 0
        current.append(w)
        cur_len += wl + (1 if cur_len else 0)
    if current:
        groups.append(current)
    return groups


def build_ass(words: list[dict], style: str, video_w: int, video_h: int) -> str:
    """Build an ASS subtitle file. One dialogue event per word-group, with the
    active word colored differently."""
    if style == "none":
        return ""

    # Style presets
    if style == "tiktok":
        font = "Arial"
        font_size = 72
        primary = "&H00FFFFFF"   # white
        active = "&H0000FFFF"    # yellow (active word)
        outline = "&H00000000"   # black
        outline_w = 5
        shadow = 1
        bold = -1
        margin_v = 380           # from bottom — pushes captions to lower-third
    else:  # subtle
        font = "Arial"
        font_size = 48
        primary = "&H00FFFFFF"
        active = "&H00FFFFFF"
        outline = "&H80000000"
        outline_w = 2
        shadow = 0
        bold = 0
        margin_v = 120

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {video_w}
PlayResY: {video_h}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Base,{font},{font_size},{primary},&H000000FF,{outline},&H00000000,{bold},0,0,0,100,100,0,0,1,{outline_w},{shadow},2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    groups = group_caption_lines(words)
    events: list[str] = []
    for group in groups:
        for i, w in enumerate(group):
            parts = []
            for j, gw in enumerate(group):
                token = gw["word"].replace("{", "(").replace("}", ")")
                if j == i:
                    parts.append(f"{{\\c{active}}}{token}{{\\c{primary}}}")
                else:
                    parts.append(token)
            text = " ".join(parts)
            events.append(
                f"Dialogue: 0,{ass_ts(w['start'])},{ass_ts(w['end'])},"
                f"Base,,0,0,0,,{text}"
            )
    return header + "\n".join(events) + "\n"


# ---------- reframing ----------

def smart_face_center(video_path: Path, start: float, end: float, video_w: int, video_h: int) -> tuple[int, int]:
    """Sample the clip ~1Hz, detect the largest face, return median center (x, y)
    in source-video pixel coords. Falls back to frame center if no faces found."""
    ensure_opencv()
    import cv2
    import numpy as np

    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    cap.set(cv2.CAP_PROP_POS_MSEC, start * 1000)

    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    duration = max(end - start, 0.1)
    sample_every = max(1.0, duration / 30)  # at most ~30 samples
    t = 0.0
    centers: list[tuple[int, int]] = []
    while t < duration:
        cap.set(cv2.CAP_PROP_POS_MSEC, (start + t) * 1000)
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5, minSize=(80, 80))
        if len(faces):
            # largest face
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            centers.append((int(x + w / 2), int(y + h / 2)))
        t += sample_every
    cap.release()

    if not centers:
        return video_w // 2, video_h // 2
    xs = sorted(c[0] for c in centers)
    ys = sorted(c[1] for c in centers)
    return xs[len(xs) // 2], ys[len(ys) // 2]


def build_vf_smart(src_w: int, src_h: int, face_x: int, face_y: int, overlay_text: str | None) -> str:
    """Crop a 9:16 window from the source centered (approximately) on the face,
    scale to 1080x1920, optional intro text overlay."""
    # The 9:16 crop window has dimensions cw x ch where ch = src_h and cw = src_h * 9/16
    # If cw > src_w, instead pin to source width and letterbox vertically (unusual).
    crop_w = min(src_w, int(round(src_h * 9 / 16)))
    crop_h = src_h
    # Keep face in upper-third horizontally and biased slightly to face_y
    cx = max(crop_w // 2, min(face_x, src_w - crop_w // 2))
    cy = crop_h // 2  # always full-height crop in this branch
    x0 = cx - crop_w // 2
    y0 = cy - crop_h // 2

    vf = f"crop={crop_w}:{crop_h}:{x0}:{y0},scale={TARGET_W}:{TARGET_H}:flags=lanczos"
    if overlay_text:
        vf += f",{drawtext_overlay(overlay_text)}"
    return vf


def build_vf_blur(src_w: int, src_h: int, overlay_text: str | None) -> str:
    """Filter complex string: blurred fill behind centered source."""
    fg = f"[0:v]scale={TARGET_W}:-2:flags=lanczos[fg]"
    bg = (f"[0:v]scale={TARGET_W}:{TARGET_H}:force_original_aspect_ratio=increase,"
          f"crop={TARGET_W}:{TARGET_H},gblur=sigma=30,eq=brightness=-0.1[bg]")
    composite = "[bg][fg]overlay=(W-w)/2:(H-h)/2"
    if overlay_text:
        composite += f",{drawtext_overlay(overlay_text)}"
    composite += "[outv]"
    return ";".join([fg, bg, composite])


def build_vf_center(src_w: int, src_h: int, overlay_text: str | None) -> str:
    crop_w = min(src_w, int(round(src_h * 9 / 16)))
    crop_h = src_h
    vf = f"crop={crop_w}:{crop_h}:(in_w-{crop_w})/2:0,scale={TARGET_W}:{TARGET_H}:flags=lanczos"
    if overlay_text:
        vf += f",{drawtext_overlay(overlay_text)}"
    return vf


def drawtext_overlay(text: str) -> str:
    """A short text card baked in at the very start of the clip (0–1.5s)."""
    safe = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’")
    return (
        f"drawtext=text='{safe}':"
        f"fontcolor=white:fontsize=80:box=1:boxcolor=black@0.55:boxborderw=24:"
        f"x=(w-text_w)/2:y=h*0.18:enable='lt(t,1.5)'"
    )


# ---------- main pipeline ----------

def cut_and_render(
    source: Path,
    transcript_path: Path,
    start: float,
    end: float,
    slug: str,
    output_dir: Path,
    reframe: str,
    caption_style: str,
    overlay_text: str | None,
    index: int,
) -> Path:
    ensure_ffmpeg()
    output_dir.mkdir(parents=True, exist_ok=True)
    transcript = json.loads(transcript_path.read_text())

    src_w, src_h = probe_dims(source)
    duration = end - start
    if duration <= 0:
        sys.exit(f"Invalid range: start={start} end={end}")

    out_basename = f"clip_{index:02d}_{slug}"
    out_mp4 = output_dir / f"{out_basename}.mp4"
    out_srt = output_dir / f"{out_basename}.srt"
    out_thumb = output_dir / f"{out_basename}.thumbnail.jpg"

    # 1. Write per-clip SRT (offsets reset to 0 within the clip)
    clip_words = words_in_range(transcript, start, end)
    write_clip_srt(clip_words, out_srt)

    # 2. Build the captions ASS (in tmp; we'll burn it via subtitles= filter)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        ass_path = tmp / "captions.ass"
        ass_text = build_ass(clip_words, caption_style, TARGET_W, TARGET_H)
        if ass_text:
            ass_path.write_text(ass_text)

        # 3. Build the video filter graph for reframing
        if reframe == "smart":
            face_x, face_y = smart_face_center(source, start, end, src_w, src_h)
            vf = build_vf_smart(src_w, src_h, face_x, face_y, overlay_text)
            use_filter_complex = False
        elif reframe == "blur":
            vf = build_vf_blur(src_w, src_h, overlay_text)
            use_filter_complex = True
        elif reframe == "center":
            vf = build_vf_center(src_w, src_h, overlay_text)
            use_filter_complex = False
        else:
            sys.exit(f"Unknown reframe mode: {reframe}")

        # 4. Append captions to the filter graph
        if ass_text:
            ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
            sub_filter = f"subtitles='{ass_escaped}'"
            if use_filter_complex:
                vf = vf.replace("[outv]", f",{sub_filter}[outv]")
            else:
                vf = f"{vf},{sub_filter}"

        # 5. Run ffmpeg: -ss before -i for fast seek, then -ss after -i for accurate
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
            "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
            "-i", str(source),
        ]
        if use_filter_complex:
            cmd += ["-filter_complex", vf, "-map", "[outv]", "-map", "0:a?"]
        else:
            cmd += ["-vf", vf]
        cmd += [
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            "-r", "30",
            str(out_mp4),
        ]
        print(f"\nRendering {out_mp4.name} ({duration:.1f}s, reframe={reframe}, captions={caption_style})...")
        sh(cmd)

    # 6. Thumbnail: pick frame at ~10% into the clip (skip black intros)
    thumb_t = min(max(duration * 0.1, 0.3), duration - 0.1)
    sh([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{thumb_t:.3f}", "-i", str(out_mp4),
        "-frames:v", "1", "-q:v", "3", str(out_thumb),
    ])

    print(f"✅ {out_mp4}")
    return out_mp4


def write_clip_srt(words: list[dict], path: Path) -> None:
    # Group by ~5-word chunks for the SRT (separate from the on-screen ASS chunking).
    chunks: list[list[dict]] = []
    cur: list[dict] = []
    for w in words:
        cur.append(w)
        if len(cur) >= 7:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)

    def fmt(t: float) -> str:
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3_600_000)
        m, ms = divmod(ms, 60_000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines = []
    for i, group in enumerate(chunks, 1):
        lines.append(str(i))
        lines.append(f"{fmt(group[0]['start'])} --> {fmt(group[-1]['end'])}")
        lines.append(" ".join(w["word"] for w in group))
        lines.append("")
    path.write_text("\n".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="Source video path")
    parser.add_argument("--transcript", required=True, help="transcript.json path")
    parser.add_argument("--start", type=float, required=True, help="Clip start (seconds in source)")
    parser.add_argument("--end", type=float, required=True, help="Clip end (seconds in source)")
    parser.add_argument("--slug", required=True, help="kebab-case slug for filename")
    parser.add_argument("--index", type=int, default=1, help="Clip number for filename (default 1)")
    parser.add_argument("--output", required=True, help="Output directory for the clip")
    parser.add_argument("--reframe", default="smart", choices=["smart", "blur", "center"])
    parser.add_argument("--caption-style", default="tiktok", choices=["tiktok", "subtle", "none"])
    parser.add_argument("--overlay-text", default=None,
                        help="Optional 1.5s intro text card baked at the top of the clip")
    args = parser.parse_args()

    cut_and_render(
        source=Path(args.source).expanduser().resolve(),
        transcript_path=Path(args.transcript).expanduser().resolve(),
        start=args.start,
        end=args.end,
        slug=args.slug,
        output_dir=Path(args.output).expanduser().resolve(),
        reframe=args.reframe,
        caption_style=args.caption_style,
        overlay_text=args.overlay_text,
        index=args.index,
    )


if __name__ == "__main__":
    main()
