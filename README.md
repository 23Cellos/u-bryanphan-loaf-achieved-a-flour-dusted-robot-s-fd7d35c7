# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/23Cellos/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/23Cellos/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

A programmatic PIL illustration of a tiny, earnest kitchen robot — apron and
face dusted in flour, one glowing eye wide with hope and the other squinting
with pride — hoisting a hilariously lopsided sourdough loaf overhead on a
wooden board. The loaf sags and droops over the board's edge, a crumb about
to fall, while flour puffs around the robot's boots and a spilled flour sack
sits on the warm wooden counter beside a mixing bowl.

## Run

```bash
python3 main.py
```

Requires Python 3 and Pillow (`pip install Pillow`). No external images,
fonts, or network access are used; every shape is drawn with PIL at 2x
supersampling and downscaled to a smooth 1024x1024 finish.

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
