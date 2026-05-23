# Clip Selection Playbook

Use this to score moments in a long-form transcript for shorts-worthiness. Read the full transcript first, then pass over it scoring 10–20 candidate moments and ranking them.

## What makes a moment short-worthy

A clip is "short-worthy" if it scores high on **at least three** of these:

1. **Self-contained idea** — a viewer who never saw the source video can follow it. No "as I was saying earlier", no unresolved pronouns.
2. **Strong first sentence** — ideally a claim, a stat, a contrarian take, a question, or a story opener. "The number one mistake people make is X" >>> "So, yeah, anyway..."
3. **Concrete > abstract** — names, numbers, specific stories. "We grew from 0 to 10k users in 90 days" beats "we grew a lot".
4. **Tension or surprise** — a contrarian claim, an unexpected stat, a "most people get this wrong" frame.
5. **Emotional spike** — laugh, awe, frustration, vulnerability. Flat affect = scroll.
6. **Payoff in <60s** — the punchline / takeaway lands inside the clip. No "to be continued".
7. **Quotable line** — one sentence the viewer could screenshot or repeat to a friend.
8. **Visual interest** — speaker gestures, expression changes, on-screen content shifts. Bonus if you can place a text overlay that pays off the hook.

## What kills a clip

- Long ramp-up before the point ("so I was thinking about this thing the other day and...")
- Filler words clusters (uhh, like, you know) — possible to trim, but if the whole 30s is filler, skip
- Inside jokes from earlier in the source that don't translate standalone
- References to upcoming chapters ("we'll get to that in a minute")
- Audio drops, cross-talk, sneezes, dog barks
- Slow / monotone delivery with no visual variation

## Scoring rubric (1–10)

Score each candidate on these dimensions, then sum / 5:

| Dimension | 1 | 5 | 10 |
|---|---|---|---|
| Hook strength (first sentence) | Filler / "so anyway" | Generic claim | Specific, contrarian, or curiosity-piquing |
| Self-containment | Needs prior context | Mostly stands alone | 100% works cold |
| Specificity | Vague / abstract | Some concrete details | Story / number / name driven |
| Emotion / energy | Flat | Engaged | Spike (laugh, vulnerability, conviction) |
| Payoff | Trails off | Lands the point | Strong button + quotable line |

Clips scoring 7+ are go. 5–6 are backup. <5 skip.

## Length targets

- **YouTube Shorts shelf**: <=60s gets max distribution. Up to 3 min still counts as a Short, but loses Shorts feed placement. **Default to 30–55s.**
- **Instagram Reels**: 15–90s. Sweet spot 20–45s. Anything >60s needs a strong retention curve.
- **Universal**: shorter is safer. A tight 28s clip beats a padded 58s every time.

## How to anchor cuts

Always snap clip `start` and `end` to word boundaries from `transcript.json`. Specifically:

- `start` = the `word.start` of the first word of the sentence you want to open on.
- `end` = the `word.end` of the last word + 200ms breathing room.
- If there's a 500ms+ silence between sentences inside the clip and the clip is too long, that's a candidate trim — but only if removing it doesn't break flow.

## Re-hooking the opening

If the best moment is mid-sentence or assumes prior context, you have three options:

1. **Re-record-style text overlay**: open the clip with a 1.5s on-screen text card stating the question/claim, then drop into the speaker. Use the `--overlay-text "..."` flag.
2. **Pull a later sentence to the front**: if 0:43–0:48 of the source has a perfect one-liner that summarizes the 0:10–0:40 segment, the script can't reorder automatically, but you can ask the user if they're open to a quick manual ffmpeg concat. By default, don't reorder.
3. **Accept and move on**: if neither works cleanly, drop the candidate. There are always more.

## Diversity across the batch

When picking N clips from one source, optimize for *variety*:

- Different topic tags
- Different emotional registers (one funny, one serious, one practical)
- Different formats if possible (story, hot take, how-to, stat)
- Don't pick two clips that share the same payoff line

This matters because the same viewer often sees multiple clips from the same channel — repetition kills the next one's CTR.

## Presenting candidates to the user

Show a ranked markdown table:

```
| # | Score | Start | End | Dur | Hook | Why it works |
|---|-------|-------|-----|-----|------|--------------|
| 1 | 9 | 04:21 | 05:08 | 47s | "The #1 reason your shorts flop is..." | Contrarian, specific, full payoff |
| 2 | 8 | 12:03 | 12:41 | 38s | "I lost $50k learning this lesson" | Money + story = stop scroll |
```

Then ask: "Want me to cut these N, or swap any out?"
