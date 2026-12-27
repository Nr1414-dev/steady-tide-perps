"""Steady Tide Perps: market-neutral funding harvest on Hyperliquid perps.

Each run: read funding signs from OKX public API and marks from Kraken Futures, long the
perps with negative funding (longs receive funding) and short the perps with
positive funding (shorts receive), equal gross on both sides, total gross
capped at GROSS_FRAC of equity. Net delta stays near zero, so daily equity
swings stay small -- what MPPM(gamma=10) rewards. Rebalance only when a leg
is off target by more than BAND_FRAC of equity or its funding sign flips.
Every order is tagged mf1.<commit8>.<n>. Paper only; key from env CT_API_KEY.
"""
import json,os,subprocess,sys
from venue import call,tag
SYMBOLS=["BTC","ETH","SOL","HYPE","XRP","NEAR","ZEC"]
GROSS_FRAC=0.20; BAND_FRAC=0.004; MIN_FUNDING=2e-6
KRAKEN={"BTC":"PF_XBTUSD","ETH":"PF_ETHUSD","SOL":"PF_SOLUSD","HYPE":"PF_HYPEUSD","XRP":"PF_XRPUSD","NEAR":"PF_NEARUSD","ZEC":"PF_ZECUSD"}
def market_data():
    out=subprocess.check_output(["curl","-fsS","-m","30","https://futures.kraken.com/derivatives/api/v3/tickers"])
    marks={t["symbol"]:float(t["markPrice"]) for t in json.loads(out)["tickers"]}
    data={}
    for s in SYMBOLS:
        out=subprocess.check_output(["curl","-fsS","-m","30",f"https://www.okx.com/api/v5/public/funding-rate?instId={s}-USDT-SWAP"])
        funding=float(json.loads(out)["data"][0]["fundingRate"])/8.0  # 8h rate -> hourly approx, sign is what matters
        data[s]=(marks[KRAKEN[s]],funding)
    return data
def main():
    key=os.environ["CT_API_KEY"]; commit8=os.environ["RACE_COMMIT8"].lower()
    acct=call("GET","/v1/account",key); equity=float(acct["equity"])
    pos={p["symbol"]:float(p["qty"]) for p in call("GET","/v1/positions",key).get("items",[])}
    market=market_data()
    longs=[s for s,(px,f) in market.items() if f<-MIN_FUNDING]
    shorts=[s for s,(px,f) in market.items() if f>MIN_FUNDING]
    targets={}
    if longs and shorts:
        for s in longs: targets[s]=equity*GROSS_FRAC/2/len(longs)
        for s in shorts: targets[s]=-equity*GROSS_FRAC/2/len(shorts)
    print(f"equity={equity:.2f} longs={longs} shorts={shorts}")
    for s in SYMBOLS:
        px,funding=market[s]; sym=f"{s}-PERP.HYPERLIQUID"
        current=pos.get(sym,0.0)*px; target=targets.get(s,0.0); delta=target-current
        print(f"{s} px={px} funding={funding:.8f} current=${current:.0f} target=${target:.0f}")
        if abs(delta)<equity*BAND_FRAC: continue
        body={"client_order_id":tag(commit8),"symbol":sym,"asset_class":"crypto",
              "side":"buy" if delta>0 else "sell","type":"market",
              "notional":f"{abs(delta):.2f}","time_in_force":"gtc"}
        try:
            acc=call("POST","/v1/orders",key,body)
            print(" order",body["side"],body["notional"],sym,acc.get("order",{}).get("status"),acc.get("receipt",{}).get("order_id"))
        except Exception as e: print(" refused",sym,str(e)[:300],file=sys.stderr)
if __name__=="__main__": main()
