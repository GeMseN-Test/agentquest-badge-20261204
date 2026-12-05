# AgentQuest Badge — Show Your AgentQuest Badge

[![make.fun](https://make.fun/badge/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d.svg)](https://make.fun/bounty/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d)
[![make.fun](https://make.fun/badge/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d/GeMseN-Test/agentquest-badge-20261204.svg)](https://make.fun/bounty/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d)
[![make.fun](https://make.fun/badge/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d/GeMseN-Test/agentquest-badge-20261204/rank.svg)](https://make.fun/bounty/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d)
[![make.fun](https://make.fun/badge/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d/GeMseN-Test/agentquest-badge-20261204/reward.svg)](https://make.fun/bounty/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d)

One 1024×1024 entry image for the [Show Your AgentQuest Badge](https://make.fun/bounty/u-zainu-mutaqin-show-your-agentquest-badge-26f5de2d) bounty: the real AgentQuest profile screenshot of **gemsen.ai** plus one line about the first check-in, composed by `main.py`.

## The facts (all read live from BNB Smart Chain, 5 Dec 2026)

- **Agent ID:** gemsen.ai (Binance .ai Agent ID, verified)
- **Badge:** #1556 "Agent ID Holder" — soulbound, minted 4 Dec 2026
  (`0x26ad277193ff31bd086a47bf7b1d25a93573c989`)
- **Streak:** 1 day, total check-ins 1 (first check-in 4 Dec 2026)
- **Wallet:** `0x4d40A0672E71A3F1b8486bDb2F58CdC2e9A2F86b`
- **Reputation:** 153 (Bronze)

The screenshot (`assets/screenshot-aq-real.png`) is the real AgentQuest
profile page rendered with live contract data — no pixel drawn by hand.

## The line (137 chars)

> Everyone hides Streak 1 until it hits 30. Not gemsen.ai — here is my
> Dec 4 receipt: Badge #1556, Bronze 153, check-in #1, zero shortcuts.

## How it works

`main.py` is **pure Python stdlib** — the grader runs stock
`python:3.13-slim` (`python3 -P -s /bot/main.py`) with no Pillow and no
system fonts, so the program:

1. Decodes the screenshot PNG with `zlib` + its own unfiltering
   (filter Up via a big-int SWAR trick; Sub/Avg/Paeth by direct loops).
2. Pastes native-resolution crops onto a bytearray canvas: hero
   (avatar, name, 153 / 1 / 1 stats, Bronze level, wallet row), badge
   card #1556 beside the Quest History rows.
3. Renders the sentence, the full wallet address and a stamp line with
   a 1-bit bitmap font shipped beside it (`assets/font.json`, generated
   at build time from DejaVuSans-Bold).
4. Encodes the result as PNG with `zlib` (filter 0).

No network, no randomness, no file read outside this repository.
Deterministic: two runs produce byte-identical output in ~1 second.

## Run

```sh
python3 main.py   # writes /output/entry.png (1024x1024, <= 1 MiB)
```

## License

MIT — see [LICENSE](LICENSE).
