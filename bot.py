"""Steady Tide Perps: a market-neutral funding harvest.

Idea: perpetual funding is a steady carry paid by the crowded side. Each
run reads funding signs from OKX's public API and mark prices from Kraken
Futures, then holds longs in the perps whose funding is negative (longs
receive) and shorts in the perps whose funding is positive (shorts
receive). Gross exposure is capped at GROSS_FRAC of equity, split evenly
between the two sides, so net delta stays near zero and daily equity
swings stay tiny -- exactly what MPPM at gamma=10 rewards.

Execution: a leg is rebalanced only when it drifts more than BAND_FRAC of
equity from target, and the adjustment is worked in slices of at most
SLICE_USD (TWAP-style) so no single market order is large. Every order
carries the race tag mf1.<commit8>.<n>. Paper trading only; the API key
comes from the CT_API_KEY environment variable and is never committed.
"""

import json
import os
import subprocess
import sys

from venue import VenueError, order_tag, request

UNIVERSE = ["BTC", "ETH", "SOL", "HYPE", "XRP", "NEAR", "ZEC"]
KRAKEN_TICKER = {
    "BTC": "PF_XBTUSD",
    "ETH": "PF_ETHUSD",
    "SOL": "PF_SOLUSD",
    "HYPE": "PF_HYPEUSD",
    "XRP": "PF_XRPUSD",
    "NEAR": "PF_NEARUSD",
    "ZEC": "PF_ZECUSD",
}
GROSS_FRAC = 0.20
BAND_FRAC = 0.002
MIN_FUNDING = 2e-6
SLICE_USD = 250.0
MAX_SLICES_PER_LEG = 8
MAX_ORDERS_PER_RUN = 40


def fetch_json(url):
    """GET a public JSON document with curl."""
    raw = subprocess.check_output(["curl", "-fsS", "-m", "30", url])
    return json.loads(raw.decode("utf-8"))


def market_snapshot():
    """Return {base: (mark_price, hourly_funding)} for the universe."""
    tickers = fetch_json("https://futures.kraken.com/derivatives/api/v3/tickers")
    marks = {row["symbol"]: float(row["markPrice"]) for row in tickers["tickers"]}
    snapshot = {}
    for base in UNIVERSE:
        url = f"https://www.okx.com/api/v5/public/funding-rate?instId={base}-USDT-SWAP"
        rows = fetch_json(url)["data"]
        # OKX quotes an 8-hour rate; the sign is what the strategy trades.
        hourly = float(rows[0]["fundingRate"]) / 8.0
        snapshot[base] = (marks[KRAKEN_TICKER[base]], hourly)
    return snapshot


def target_book(equity, snapshot):
    """Signed dollar target per base: equal gross long and short."""
    receiving_long = [b for b, (_, f) in snapshot.items() if f < -MIN_FUNDING]
    receiving_short = [b for b, (_, f) in snapshot.items() if f > MIN_FUNDING]
    targets = {}
    if receiving_long and receiving_short:
        half = equity * GROSS_FRAC / 2.0
        for base in receiving_long:
            targets[base] = half / len(receiving_long)
        for base in receiving_short:
            targets[base] = -half / len(receiving_short)
    return targets, receiving_long, receiving_short


def slices_for(delta):
    """Split one leg adjustment into TWAP slices of at most SLICE_USD."""
    count = min(MAX_SLICES_PER_LEG, max(1, int(abs(delta) // SLICE_USD) + 1))
    return [delta / count] * count


def place_slice(api_key, commit8, symbol, signed_usd):
    """Submit one tagged market slice; return True when accepted."""
    body = {
        "client_order_id": order_tag(commit8),
        "symbol": symbol,
        "asset_class": "crypto",
        "side": "buy" if signed_usd > 0 else "sell",
        "type": "market",
        "notional": f"{abs(signed_usd):.2f}",
        "time_in_force": "gtc",
    }
    try:
        accepted = request("POST", "/v1/orders", api_key, body)
    except VenueError as problem:
        print(f"  refused {symbol}: {problem}", file=sys.stderr)
        return False
    status = accepted.get("order", {}).get("status")
    print(f"  {body['side']} ${body['notional']} {symbol} -> {status}")
    return True


def main():
    api_key = os.environ["CT_API_KEY"]
    commit8 = os.environ["RACE_COMMIT8"].lower()
    account = request("GET", "/v1/account", api_key)
    equity = float(account["equity"])
    positions = request("GET", "/v1/positions", api_key).get("items", [])
    held_qty = {row["symbol"]: float(row["qty"]) for row in positions}
    snapshot = market_snapshot()
    targets, longs, shorts = target_book(equity, snapshot)
    print(f"equity={equity:.2f} longs={longs} shorts={shorts}")
    placed = 0
    for base in UNIVERSE:
        price, funding = snapshot[base]
        symbol = f"{base}-PERP.HYPERLIQUID"
        current = held_qty.get(symbol, 0.0) * price
        target = targets.get(base, 0.0)
        delta = target - current
        print(f"{base} px={price} funding={funding:.8f} "
              f"current=${current:.0f} target=${target:.0f}")
        if abs(delta) < equity * BAND_FRAC:
            continue
        for piece in slices_for(delta):
            if placed >= MAX_ORDERS_PER_RUN:
                print("per-run order cap reached; remaining legs wait")
                break
            if place_slice(api_key, commit8, symbol, piece):
                placed += 1
    print(f"orders placed this run: {placed}")


if __name__ == "__main__":
    main()
