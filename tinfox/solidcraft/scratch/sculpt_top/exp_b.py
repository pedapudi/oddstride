from lab import *
from exp_a import outline, pars
import sys
stage = sys.argv[1]
cm = pars + outline("CoverOutline","en_z0","en_x0","en_x1","en_hy","en_rf","en_rr")
cm += [C("solid.extrude", distance="en_top - en_z0", taper="-en_lean", operation="new", body_name="Enclosure", name="CoverBlock")]
ytop = 97 - 58.575*0.026186
if stage.startswith("crown"):
    # crown: intersect with a cylinder along X, R = en_cr, apex at en_top
    cm += [P("en_cr","1800 mm"),
           C("solid.cylinder", radius="en_cr", height="400 mm", base=["-200 mm", 0, "en_top - en_cr"], axis="X", operation="intersect", targets=["Enclosure"], name="Crown")]
if stage.startswith("dome"):
    cm2 = pars + outline("CoverOutline","en_z0","en_x0","en_x1","en_hy","en_rf","en_rr")
    cm = cm2 + [C("solid.extrude", distance="95 mm - en_z0", operation="new", body_name="Enclosure", name="CoverBlock"),
          C("solid.dome", face=[0,0,95], height="16 mm", name="Dome")]
if stage in ("fillet","shell","crown_fillet","crown_shell"):
    cm += [C("solid.fillet", edges=[[0, ytop, 111 - (ytop**2)/3600 if stage.startswith('crown') else 111]], radius="en_sr", name="ShoulderRound")]
if stage in ("shell","crown_shell","dome_shell"):
    cm += [C("solid.shell", faces=[[0,0,52.425]], thickness="en_wall", name="CoverShell")]
ok,out,dt,r = run(cm, save=f"b_{stage}.sc", name=f"b_{stage}")
if ok: print(json.dumps(summ(measure(f"b_{stage}.sc")))) 
if ok: print([ (t['command'], round(t['ms'])) for t in out.get('timings',[]) if t['ms']>50], out.get('total_ms'))
