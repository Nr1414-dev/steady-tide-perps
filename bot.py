"""Steady Tide Perps, aggressive phase: momentum spread at 4x gross.

The first phase ran a market-neutral funding harvest at 20% gross. It
kept equity near par while the paid cutoff of the race moved above
+15%, so the entrant switched the book to a directional momentum
spread sized to actually reach that cutoff before the deadline.

Signal snapshot at the switch (OKX hourly candles, 29 Dec 2026):
ZEC +4.67% and NEAR +4.49% over 24h led the bounce, SOL +1.44% and
ETH +1.24% followed, while XRP -1.60% and DOGE -1.96% kept making
new lows inside a 72h downtrend (XRP -6.35%, DOGE -6.50% over 72h).
The book therefore longs the 24h leaders and shorts the laggards:
gross 4.0x equity, net +2.0x. A further +5% average move in the
spread's favour is worth roughly +20% of equity; the same move
against it costs the same, which is why the exits below are hard.

Risk exits, checked every run (the bot runs hourly):
- Floor: equity at or below FLOOR_USD flattens the whole book and
  the bot stays flat afterwards (no re-entry below REENTRY_USD).
  The floor sits about 9% under the switch-day equity, far above
  any liquidation level at 4x gross (liquidation needs an adverse
  spread move of roughly 22%).
- Lock: equity at or above LOCK_USD flattens and stays flat, so a
  reached cutoff cannot be given back.
- De-risking: gross scale steps down as equity climbs through the
  bands in scale_for(), banking part of the move.

Execution: legs are worked toward target in TWAP slices of at most
SLICE_USD, round-robin across legs so the book stays balanced while
it builds (the venue rate-limits bursts, so a leg-by-leg build would
sit one-sided for a long time), with a short pause between orders;
a rate-limited slice is retried after a backoff.
Every order carries the race tag mf1.<commit8>.<n>. Paper trading
only; the API key comes from CT_API_KEY and is never committed.
"""

import os
import sys
import time

from venue import VenueError, order_tag, request

# Signed target weight per base, as a fraction of equity.
WEIGHTS = {
    "ZEC": 1.00,
    "NEAR": 0.80,
    "SOL": 0.70,
    "ETH": 0.50,
    "XRP": -0.50,
    "DOGE": -0.50,
}
FLOOR_USD = 91_000.0
LOCK_USD = 122_000.0
REENTRY_USD = 95_000.0
SLICE_USD = 1_000.0
BAND_USD = 1_500.0
PACE_SECONDS = 1.6
MAX_ORDERS_PER_RUN = 520


def scale_for(equity):
    """Gross scale: full size low, stepping down into strength."""
    if equity >= 115_000.0:
        return 0.65
    if equity >= 108_000.0:
        return 0.85
    return 1.0


def place_slice(api_key, commit8, symbol, signed_usd):
    """Submit one tagged market slice; retry rate limits with backoff."""
    body = {
        "client_order_id": order_tag(commit8),
        "symbol": symbol,
        "asset_class": "crypto",
        "side": "buy" if signed_usd > 0 else "sell",
        "type": "market",
        "notional": f"{abs(signed_usd):.2f}",
        "time_in_force": "gtc",
    }
    for attempt in range(4):
        try:
            accepted = request("POST", "/v1/orders", api_key, body)
        except VenueError as problem:
            if "429" in str(problem) and attempt < 3:
                wait = 20 * (attempt + 1)
                print(f"  rate limited on {symbol}; backing off {wait}s",
                      file=sys.stderr)
                time.sleep(wait)
                body["client_order_id"] = order_tag(commit8)
                continue
            print(f"  refused {symbol}: {problem}", file=sys.stderr)
            return False
        status = accepted.get("order", {}).get("status")
        print(f"  {body['side']} ${body['notional']} {symbol} -> {status}")
        return True
    return False


def main():
    api_key = os.environ["CT_API_KEY"]
    commit8 = os.environ["RACE_COMMIT8"].lower()
    account = request("GET", "/v1/account", api_key)
    equity = float(account["equity"])
    positions = request("GET", "/v1/positions", api_key).get("items", [])
    held = {}
    for row in positions:
        base = row["symbol"].split("-")[0]
        held[base] = float(row["qty"]) * float(row["mark_price"])
    gross = sum(abs(v) for v in held.values())
    print(f"equity={equity:.2f} gross=${gross:.0f} held={held}")

    if equity <= FLOOR_USD:
        print(f"floor hit ({equity:.0f} <= {FLOOR_USD:.0f}): flattening")
        targets = {}
    elif equity >= LOCK_USD:
        print(f"lock hit ({equity:.0f} >= {LOCK_USD:.0f}): flattening")
        targets = {}
    elif gross < 2_000.0 and equity < REENTRY_USD:
        print("flat below re-entry level: staying flat")
        targets = {}
    else:
        scale = scale_for(equity)
        targets = {b: w * equity * scale for b, w in WEIGHTS.items()}
        print(f"scale={scale} targets={targets}")

    remaining = {}
    for base in sorted(set(held) | set(targets)):
        delta = targets.get(base, 0.0) - held.get(base, 0.0)
        if abs(delta) < BAND_USD and abs(targets.get(base, 0.0)) > 0:
            continue
        if abs(delta) >= 50.0:
            remaining[base] = delta
    placed = 0
    while remaining and placed < MAX_ORDERS_PER_RUN:
        for base in list(remaining):
            if placed >= MAX_ORDERS_PER_RUN:
                break
            piece = max(-SLICE_USD, min(SLICE_USD, remaining[base]))
            symbol = f"{base}-PERP.HYPERLIQUID"
            if place_slice(api_key, commit8, symbol, piece):
                placed += 1
                remaining[base] -= piece
                if abs(remaining[base]) < 50.0:
                    del remaining[base]
            else:
                del remaining[base]
            time.sleep(PACE_SECONDS)
    if remaining:
        print(f"legs still short of target: {remaining}")
    print(f"orders placed this run: {placed}")


if __name__ == "__main__":
    main()
