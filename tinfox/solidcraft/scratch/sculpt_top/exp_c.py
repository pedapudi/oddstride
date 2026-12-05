from lab import *
from exp_a import outline
import sys
X0,X1,HY,RF,RR,Z0 = -145,105,97,46,34,52.425
# (z, d_side, d_front, d_rear)
prof = [(Z0,0,0,0),(85,0.85,0.85,0.85),(98,4,6,4),(105,10,15,10),(109.6,20,32,20)]
apex = 111
def secs(prof, tag, w=0.0):
    cm=[]; names=[]
    for i,(z,ds,df,dr) in enumerate(prof):
        x0=X0+dr+w; x1=X1-df-w; hy=HY-ds-w
        rf=max(RF-df-w,4); rr=max(RR-dr-w,4)
        n=f"{tag}S{i}"; names.append(n)
        cm += outline(n, f"{z} mm", f"{x0} mm", f"{x1} mm", f"{hy} mm", f"{rf} mm", f"{rr} mm")
    return cm, names
stage=sys.argv[1]
cm, names = secs(prof, "O")
x0=X0+prof[-1][3]; x1=X1-prof[-1][2]
cm += [C("sketch.create", plane="XY", offset=f"{apex} mm", name="OApex"), C("sketch.point", point=[(x0+x1)/2, 0]), C("sketch.finish")]
secl = [{"sketch": n} for n in names] + [{"sketch": "OApex", "point": "p1", "tip": "tangent"}]
if stage == "noapex": secl = secl[:-1]
cm += [C("solid.loft", sections=secl, operation="new", body_name="Enclosure", name="OuterLoft")]
if stage == "shell":
    cm += [C("solid.shell", faces=[[0,0,52.425]], thickness="3 mm", name="CoverShell")]
if stage == "inner":
    w=3.0
    iprof=[(Z0-1,0,0,0)]+[(z-w*(0.3 if i<2 else 1.0),ds,df,dr) for i,(z,ds,df,dr) in enumerate(prof[1:],1)]
    ci, inames = secs(iprof, "I", w)
    cm += ci
    cm += [C("sketch.create", plane="XY", offset=f"{apex-w} mm", name="IApex"), C("sketch.point", point=[(x0+x1)/2, 0]), C("sketch.finish")]
    cm += [C("solid.loft", sections=[{"sketch": n} for n in inames] + [{"sketch":"IApex","point":"p1","tip":"tangent"}], operation="cut", targets=["Enclosure"], name="InnerLoft")]
ok,out,dt,r = run(cm, save=f"c_{stage}.sc", name=f"c_{stage}", with_shared=False)
if ok: print(json.dumps(summ(measure(f"c_{stage}.sc")))) 
if ok: print([ (t['command'], round(t['ms'])) for t in out.get('timings',[]) if t['ms']>50], out.get('total_ms'))
