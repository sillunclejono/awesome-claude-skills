---
name: youtube-shorts-creator
description: Turn long-form videos (YouTube uploads, Zoom recordings, podcasts, webinars, live streams) into a batch of vertical 9:16 shorts optimized for YouTube Shorts and Instagram Reels. Downloads the source, transcribes it with word-level timestamps, picks the highest-retention moments, reframes them to vertical with burned-in captions, and generates platform-specific titles, descriptions, and hashtags. Use this skill when the user asks to "make shorts", "cut reels", "clip my video", "repurpose my podcast/zoom/keynote", or anything similar.
---

# YouTube Shorts Creator

Repurpose any long-form video into a set of upload-ready vertical shorts for **YouTube Shorts** and **Instagram Reels**.

## When to use this skill

- The user gives a long-form video URL (YouTube, Vimeo, Loom, Zoom cloud recording, podcast clip) or a local `.mp4`/`.mov` file and asks for shorts/reels/clips.
- The user wants to repurpose an existing channel or a Zoom recording into batches of social content.
- The user wants captions burned in, vertical reframing, and platform-tuned titles & hashtags — not just a raw clip.

If the user only wants to download a video, defer to the `video-downloader` skill. If they only want a transcript, defer to a transcript skill. This skill is the full edit-and-package pipeline.

## What this skill produces

For each short, in `/mnt/user-data/outputs/shorts/<slug>/`:

```
clip_01_<hook-slug>.mp4              # 9:16, 30–60s, captions burned in, ready to upload
clip_01_<hook-slug>.youtube.txt      # YT Shorts title (<= 60 chars), description, #Shorts hashtag pack
clip_01_<hook-slug>.instagram.txt    # IG Reels caption with line breaks + 5–10 niche hashtags
clip_01_<hook-slug>.thumbnail.jpg    # Optional first-frame poster
clip_01_<hook-slug>.srt              # Caption file (for re-edit or upload separately)
manifest.json                        # All clips, timecodes in source, hooks, scores
```

Plus a top-level `summary.md` listing every clip with hook, duration, and the source timestamp.

## End-to-end workflow

Follow these steps in order. Each step has a dedicated script. Claude makes the editorial choices (which moments to clip, what hooks to write); the scripts handle the mechanical work.

### Step 1 — Confirm the brief (do this first, every time)

Before running anything, confirm with the user:

1. **Source**: URL or local path. (Required.)
2. **How many shorts**: default 5, cap at 10 per run to keep it tight.
3. **Target length**: default 30–60s. YT Shorts max is 60s for the Shorts shelf (Shorts can be up to 3 min but >60s often loses shelf placement); IG Reels max 90s.
4. **Tone/angle**: what's the channel about? Educational? Personality? Founder content? This drives the hook style.
5. **Face-tracking vs blurred-background reframing**: see Step 5.

If the user already provided enough, just restate the plan in one line and proceed.

### Step 2 — Download the source

```bash
python scripts/download_source.py "<URL>" --output /mnt/user-data/outputs/_source
```

- Supports any `yt-dlp`-compatible site (YouTube, Vimeo, Loom, Twitch, etc.).
- For Zoom cloud recording links, the user must provide a direct `.mp4` download URL (the share page redirects through auth). If only a share URL is given, ask the user to either (a) paste the direct MP4 URL or (b) upload the file.
- For local files, skip this step — pass the path through to Step 3.

### Step 3 — Transcribe with word-level timestamps

```bash
python scripts/transcribe.py /mnt/user-data/outputs/_source/<file>.mp4 \
  --output /mnt/user-data/outputs/_source/transcript.json
```

Uses `faster-whisper` (small model by default; `--model medium` for noisier audio). Produces:
- `transcript.json` with per-word `{word, start, end}` entries
- `transcript.srt` for caption burn-in
- `transcript.txt` plain text for Claude to read

### Step 4 — Pick the clips (Claude does this)

**Read `transcript.txt` and `transcript.json` directly.** Do not write a Python script that uses an LLM API; Claude is the LLM. Score moments using `references/clip_selection.md` (loaded below) and propose N candidates with:

- `start` / `end` seconds (snap to sentence boundaries — find the nearest word `start`/`end` in `transcript.json`, don't cut mid-word)
- `hook` (the first 1–3 seconds of dialogue or an overlay text)
- `payoff` (one sentence on why someone watches to the end)
- `topic_tag` for grouping
- `score` 1–10 with a one-line rationale

Show this candidate list to the user and let them approve / edit / reorder before cutting. Do NOT cut all clips silently.

### Step 5 — Reframe and cut each clip

```bash
python scripts/make_short.py \
  --source /mnt/user-data/outputs/_source/<file>.mp4 \
  --transcript /mnt/user-data/outputs/_source/transcript.json \
  --start <SEC> --end <SEC> \
  --hook "<first-line hook>" \
  --slug "<kebab-case-slug>" \
  --reframe smart \
  --output /mnt/user-data/outputs/shorts/<channel-slug>/
```

Reframe options:
- `--reframe smart` (default): detects the dominant face in each second with OpenCV's Haar cascade and crops a 9:16 window centered on it. Falls back to center crop if no face is detected.
- `--reframe blur`: keeps original 16:9 centered in the 9:16 frame with a blurred, scaled-up copy filling the top/bottom letterbox. Good for screen recordings, slides, gameplay.
- `--reframe center`: hard center crop. Use for talking-head Zooms that are already roughly centered.

Captions are burned in with a TikTok-style look (large, bold, white with black stroke, current word highlighted). Tunable via `--caption-style` (`tiktok`, `subtle`, `none`).

### Step 6 — Generate platform metadata (Claude does this)

For each cut clip, write metadata files using the playbooks in `references/platform_playbook.md`:

- **YouTube Shorts**: title `<= 60 chars`, the hook should appear in the first line of the description, `#Shorts` mandatory, 3–5 niche hashtags, no clickbait that doesn't match the clip.
- **Instagram Reels**: caption can be longer and conversational, line breaks for skimmability, 5–10 hashtags, a question at the end to drive comments. Different first line from YouTube — IG audiences scroll past anything that smells recycled.

Save each as `<slug>.youtube.txt` and `<slug>.instagram.txt`.

### Step 7 — Write the summary and hand off

Generate `summary.md` with a table of clips, durations, and source timestamps, plus a short "Posting plan" suggestion (post cadence, which clip first, A/B title variants if useful).

Then tell the user the output directory and surface the files via `SendUserFile` with `status: proactive` for at least the first short and the `summary.md`.

## Editorial principles — read these before picking clips

The full playbook is in `references/clip_selection.md` and `references/platform_playbook.md`. Top-level rules:

1. **Hook in 1 second.** The first frame must promise a payoff. If the source's opening is a slow intro, find a mid-video moment that opens with a strong sentence and lead with that — you can re-anchor with a text overlay.
2. **One idea per clip.** A 45s short with one tight idea beats a 60s short with two half-ideas. Don't pad to hit length.
3. **Loop or twist at the end.** Shorts that loop cleanly or end on a punchline get replays, which boosts both algorithms.
4. **Captions are not optional.** ~85% of mobile views are silent or partial-sound. Burn them in, don't rely on platform auto-captions.
5. **Don't recycle the same caption across platforms.** YouTube rewards keyword-rich titles; IG rewards conversational openers and a comment-bait closer.
6. **Vertical reframe must keep the speaker's eyes in the upper third.** That's where attention lands on mobile.
7. **Cut on breath, not on syllable.** Snap clip boundaries to sentence ends from `transcript.json`. Mid-word cuts feel amateurish and hurt retention.

## Inputs and outputs at a glance

| Stage | Script | Reads | Writes |
|---|---|---|---|
| Download | `scripts/download_source.py` | URL | `_source/<title>.mp4`, `_source/info.json` |
| Transcribe | `scripts/transcribe.py` | source mp4 | `_source/transcript.{json,srt,txt}` |
| Cut + reframe + caption | `scripts/make_short.py` | source mp4 + transcript.json + start/end | `shorts/<slug>/clip_NN_*.mp4`, `.srt`, `.thumbnail.jpg` |
| Metadata | (Claude writes directly) | clip context | `shorts/<slug>/clip_NN_*.{youtube,instagram}.txt` |
| Summary | (Claude writes directly) | manifest of clips | `shorts/<slug>/summary.md` |

## Dependencies

Auto-installed by the scripts on first run:
- `yt-dlp` — source download
- `faster-whisper` — transcription with word timings
- `ffmpeg` (system) — cuts, reframing, caption burn-in
- `opencv-python-headless` — face detection for smart reframe

If `ffmpeg` is missing on the system, `scripts/make_short.py` will exit with install instructions. On Debian/Ubuntu: `apt-get install -y ffmpeg`.

## Examples

### Example 1 — Single YouTube video, 5 shorts

User: "Make 5 shorts from https://youtu.be/fcb-X8wNKHk for my channel and IG."

1. Run `download_source.py` → get the source mp4.
2. Run `transcribe.py` → get the transcript.
3. Read `transcript.txt` and pick 8 candidate moments; show the user a ranked list with hooks; let them pick 5.
4. For each chosen moment, run `make_short.py` with `--reframe smart`.
5. Write YT + IG metadata for each.
6. Write `summary.md`, surface it and clip 1.

### Example 2 — Zoom recording, talking-head, blurred-background style

User: "I have a Zoom recording at /mnt/user-data/uploads/team-allhands.mp4. Pull 3 shorts, blurred background look."

1. Skip download.
2. Transcribe.
3. Pick 3 moments centered on quotable lines (decisions, jokes, customer wins).
4. `make_short.py --reframe blur --caption-style tiktok`.
5. Metadata + summary.

### Example 3 — Repurpose a podcast episode

User: "Cut shorts from this 2-hour podcast: <url>. I want 7 reels for IG."

1. Download (warn about file size).
2. Transcribe with `--model medium` (podcasts often have multiple speakers / background noise).
3. Pick 10 candidates, show user; they approve 7.
4. Cut with `--reframe blur` (no face video) and add a static channel-art overlay if the user provides one.
5. Metadata leans into IG-style hooks (conversational, comment-bait closer).

## Common pitfalls

- **Cutting mid-word**: always snap to word boundaries from `transcript.json`.
- **No captions / wrong captions**: verify the first clip plays back with correct captions before batching.
- **Long intros**: don't start the short where the source starts. Start where the *interesting sentence* starts.
- **Stale hashtags**: don't paste 30 generic hashtags. 5 specific > 30 generic on both platforms in 2025+.
- **Vertical reframe loses the speaker**: if smart-reframe drifts, fall back to `--reframe center` or hand-pick a crop offset with `--crop-x`.
- **Re-using the same caption everywhere**: write each platform's caption separately. Don't shortcut.

## What this skill explicitly does NOT do

- It does not upload to YouTube or Instagram. That requires user auth; suggest the `connect-apps` plugin if the user wants automated posting.
- It does not generate b-roll, music, or AI voiceover.
- It does not translate / dub.
- It does not edit the source video (color grade, denoise). Inputs go in, vertical clips come out.
