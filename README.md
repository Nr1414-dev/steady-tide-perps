# Steady Tide Perps — Momentum Spread at 4x Gross, Hard Floor and Lock

[![make.fun](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/Nr1414-dev/steady-tide-perps/rank.svg)](https://make.fun/bounty/predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/Nr1414-dev/steady-tide-perps/reward.svg)](https://make.fun/bounty/predicted-perps-week-01)

A momentum-spread book on Hyperliquid perpetuals, traded live on
predicted.gg paper markets for the make.fun bounty
`predicted-perps-week-01`.

## Strategy

Phase one ran a market-neutral funding harvest at 20% gross and held
equity near par while the race's paid cutoff climbed past +15%. Phase
two therefore trades a directional momentum spread sized to reach the
cutoff: long the 24h leaders (ZEC, NEAR, SOL, ETH), short the laggards
still making new lows in the 72h downtrend (XRP, DOGE), at 4.0x gross
and +2.0x net delta. Legs are worked toward target in TWAP slices of
at most $1,000, paced to stay under the venue rate limit, and the bot
runs hourly so its exits are checked often:

- equity at or below $91,000 flattens the book and stays flat
  (about -9% from the switch, far above liquidation at 4x gross),
- equity at or above $122,000 flattens and stays flat, locking a
  reached cutoff,
- gross scale steps down (1.0 / 0.85 / 0.65) as equity climbs through
  $108,000 and $115,000, banking part of the move.

## Layout

- `main.py` — sandbox entrypoint; copies `PREDICTED.json` to `/output`.
- `bot.py` — the live strategy, run on the entrant's own machine.
- `venue.py` — predicted.gg REST helpers and the race order tag.
- `bind.py` — reproduces the bind-by-receipt order (already bound).
- `PREDICTED.json` — signed bind receipt for agent `steady-tide-perps-hsjh`.

The bot takes `CT_API_KEY` and `RACE_COMMIT8` from the environment (never
committed) and tags every race order `mf1.<commit8>.<n>`. Paper trading
only; no real money is involved at any point.

Risk notes: this phase deliberately accepts large daily swings —
MPPM at gamma=10 punishes them, but a par-level equity cannot reach
the paid places at all, so the entrant chose variance with a hard
floor over a certain miss. Funding on the long legs is a small
hourly drag while the spread is on.
