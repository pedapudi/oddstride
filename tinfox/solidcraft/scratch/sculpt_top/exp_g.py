from lab import *
from exp_a import outline
import sys, math
stage=sys.argv[1] if len(sys.argv)>1 else "shell"
pars = [P("en_x0","-145 mm"),P("en_x1","105 mm"),P("en_hy","97 mm"),P("en_z0","deck_z + sheet_t"),
        P("en_top","111 mm"),P("en_rf","46 mm"),P("en_rr","36 mm"),P("en_ch","20 mm"),P("en_sr","30 mm"),P("en_er","3 mm"),
        P("en_lean","1.5 deg"),P("en_wall","3 mm")]
t=math.tan(math.radians(1.5))
cm = pars + outline("CoverOutline","en_z0","en_x0","en_x1","en_hy","en_rf","en_rr")
cm += [C("solid.extrude", distance="en_top - en_z0", taper="-en_lean", operation="new", body_name="Enclosure", name="CoverBlock")]
yt = 97 - 58.575*t
cm += [C("solid.chamfer", edges=[[0, yt, 111]], distance="en_ch", body="Enclosure", name="ShoulderFlank")]
zl = 111 - 20*math.cos(math.radians(1.5)); yl = 97 - (zl-52.425)*t
cm += [C("solid.fillet", edges=[[0, yl, zl]], radius="en_sr", body="Enclosure", name="ShoulderRound")]
cm += [C("solid.fillet", edges=[[0, yt-20, 111]], radius="en_er", body="Enclosure", name="RoofEdge")]
if stage=="shell":
    cm += [C("solid.shell", faces=[[0,0,52.425]], thickness="en_wall", name="CoverShell")]
ok,out,dt,r = run(cm, save=f"g_{stage}.sc", name=f"g_{stage}")
if ok: print(stage, json.dumps(summ(measure(f"g_{stage}.sc"))))
if ok: print([ (t['command'], round(t['ms'])) for t in out.get('timings',[]) if t['ms']>30], out.get('total_ms'))
