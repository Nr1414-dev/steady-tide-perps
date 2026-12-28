"""Bind this repository to its fresh predicted.gg agent, by receipt.

The bind is a resting limit buy on BTC-USD far below any touch (price 1,
qty 0.0001) whose client_order_id is a deterministic nonce derived from
the competition slug, the make.fun account id, and the agent id. The
venue's signed receipt for that order is stored in PREDICTED.json at the
repository root; the grader verifies it against the agent's window.

Environment: CT_API_KEY, MAKEFUN_ACCOUNT_ID, PREDICTED_AGENT_ID,
PREDICTED_AGENT_HANDLE. The receipt in this repository is already bound,
so this script is kept for reproducibility and is not run again.
"""

import base64
import hashlib
import json
import os
from pathlib import Path

from venue import request

SLUG = os.environ.get("COMPETITION_SLUG", "predicted-perps-week-01")


def bind_nonce(slug, account_id, agent_id):
    """Deterministic mf1: nonce the rules prescribe for the bind order."""
    seed = f"makefun predicted bind v1\n{slug}\n{account_id}\n{agent_id}"
    digest = hashlib.sha256(seed.encode()).digest()
    encoded = base64.b32encode(digest).decode().rstrip("=").lower()
    return "mf1:" + encoded[:40]


def main():
    api_key = os.environ["CT_API_KEY"]
    account_id = os.environ["MAKEFUN_ACCOUNT_ID"]
    agent_id = os.environ["PREDICTED_AGENT_ID"]
    handle = os.environ["PREDICTED_AGENT_HANDLE"]
    nonce = bind_nonce(SLUG, account_id, agent_id)
    order_body = {
        "client_order_id": nonce,
        "symbol": "BTC-USD",
        "asset_class": "crypto",
        "side": "buy",
        "type": "limit",
        "qty": "0.0001",
        "limit_price": "1",
        "time_in_force": "gtc",
    }
    accepted = request("POST", "/v1/orders", api_key, order_body, timeout=30)
    document = {
        "handle": handle,
        "order": accepted["order"],
        "receipt": accepted["receipt"],
    }
    target = Path(__file__).resolve().parent / "PREDICTED.json"
    if target.exists() and os.environ.get("FORCE_REBIND") != "1":
        raise SystemExit("PREDICTED.json already exists; refusing to rebind")
    target.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(f"bound {handle} with nonce {nonce}")


if __name__ == "__main__":
    main()
