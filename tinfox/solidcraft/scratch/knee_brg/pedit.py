import json,sys,subprocess,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from build import shared_params
ov={"shin_len":"160 mm","crank_r":"30 mm"}
for k,v in ov.items():
    sp=[c for c in shared_params()]
    for c in sp:
        if c["params"]["name"]==k: c["params"]["expression"]=v
    assert any(c["params"]["name"]==k and c["params"]["expression"]==v for c in sp)
    for part in ("shin_inner","shin_outer","shin_spine"):
        cmds=sp+json.load(open(ROOT/f"parts/{part}.json"))["commands"]
        r=subprocess.run([str(ROOT/"bin/sc"),"run","-","--quiet"],input=json.dumps({"commands":cmds}),capture_output=True,text=True)
        print(k,v,part,"ok" if r.returncode==0 else "FAIL "+r.stderr[-300:])
