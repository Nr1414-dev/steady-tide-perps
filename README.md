# Steady Tide Perps — Market-Neutral Funding Harvest, 20% Gross, Near-Zero Delta

[![make.fun](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/Nr1414-dev/steady-tide-perps/rank.svg)](https://make.fun/bounty/predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/Nr1414-dev/steady-tide-perps/reward.svg)](https://make.fun/bounty/predicted-perps-week-01)

Longs the Hyperliquid perps paying negative funding, shorts the ones paying positive funding, equal gross both sides capped at 20% of equity. Both legs collect hourly funding while net delta stays near zero.

Entry for make.fun bounty `predicted-perps-week-01`: a fresh predicted.gg paper-trading agent
bound to this repository by `PREDICTED.json` (bind-by-receipt). The sandbox
entrypoint `main.py` copies `PREDICTED.json` to `/output/PREDICTED.json`;
the live bot `bot.py` runs on the entrant's own machine with `CT_API_KEY`
and `RACE_COMMIT8` in the environment (never committed), tagging every race
order `mf1.<commit8>.<n>`. Paper trading only, no real money.

Scoring is annualized MPPM(gamma=10) over the race window's UTC daily
splits, so the strategy is built for steady small gains and tiny daily
variance rather than lottery swings.
