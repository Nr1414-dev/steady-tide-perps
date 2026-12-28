# Steady Tide Perps — Funding Harvest at 20% Gross, Delta Near Zero

[![make.fun](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/Nr1414-dev/steady-tide-perps/rank.svg)](https://make.fun/bounty/predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/Nr1414-dev/steady-tide-perps/reward.svg)](https://make.fun/bounty/predicted-perps-week-01)

A market-neutral carry book on Hyperliquid perpetuals, traded live on
predicted.gg paper markets for the make.fun bounty
`predicted-perps-week-01`.

## Strategy

Perpetual funding pays the uncrowded side every hour. The bot reads
funding signs from OKX's public API and mark prices from Kraken Futures,
then:

- longs the perps with negative funding (longs receive funding),
- shorts the perps with positive funding (shorts receive funding),
- caps total gross exposure at 20% of equity, split evenly across sides,
- rebalances a leg only when it drifts more than 0.2% of equity from
  target, working the adjustment in TWAP slices of at most $250.

Net delta stays close to zero, so the book earns carry with very small
daily equity variance. That profile is what the bounty scores: annualized
MPPM at gamma=10 over the race window's UTC daily splits punishes swings
far more than it rewards a lucky day.

## Layout

- `main.py` — sandbox entrypoint; copies `PREDICTED.json` to `/output`.
- `bot.py` — the live strategy, run on the entrant's own machine.
- `venue.py` — predicted.gg REST helpers and the race order tag.
- `bind.py` — reproduces the bind-by-receipt order (already bound).
- `PREDICTED.json` — signed bind receipt for agent `steady-tide-perps-hsjh`.

The bot takes `CT_API_KEY` and `RACE_COMMIT8` from the environment (never
committed) and tags every race order `mf1.<commit8>.<n>`. Paper trading
only; no real money is involved at any point.

Risk notes: funding can flip sign between runs, marks come from a
different venue than the fills, and a leg whose funding sits near zero is
left flat rather than traded for noise. The 20% gross cap keeps any
single bad day small relative to the carry collected.
