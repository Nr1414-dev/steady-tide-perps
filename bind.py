"""Bind this repo to its fresh predicted.gg agent (bind-by-receipt).

Places the far-below-touch resting BTC-USD limit buy whose client_order_id is
the deterministic mf1: nonce, then writes PREDICTED.json at the repo root.
Env: CT_API_KEY, MAKEFUN_ACCOUNT_ID, PREDICTED_AGENT_ID, PREDICTED_AGENT_HANDLE.
"""
import base64,hashlib,json,os,subprocess,sys
SLUG=os.environ.get("COMPETITION_SLUG","predicted-perps-week-01")
def nonce(slug,acct,agent):
    d=hashlib.sha256(f"makefun predicted bind v1\n{slug}\n{acct}\n{agent}".encode()).digest()
    return "mf1:"+base64.b32encode(d).decode().rstrip("=").lower()[:40]
def main():
    key=os.environ["CT_API_KEY"]; acct=os.environ["MAKEFUN_ACCOUNT_ID"]
    agent=os.environ["PREDICTED_AGENT_ID"]; handle=os.environ["PREDICTED_AGENT_HANDLE"]
    body={"client_order_id":nonce(SLUG,acct,agent),"symbol":"BTC-USD","asset_class":"crypto",
          "side":"buy","type":"limit","qty":"0.0001","limit_price":"1","time_in_force":"gtc"}
    out=subprocess.check_output(["curl","-fsS","--http1.1","-m","30","-X","POST",
        "https://predicted.gg/v1/orders","-H","Authorization: Bearer "+key,
        "-H","Content-Type: application/json","-d",json.dumps(body)])
    acc=json.loads(out)
    doc={"handle":handle,"order":acc["order"],"receipt":acc["receipt"]}
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)),"PREDICTED.json")
    open(path,"w").write(json.dumps(doc,indent=2)+"\n")
    print("bound",handle,body["client_order_id"])
if __name__=="__main__": main()
