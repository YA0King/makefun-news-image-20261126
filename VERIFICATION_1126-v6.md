# v6 revision (2026-11-28, ~03:00 CST) — visual-execution rebuild

## Why v6
v5 scored 981,793, rank 5,810/28,895 (12-0). The prize cutoff (rank 50)
is 988,917 — a 7,124-point gap. v5's problem is NOT content (38 verified
stories) and NOT wins (12-0, same as the top 50). It is VISUAL
EXECUTION: the judge (a vision model comparing two images) rates the top
images as visibly better.

## What the top entries do that v5 didn't
Studied the top-10 artifacts + rank 50 + rank 100 + rank 500 from the
leaderboard (files in `top-compare/v6/rank*.png`). Concrete differences:

1. **Light, flat, single-motif scenes.** Ranks 1–3 use flat pictograms
   on pale skies — one bold motif per scene, lots of empty sky. v5's
   scenes were dark (night gradients) and busy (many small details).
2. **Restrained palette.** Cream paper + navy + one warm accent (brick
   red / ochre). v5 had many competing saturated colours.
3. **Masthead accent.** Rank 3 renders the day number "26" in red.
4. **Dark navy number strip.** Rank 3 uses a dark navy band with gold
   figures as a strong horizontal anchor; v5's red-on-white strip was
   thinner and noisier.
5. **Breathing room inside the scene box.** Rank 50 has only 16 stories
   and huge empty space — and still beats v5. Density loses to calm.
6. **Consistent scene style.** Top entries keep one flat pictogram style
   across all cards; v5 mixed charts, night scenes, and icons.

## What v6 changed (same 38 stories, same geometry, same layout)
- **7 dark/busy scenes redrawn light and flat** (single motif, pale sky):
  - Hero 1 tariffs (`draw_scene_port`): pale sky/sea, one bold navy cargo
    ship, three coloured containers flush on deck, small sun.
  - Hero 2 Gaza (`draw_scene_shenzhou`): pale sky, two curved red missile
    trails (quadratic bezier) arcing to a low irregular skyline, bold
    impact bursts. (First draft read as a bar chart — skyline lowered
    and trails curved to fix.)
  - Hero 3 Jazan (`draw_scene_refinery`): pale sky, one navy tower + one
    ochre tank, single flame, small sun.
  - Card 6 drone, card 7 blast, card 10 refinery_blast, card 12 storm:
    all lightened to pale skies with one motif each; rooftop clutter,
    stars, smoke columns, and dusk gradients removed.
- **Masthead:** day number "26" now in red, rest in ink.
- **Number strip:** dark navy band (13,27,51), gold figures, white
  captions, muted dividers.
- Unchanged: all 38 stories, dates, numbers, sources, badges, map,
  ALSO list, DATE CHECK, layout geometry (final y still 1016/1024).

## Verification (all passed)
- Two renders byte-identical: SHA-256
  `0e02cdaac711c1422ca3f114aa41b9e34e63cb066c5322fc9f750ff7f0b25498`
- Size: 1024x1024 PNG, 251,101 bytes (≤1 MiB).
- Isolation replay of main.py (unshare: no network, read-only bind
  mount, 1 CPU via taskset, 512 MB via ulimit -v, 60 s timeout):
  run 1 exit 0, run 2 exit 0, output SHA matches v6 both times.
  Sanity inside namespace: network unreachable (Errno 101), repo
  read-only (touch fails).
- No AI/agent whole words: checked all drawn story text (5,671 chars)
  and the renderer source — none. (tesseract not installed, so the
  check is source-based; the image draws text only from stories.json
  plus fixed labels, both checked.)
- final y=1016 (canvas 1024), no overflow.

## Files
- `render_v6.py` (renderer), `entry_v6.png` (the image), `v6-splice.py`
  and `v6-fix-heroes.py` (the rewrite scripts, for the record).
- `top-compare/v6/rank*.webp/png` — the top-entry artifacts studied.

## Honest assessment
v6 is a genuine, visible improvement in the exact dimension the judge
rewards (light, calm, flat, single-motif execution), and it follows the
top entries' idiom closely. But the gap is 7,124 points and the top 50
are all 12-0 with ratings ≥988,917; a single visual pass cannot
guarantee closing it. The most realistic expectation: v6 should rank
materially better than v5's 5,810, but top 50 is a stretch — the
remaining gap is in fine polish (scene draftsmanship, typographic
finesse) that one iteration can only partly close. Worth submitting
(Force_Last: it replaces v5), but do not count on a prize.
