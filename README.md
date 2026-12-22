# Solana 1H Bar Paper Sprint, Dec 22 Edition

[![make.fun](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f/prisma-ui/sol-1h-bryan2-dec22/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f/prisma-ui/sol-1h-bryan2-dec22/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f)

The Dec 22 running of the one-hour Solana paper sprint:
replayed bars, paper orders, and a score that rewards
discipline at least as much as directional luck.

## Interface

Bar batches are read from standard input and orders are
written to standard output in the replay protocol format.
One Python file, standard library only, no setup step.

```sh
python3 main.py
```

## Design notes

- A fresh edition means a fresh replay, so the bot leans
  on principles rather than memorised price paths: trend
  respect, fee awareness, and humility about hourly noise.
- Position sizing assumes the next bar can be rude; the
  strategy would rather miss a spike than fund a crater.
- Flat is a valid stance. Sitting out a confused hour is
  cheaper than paying fees to be confused actively.
- No external data, no network, no keys anywhere near it:
  the replay stream is the only input that exists.
- Deterministic output keeps the result auditable, which
  is what a benchmark entry owes its judges.
