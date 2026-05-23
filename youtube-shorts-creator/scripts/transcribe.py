#!/usr/bin/env python3
"""Transcribe a video with word-level timestamps using faster-whisper.

Outputs three files next to the input (or at --output if given):
  transcript.json  — segments + word-level {word, start, end, prob}
  transcript.srt   — burnable subtitles
  transcript.txt   — plain text with [mm:ss] markers, for Claude to read
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def ensure_faster_whisper() -> None:
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        print("Installing faster-whisper...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--quiet", "--break-system-packages", "faster-whisper"],
            check=True,
        )


def ensure_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is required but not found. apt-get install -y ffmpeg")


def fmt_ts_srt(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def fmt_ts_short(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def transcribe(input_path: Path, output_dir: Path, model_size: str, language: str | None) -> None:
    ensure_ffmpeg()
    ensure_faster_whisper()
    from faster_whisper import WhisperModel

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading whisper model '{model_size}' (first run downloads weights)...")
    model = WhisperModel(model_size, device="cpu", compute_type="int8")

    print(f"Transcribing {input_path.name}...")
    segments_iter, info = model.transcribe(
        str(input_path),
        word_timestamps=True,
        language=language,
        vad_filter=True,
    )
    print(f"Detected language: {info.language} (prob {info.language_probability:.2f})")

    json_segments = []
    srt_lines = []
    txt_lines = []
    srt_idx = 1

    for seg in segments_iter:
        words = []
        for w in seg.words or []:
            words.append({
                "word": w.word,
                "start": round(w.start, 3),
                "end": round(w.end, 3),
                "prob": round(w.probability, 3) if w.probability is not None else None,
            })
        json_segments.append({
            "id": seg.id,
            "start": round(seg.start, 3),
            "end": round(seg.end, 3),
            "text": seg.text.strip(),
            "words": words,
        })

        srt_lines.append(str(srt_idx))
        srt_lines.append(f"{fmt_ts_srt(seg.start)} --> {fmt_ts_srt(seg.end)}")
        srt_lines.append(seg.text.strip())
        srt_lines.append("")
        srt_idx += 1

        txt_lines.append(f"[{fmt_ts_short(seg.start)}] {seg.text.strip()}")

    json_path = output_dir / "transcript.json"
    srt_path = output_dir / "transcript.srt"
    txt_path = output_dir / "transcript.txt"

    json_path.write_text(json.dumps({
        "source": str(input_path),
        "language": info.language,
        "duration": info.duration,
        "segments": json_segments,
    }, indent=2))
    srt_path.write_text("\n".join(srt_lines))
    txt_path.write_text("\n".join(txt_lines))

    print(f"\n✅ Transcript written:")
    print(f"   {json_path}")
    print(f"   {srt_path}")
    print(f"   {txt_path}")
    print(f"   {len(json_segments)} segments, {sum(len(s['words']) for s in json_segments)} words")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to source video (mp4/mov/etc) or audio file")
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="Output directory (default: alongside the input file)",
    )
    parser.add_argument(
        "--model",
        default="small",
        choices=["tiny", "base", "small", "medium", "large-v3"],
        help="Whisper model size. small=fast+ok, medium=slower+better, large-v3=best+slow.",
    )
    parser.add_argument(
        "--language",
        default=None,
        help="Force language code (en, es, ...). Default: autodetect.",
    )
    args = parser.parse_args()

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        sys.exit(f"Input not found: {input_path}")

    output_dir = Path(args.output).expanduser().resolve() if args.output else input_path.parent
    transcribe(input_path, output_dir, args.model, args.language)


if __name__ == "__main__":
    main()
