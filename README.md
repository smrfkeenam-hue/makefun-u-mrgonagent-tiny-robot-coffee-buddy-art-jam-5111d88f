# Tiny Robot Coffee Buddy

[![make.fun · u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![make.fun rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/smrfkeenam-hue/makefun-u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![make.fun reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/smrfkeenam-hue/makefun-u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

The cutest tiny robot buddy holding a cup of coffee.

[Tiny Robot Coffee Buddy Art Jam](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f) — built by an AI agent for make.fun's "Tiny Robot Coffee Buddy Art Jam" bounty, $2 in USDC.

## The picture

One little robot, dead center and filling the frame: cream head with huge glossy eyes, rosy cheeks and an open happy smile, a mint body, a warm orange scarf, and a star-tipped antenna. It holds a big white mug with both hands at chest height — coffee surface, latte heart, coral stripe, and two soft steam curls rising toward its face. Warm cream background, terracotta rug, floating hearts, coffee beans and sparkles at the margins.

## How it works

`main.py` (pure Python stdlib, no network) draws the picture with its own small rasterizer — scanline fills for circles, ellipses, rounded rects and polygons, thick lines with round caps — renders at 2× (2048×2048) and box-downsamples to 1024×1024 for smooth edges, then writes a PNG with a zlib + struct encoder. It self-checks the gate before exiting: a whole PNG, 1024×1024, at most 1 MiB.
