from lab import *
from exp_a import outline
import sys
X0,X1,HY,RF,RR,Z0 = -145,105,97,46,34,52.425
prof = [(Z0-1,0,0,0),(85,0.85,0.85,0.85),(98,4,6,4),(105,10,15,10),(109.6,22,30,22),(111,45,55,45)]
def secs(prof, tag):
    cm=[]; names=[]
    for i,(z,ds,df,dr) in enumerate(prof):
        x0=X0+dr; x1=X1-df; hy=HY-ds
        rf=max(RF-df,6); rr=max(RR-dr,6)
        n=f"{tag}S{i}"; names.append(n)
        cm += outline(n, f"{z} mm", f"{x0} mm", f"{x1} mm", f"{hy} mm", f"{rf} mm", f"{rr} mm")
    return cm, names
stage=sys.argv[1]
cm, names = secs(prof, "O")
a,st = (stage.split("s")+["1"])[:2] if stage!="none" else (None,None)
lv = None if stage=="none" else [None, {"angle": float(a), "strength": float(st)}]
p = dict(sections=[{"sketch": n} for n in names], operation="new", body_name="Enclosure", name="OuterLoft")
if lv: p["leave"]=lv
cm += [C("solid.loft", **p)]
ok,out,dt,r = run(cm, save=f"e_{stage}.sc", name=f"e_{stage}", with_shared=False)
if ok: print(stage, json.dumps(summ(measure(f"e_{stage}.sc"))))
