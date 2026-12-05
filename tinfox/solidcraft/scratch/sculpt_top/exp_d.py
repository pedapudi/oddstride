from lab import *
from exp_a import outline
import sys, math
X0,X1,HY,RF,RR,Z0 = -145,105,97,46,34,52.425
prof = [(Z0-1,0,0,0),(85,0.85,0.85,0.85),(98,4,6,4),(105,10,15,10),(109.2,22,34,22)]
apex = 111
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
cm += [C("surface.loft", sections=[{"sketch": n} for n in names], name="SkinLoft", body_name="Skin")]
z,ds,df,dr = prof[-1]; x0=X0+dr; x1=X1-df; hy=HY-ds; rf=max(RF-df,6); rr=max(RR-dr,6)
xc=(x0+x1)/2
loop=[[xc, hy, z],[xc,-hy,z],[x1,0,z],[x0,0,z],
      [x1-rf+rf*0.7071, hy-rf+rf*0.7071, z],[x1-rf+rf*0.7071, -(hy-rf+rf*0.7071), z],
      [x0+rr-rr*0.7071, hy-rr+rr*0.7071, z],[x0+rr-rr*0.7071, -(hy-rr+rr*0.7071), z]]
g = stage.split("_")[0]
patch = dict(edges=loop, body="Skin", continuity=g, name="RoofPatch", body_name="Roof")
if "pt" in stage: patch["points"]=[[xc,0,apex]]
if "cr" in stage: patch["crown"]=float(stage.split("cr")[1].split("_")[0])
cm += [C("surface.patch", **patch)]
cm += [C("surface.stitch", bodies=["Skin","Roof"], name="Stitch", body_name="Outer")]
if "thk" in stage:
    cm += [C("surface.thicken", bodies=["Outer"], thickness="-3 mm", operation="new", name="Thicken")]
ok,out,dt,r = run(cm, save=f"d_{stage}.sc", name=f"d_{stage}", with_shared=False)
if ok:
    m=measure(f"d_{stage}.sc"); print(json.dumps(summ(m))[:1500])
    print([ (t['command'], round(t['ms'])) for t in out.get('timings',[]) if t['ms']>50], out.get('total_ms'))
