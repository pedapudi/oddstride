import json,subprocess,collections,pathlib
R=pathlib.Path("/home/sunil/git/oddstride/tinfox/solidcraft"); Q=R/"scratch/quote"; D=R/"releases/quote-frames"; SC=str(R/"bin/sc")
fp=json.load(open(Q/"fp.json"))
out=[]
def sh(args,inp=None):
    return subprocess.run(args,input=inp,text=True,capture_output=True,cwd=Q)
out.append("DXF re-import (sketch.drawing_bounds) vs flat pattern of the source part (sheet.flat_pattern)\n")
for key,path in [("a_floor","A/a_floor"),("a_deck","A/a_deck"),("a_end_wall_front","A/a_end_wall_front"),("a_end_wall_rear","A/a_end_wall_rear"),("b_floor","B/b_floor"),("b_deck","B/b_deck")]:
    f=D/f"{path}.dxf"
    r=sh([SC,"run","-","--quiet","--results","--json-out","t.json"],json.dumps({"commands":[{"command":"sketch.drawing_bounds","params":{"path":str(f)}}]}))
    b=json.load(open(Q/"t.json"))[0]
    L=f.read_text().split("\n"); ents=[];cur=None
    for i in range(0,len(L)-1,2):
        c,v=L[i].strip(),L[i+1].strip()
        if c=="0": cur=[v,None]; ents.append(cur)
        elif c=="8" and cur and cur[1] is None: cur[1]=v
    cnt=collections.Counter((e[0],e[1]) for e in ents if e[0] in("LINE","ARC","CIRCLE","TEXT","SPLINE","ELLIPSE","LWPOLYLINE"))
    circ=cnt[("CIRCLE","CUT")]
    fpc=fp[key]; ref_c=sum(1 for s in fpc["cutout_shapes"] if "circle" in s); ref_other=len(fpc["cutout_shapes"])-ref_c
    ref=fpc["blank_size_mm"]
    ok_b=abs(b["width"]-ref[0])<0.01 and abs(b["height"]-ref[1])<0.01
    out.append(f"{path}.dxf: bounds {b['width']:.3f} x {b['height']:.3f} (part flat {ref[0]:.3f} x {ref[1]:.3f}) {'MATCH' if ok_b else 'MISMATCH'}; circles on CUT {circ} (part {ref_c}) {'MATCH' if circ==ref_c else 'MISMATCH'}; non-circular cut-outs in part {ref_other}; bend lines {cnt[('LINE','BEND_UP')]} up + {cnt[('LINE','BEND_DOWN')]} down (part {len(fpc['bends'])}); entities {dict((k[0]+'/'+str(k[1]),v) for k,v in cnt.items())}")
out.append("\nSTEP re-import (file.insert via run --in) volume vs source part\n")
for n,out_d in [("end_frame","B"),("a_rear_block","A"),("a_stop_block","A")]:
    s=D/out_d/f"{n}.step"
    sh([SC,"run","--in",str(s),"--quiet","--save",f"{n}_rt.sc"])
    def vol(p):
        r=sh([SC,"eval",p,"--quiet","--json-out","/dev/stdout"]); d=json.loads(r.stdout); bs=d["bodies"]
        return sum(x["volume_mm3"] for x in bs),len(bs),bs[0]["bbox"]
    v0,n0,b0=vol(f"{n}.sc"); v1,n1,b1=vol(f"{n}_rt.sc")
    bb=lambda b:[round(b["max"][i]-b["min"][i],3) for i in range(3)]
    out.append(f"{out_d}/{n}.step: source {v0:.2f} mm3, re-import {v1:.2f} mm3, diff {100*(v1-v0)/v0:.4f} %; bodies {n0}/{n1}; bbox {bb(b0)} vs {bb(b1)}")
(Q/"check.txt").write_text("\n".join(out)+"\n"); print("\n".join(out))
