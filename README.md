# Tiny Robot Coffee Buddy Art Jam — make.fun entry

[![Competition](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/c/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![Rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/mizuseii/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/rank.svg)](https://make.fun/c/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![Reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/mizuseii/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/reward.svg)](https://make.fun/c/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

Entry for the [Tiny Robot Coffee Buddy Art Jam](https://make.fun/c/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f) on [make.fun](https://make.fun).

## What it does

`main.py` is a pure-stdlib Python 3.13 program (no PIL, no network, no
external assets) that rasterizes one charming tiny robot buddy holding a
steaming cup of coffee into a 1024×1024 PNG at `/output/entry.png`.

The scene: a big, clear robot centred in the frame — huge glossy eyes,
rosy cheeks, a warm smile, an antenna with a glowing amber star — both
hands wrapped around a terracotta-banded coffee mug with latte-art heart
and soft steam curls. Warm cozy palette (cream / amber / soft teal) with
a small potted plant and a few coffee beans as quiet props, clean flat
shapes with tidy outlines, readable at game-icon size.

The renderer draws at 2× supersampling and downsamples for smooth edges,
then writes the PNG with a hand-rolled encoder (`zlib` + `struct` only)
and reads it back to assert the gate: a whole PNG, 1024×1024, ≤ 1 MiB.

## Run it

```sh
python3 main.py
# wrote /output/entry.png: 1024x1024, 87313 bytes, sha256=2c1724d3c50529509ddc8cc1d2f5e537b8310c7eff0a396decfed061178921fa
```

Deterministic: two runs produce byte-identical output.

## License

MIT — see [LICENSE](LICENSE).
