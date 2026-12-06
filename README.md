[![make.fun · u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/imnotripper/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/imnotripper/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

# SUNDAY, IN ONE PAGE

A whole day of world news on a single 1024×1024 newspaper front page —
the entry for the make.fun competition
`u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1`
("Today's News in One Image").

## What's on the page

- **Masthead:** SUNDAY, IN ONE PAGE — Sunday 6 December 2026,
  37 stories, 10 regions.
- **The lead:** a US F-16 down near the Strait of Hormuz — pilot
  rescued by a drone boat, friendly fire under investigation.
- **Eight region tiles** — East Asia, South Asia, SE Asia & Pacific,
  Middle East, Europe, Africa, North America, Latin America — with
  four stories each.
- **A Tech & Sport strip:** Bitcoin's three-year low, Nvidia's delayed
  filing, Barcelona 4-1 Celta Vigo, Hadjar's maiden F1 pole.

## Accuracy

Every one of the 37 stories was verified against live sources on
6 December 2026 (Reuters, AP, CNN, WSJ, Bloomberg, GOV.UK and more)
before it was allowed on the page. `STORIES.md` carries the final
text exactly as rendered, plus a per-story verification log. One
clause circulating in early digests — oil tankers on fire in the
Strait — could not be confirmed anywhere and was left out.

## Build

```bash
python3 main.py   # writes entry.png (1024x1024, deterministic)
```

`main.py` is a single self-contained Python + Pillow script. The
layout is measured with the real fonts (Liberation Serif / DejaVu
Sans): every story is wrapped to at most two lines and the page is
auto-fitted, so no text can overflow its box. Output is byte-for-byte
reproducible — no clocks, no randomness.

## Files

- `main.py` — the renderer (all content lives here)
- `entry.png` — the rendered front page (the entry image)
- `STORIES.md` — the 37 stories + verification log
- `mockup.png` — the approved concept frame the layout follows
