"""Shared predicted.gg REST helpers (stdlib + curl transport)."""
import json,os,subprocess,time
API="https://predicted.gg"
def call(method,path,key=None,body=None):
    cmd=["curl","-fsS","--http1.1","-m","45","-X",method,API+path]
    if key: cmd+=["-H","Authorization: Bearer "+key]
    if body is not None: cmd+=["-H","Content-Type: application/json","-d",json.dumps(body)]
    return json.loads(subprocess.check_output(cmd))
def tag(commit8):
    return f"mf1.{commit8}.{int(time.time()*1000)%100000000}"
