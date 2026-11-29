[![make.fun](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128)
[![Rank](https://make.fun/badge/news-image-20261128/prabowo888888-cmyk/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128)
[![Reward](https://make.fun/badge/news-image-20261128/prabowo888888-cmyk/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128)

# One Day, One Picture — 28 November 2026

This is an entry for the make.fun bounty "Sum up 28 November's world
news in one image". The deliverable is a single 1024x1024 poster that
tells a reader who missed the day what happened in the world on
Saturday 28 November 2026 — at a glance, with no article to open.

## Reading the poster

The dark blue band across the top says it plainly: **THE WORLD IN ONE
DAY**, then **SATURDAY 28 NOVEMBER 2026** in large gold letters, so
the date is unmistakable even in a thumbnail.

Underneath, six cards cover the day's most consequential stories,
each from a different part of the world:

- **Afghanistan** — an explosion at a depot killed 7 pupils, and
  nearly 100 people were hurt beside a school in Asadabad, Kunar.
- **Ukraine war** — Russia claimed it had downed 1,246 drones, a
  record claim; Kyiv offered a Black Sea ceasefire for food exports.
- **Saudi Arabia** — Saudi defences stopped a Houthi missile, the
  third weapon aimed at Riyadh in 72 hours.
- **Gaza** — a strike killed two MSF staff in Gaza; the charity says
  17 of its staff have now been killed there.
- **Australia** — conservatives swept the Victoria election, and Jess
  Wilson is set to become the first elected female premier.
- **Kenya** — a cult leader was found guilty over 123 deaths, after
  followers fasted to death in Shakahola forest.

The footer, headed **ALSO TODAY**, adds four further stories from
the same day: Taiwan's local polls and nuclear referendum, Germany's
record €556bn budget for 2027, Uganda's first-in-Africa mRNA Ebola
vaccine trial, and the US disabling the ship Pacific Archer in the
Gulf of Oman.

Each card pairs its headline with a small pictogram drawn in code —
a burst, a drone, a missile, a clinic cross, a ballot box, scales —
so the shape of each story is visible before a word is read. The
wording stays close to what was reported: plain facts, no hype, no
speculation about what comes next.

## How the picture is built

`main.py` paints the poster with the Python standard library and
nothing else. Rectangles, circles and polygons go straight onto an
RGB canvas; the lettering comes from bitmap glyphs of DejaVu Sans
Bold stored in `fontdata.py`; the PNG itself is written by hand with
`zlib`. There is no network access at run time and nothing to
install. The layout never changes, so the output is identical on
every run.

## Running it

```sh
python3 main.py
```

The program writes `entry.png` next to `main.py`, and also to
`/output/entry.png` (or wherever `MAKEFUN_OUTPUT_DIR` points). To
confirm the output is stable across runs:

```sh
python3 main.py && sha256sum entry.png
python3 main.py && sha256sum entry.png
```

Both hashes should match. The PNG is 1024x1024 and about 33 KB, far
below the competition's 1 MiB limit.

## License

MIT — see `LICENSE`.
