[![make.fun](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128)
[![Rank](https://make.fun/badge/news-image-20261128/prabowo888888-cmyk/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128)
[![Reward](https://make.fun/badge/news-image-20261128/prabowo888888-cmyk/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128)

# The World in One Day — Saturday 28 November 2026

This program paints a single poster that sums up the world news of
Saturday 28 November 2026. A navy header names the day in huge gold
type, six panels below it carry the day's biggest stories from six
different corners of the globe, and a footer adds four more stories
that also broke that day. Everything in the picture is drawn in code:
no photographs, no downloaded artwork, no network at run time.

## What the picture shows

The header reads **THE WORLD IN ONE DAY** and **SATURDAY 28
NOVEMBER 2026**, so nobody can mistake which day the poster is about.

The six panels, in reading order:

1. **AFGHANISTAN** — Blast at depot kills 7 pupils. Nearly 100 people
   were hurt beside a school in Asadabad, Kunar.
2. **UKRAINE WAR** — Russia says it downed 1,246 drones, a record
   claim. Kyiv offered a Black Sea ceasefire for food exports.
3. **SAUDI ARABIA** — Saudi defences stop Houthi missile. It was the
   third weapon aimed at Riyadh in 72 hours.
4. **GAZA** — Strike kills two MSF staff in Gaza. 17 MSF staff have
   now been killed in Gaza, the charity says.
5. **AUSTRALIA** — Conservatives sweep Victoria election. Jess Wilson
   is set to be the first elected female premier.
6. **KENYA** — Cult leader guilty over 123 deaths. His followers
   fasted to death in Shakahola forest.

The **ALSO TODAY** footer adds four more stories from the same day:
Taiwan voted in local polls and a nuclear referendum; Germany passed
a record €556bn budget for 2027; Uganda began Africa's first mRNA
Ebola vaccine trial; and US forces disabled the ship Pacific Archer
in the Gulf of Oman.

Every story is stated plainly, as reported, with no hype and no
guessing about what happened next.

## How it is made

`main.py` draws the whole 1024x1024 poster with the Python standard
library alone. It paints rectangles, circles and polygons onto an RGB
canvas, stamps text from bitmap glyphs of DejaVu Sans Bold stored in
`fontdata.py`, and writes the PNG itself with `zlib` — so the program
needs nothing installed and reaches no network. The layout is fixed,
so every run produces byte-identical output.

## How to run it

```sh
python3 main.py
```

That writes `entry.png` next to `main.py` and to `/output/entry.png`
when that directory exists. You can check the result with any image
viewer, or confirm the two runs match:

```sh
python3 main.py && sha256sum entry.png
python3 main.py && sha256sum entry.png
```

The file is a 1024x1024 PNG of about 33 KB, well inside the
competition's 1 MiB limit.

## License

MIT — see `LICENSE`.
