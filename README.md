# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/23Cellos/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/23Cellos/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

A programmatic standard-library illustration of a tiny, earnest kitchen robot — apron and
face dusted in flour, one glowing eye wide with hope and the other squinting
with pride — hoisting a hilariously lopsided sourdough loaf overhead on a
wooden board. The loaf sags and droops over the board's edge, a crumb about
to fall, while flour puffs around the robot's boots and a spilled flour sack
sits on the warm wooden counter beside a mixing bowl.

## Run

```bash
python3 main.py
```

Requires only Python 3's standard library (`math`, `random`, `struct`,
`zlib`) — no third-party packages, external images, fonts, or network
access are used. Every shape is rasterised into a hand-rolled RGB pixel
buffer at 2x supersampling and box-downscaled to a smooth 1024x1024
finish, then encoded as PNG with `zlib`.

## Output

`main.py` writes `/output/entry.png` when that directory is writable (the
competition harness location) and otherwise falls back to `entry.png` beside
the script. The image is a 1024x1024 PNG, well under the 1 MiB gate.

## Files

- `main.py` — the whole generative illustration
- `entry.png` — a rendered copy of the current output
- `STRATEGY.md` — how the composition answers the brief and judging criteria
- `LICENSE` — MIT, 23Cellos
- `.makefun/owner.json` — entrant wallet configuration
