# Platform Playbook — YouTube Shorts & Instagram Reels

Write metadata separately per platform. Same clip, different packaging. Algorithms reward different signals.

---

## YouTube Shorts

### Title (`<= 60 chars`, hard limit; aim for 40–55)

- Must contain the **hook in plain English**. Search and the Shorts shelf both surface titles.
- Front-load the keyword. "How to land your first 100 users" > "Some thoughts on getting your first 100 users".
- Avoid clickbait that the clip doesn't deliver. Retention drop = death.
- No emoji spam. One emoji max, and only if it adds meaning.
- No ALL CAPS unless it's a single word for emphasis.

Good:
- `The #1 mistake new founders make`
- `I grew to 10k subscribers in 90 days. Here's how.`
- `Why your YouTube Shorts aren't getting views`

Bad:
- `YOU WON'T BELIEVE THIS 🤯🤯🤯 (MUST WATCH)`
- `Some thoughts I had today` (no keyword, no curiosity)

### Description

Structure:

```
<Hook restated in 1 sentence — this is what shows in the "more" preview.>

<2–4 sentences expanding the takeaway. Use natural keywords.>

<Optional CTA: link to full video, channel, newsletter.>

#Shorts #<niche1> #<niche2> #<niche3>
```

- `#Shorts` is **mandatory** — it's a soft signal to YouTube that this is Shorts-shelf content.
- 3–5 niche hashtags total. More dilutes ranking. No generic tags like `#viral #fyp #trending` — they don't help on YouTube and they look spammy.
- If there's a long-form source video on the same channel, link it: `Full video: <url>`. This drives session time, which YT loves.

### Thumbnail (vertical custom thumb)

- YT lets creators set a custom thumb for Shorts. The script generates a first-frame `.thumbnail.jpg`.
- For higher CTR, the user may want to replace it with a custom thumb later. Suggest this in the summary if the auto thumb is bad (subject mid-blink, blurry, etc.).

### Algorithm notes (as of 2025)

- **Average view duration** and **% viewed** are the dominant ranking signals on Shorts.
- **Loops count as views**, so clips that loop cleanly (no awkward cut to black) outperform.
- **Swipe-away rate in first 2s** is a kill signal. The first frame and first word matter more than anything else.
- **Same-channel binge** — if a viewer watches one and immediately watches another from you, both get a boost. That's why batch posting (3–5 in a week) often outperforms one-off uploads.

---

## Instagram Reels

### Caption

IG captions are read, not just searched. Different rhythm than YouTube.

Structure:

```
<First line: hook OR provocation. Different wording from the YT title.>

<Empty line.>

<2–5 short lines, one thought per line. Use line breaks aggressively — IG truncates after ~125 chars on mobile.>

<Empty line.>

<Closing question or CTA that invites a comment.>

<Empty line.>

#niche1 #niche2 #niche3 #niche4 #niche5
```

- First line is everything. Mobile users see ~125 chars before "more".
- Line breaks are caption design. Walls of text get scrolled past.
- End with a question. Comments are the strongest IG signal after watch time.
- 5–10 hashtags. 2025 IG guidance: a small, specific set beats 30 generic ones. Mix one broad (`#startups`), a few mid-tail (`#bootstrappedfounder`), and one or two micro-niche (`#solopreneurjourney`).

Good first lines:
- `I lost $50k learning this. So you don't have to.`
- `If your reels aren't growing, it's probably this:`
- `The thing nobody tells you about hiring your first employee:`

Bad first lines (recycled YT-style):
- `In this video I will show you...`
- `Today I want to talk about...`

### Algorithm notes (as of 2025)

- **Watch time + replays** dominate.
- **Sends / shares** weighted heavily. Content that makes someone DM it to a friend wins.
- **Comments > likes**. A question-closer caption matters.
- **Saves** also strong. Tutorials and "save this for later" content benefits from a save-bait line.
- **Original audio** is still favored over reused clips' audio. Since these shorts use the speaker's own audio, that's fine.
- **Posting cadence**: 3–5 reels/week steady beats 10 in one day then silence.

### Cross-posting hazards

- Do **not** include `#Shorts` on IG — it tells IG's classifier this is YT content.
- Do **not** leave the YT description's "Full video: youtube.com/..." link in the IG caption. IG demotes outbound competitor links.
- Strip any YouTube-specific calls to action ("subscribe to my channel") and replace with IG-native ones ("follow for more", "save this", "share with a friend who needs this").

---

## Cross-platform posting cadence (suggestion to include in summary.md)

For a batch of 5 shorts from one source:

- **Day 1 (Tue/Wed best)**: Post strongest clip on both platforms.
- **Day 3**: Post #2 on YouTube only.
- **Day 5**: Post #2 on IG (different caption, lets IG see it as fresh).
- **Day 7**: Post #3 on both.
- **Day 10–14**: Drip the remaining clips.

Don't post all 5 the same day on the same platform. Algorithm will pick one and bury the rest.

---

## Quick reference — file naming

For each clip, produce:

- `clip_NN_<hook-slug>.youtube.txt`
- `clip_NN_<hook-slug>.instagram.txt`

Format for each file:

```
TITLE: <title — YT only; IG has no title field, use first line of caption>

CAPTION/DESCRIPTION:
<full text exactly as it should be pasted>

HASHTAGS:
<space-separated; included in the caption above, repeated here for easy copy>

POSTING NOTES:
<1–2 lines: best time to post, any platform-specific gotcha for this clip>
```
