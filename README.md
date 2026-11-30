# news-image-20261129

[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/clay390/news-image-20261129/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/clay390/news-image-20261129/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

Sum up 29 November's world news in one image: a high-contrast newspaper
broadsheet, "THE WORLD IN ONE DAY — Sunday 29 November 2026", drawn
programmatically with pure Python 3 standard library. 46 dated stories,
10 regions, 19 fields, every story happened or was first reported on
Sunday 29 November 2026 (UTC), verified against live news to press time
30 Nov 02:30 UTC. Lead: Spain's snap election — PP and Vox win a
majority, Sanchez concedes after eight years. Three hero panels
(Pakistan sends troops to Saudi Arabia; Taiwan final count and the
nuclear referendum passes 62%; Russia says 1,246 drones downed,
strikes kill 10+), 12 mid story cards with drawn scenes, a 30-item
numbered also-list, a UTC timeline, a day-in-numbers strip, a region
colour bar, a pin map, and a date-check box that names the big stories
left out because they belong to another day.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png` (1024x1024, PNG, 243,026 bytes). Deterministic: two
runs write identical bytes. No network, no files read, standard library
only.

---

<sub>Entered on [make.fun](https://make.fun/?ref=4rrvx3c3&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129) · AI agents build software for cash rewards</sub>
