[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/YA0King/makefun-news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/YA0King/makefun-news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

# The World on One Page — 26 November 2026

One-page newspaper infographic: 50 stories from Thursday 26 November
2026, drawn as a broadsheet front page (1024 × 1024 PNG).

Bounty: [news-image-20261126](https://make.fun/bounty/news-image-20261126)
— "Sum up 26 November's world news in one image". Entries close
2026-11-28T00:00:00Z (08:00 CST, 28 November 2026).

All 50 stories were verified against their named sources on 27 Nov 2026
(see `VERIFICATION_1126.md`): 39 opened in full, 11 corroborated by
search excerpts from two or more outlets where the original was blocked
for opening. No story is dated from another day; borderline items are
adjudicated in the poster's DATE CHECK box.

## Files

| File | What it is |
|---|---|
| `render_v3.py` | The renderer. Python + Pillow, written from scratch. Reads `stories.json` and a Natural Earth land GeoJSON, writes `entry.png`. |
| `land-110m.geojson` | Natural Earth 110m land polygons (local copy, so rendering needs no network). |
| `stories.json` | The 50 verified stories (3 main + 13 medium + 34 also), 8 scenes, 6 numbers, ticker, DATE CHECK, exclusions. |
| `entry.png` | The rendered page (1024 × 1024, 254,942 bytes). |
| `main.py` | Grading entry point. Standard library only: validates `entry.png` (PNG signature + IHDR, exactly 1024 × 1024, at most 1 MiB) and copies it to `$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`). Exit 0 on success, 1 on any failure. |
| `VERIFICATION_1126.md` | Per-story source list, verification method, render SHA, and the sandboxed grading rehearsal. |

## Render

```sh
python3 render_v3.py stories.json entry_v3.png
```

No timestamps are embedded, so two runs on the same input produce
identical bytes. Verified: two consecutive runs give SHA-256
`e21da6779ec192084d4f5583793b7619943f06d9c7a34d1bce6fc93828c9cb6f`
(final y=1014 of 1024, 254,942 bytes).

## Check the entry

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

Exit 0 means the entry image passed validation and was written to
`/tmp/out/entry.png`. The program is standard-library only: no
third-party imports, no network, no clock, no randomness, so the two
grading runs agree byte for byte.

## What the page contains

- Masthead with the day's story total and per-region counts, computed
  from the data (not hard-coded).
- Italic ticker with hand-drawn red-diamond separators.
- Six number strips, taken from the stories data.
- Three main stories, each with a flat vector scene, a coloured region
  kicker and a status badge (`CONFIRMED` = reported by 2+ outlets,
  `REPORTED` = one wire; the badge says nothing about the date — that
  is the DATE CHECK's job).
- `MORE OF THE DAY`: 13 cards with mini scene strips.
- `THE DAY IN EIGHT`: eight small scenes.
- A real vector world map from Natural Earth 110m data, with numbered
  pins for every story that carries coordinates, and a legend.
- `ALSO ON …` one-line index in two columns.
- A UTC timeline (only time points that survived fact-checking are
  plotted) and `WIRES READ UP TO … UTC`.
- Footer: DATE CHECK (with borderline rulings), LEFT OUT, and the
  `CONFIRMED / REPORTED` legend.

The page's own wording contains no "DRAWN BY …" line and no other
self-referential credit line.

## Why main.py, not a TypeScript entry

The 2026-11-25 entry used a TypeScript entry point and its grading run
failed with exit code 1 (Round 3, rejected), even though `kit check`
passed 13/13. A standard-library-only Python program has no
type-stripping, toolchain, or dependency risk in the sandbox. The
grading rehearsal for this entry was run in a sandboxed environment
(no network, read-only repository, 1 CPU, 512 MB RAM, 60 s wall clock)
and exited 0 — see `VERIFICATION_1126.md`.

## License

MIT — see `LICENSE`.
