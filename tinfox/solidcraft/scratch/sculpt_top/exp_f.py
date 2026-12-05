from lab import *
from exp_a import outline
import sys, math
stage=sys.argv[1]
pars = [P("en_x0","-145 mm"),P("en_x1","105 mm"),P("en_hy","97 mm"),P("en_z0","deck_z + sheet_t"),
        P("en_top","111 mm"),P("en_rf","46 mm"),P("en_rr","34 mm"),P("en_sr","30 mm"),P("en_lean","1.5 deg"),P("en_wall","3 mm"),
        P("en_cr","1800 mm"), P("en_wl","en_wall/cos(en_lean)")]
def block(tag, d, body, op="new", tgt=None):
    # d: offset expression ("0 mm" outer, "en_wall" inner)
    cm = outline(f"{tag}Outline", "en_z0 - 1 mm" if tag=="I" else "en_z0", f"(en_x0 + {d if tag=='O' else 'en_wl'})", f"(en_x1 - {d if tag=='O' else 'en_wl'})",
                 f"(en_hy - {d if tag=='O' else 'en_wl'})", f"(en_rf - {d if tag=='O' else 'en_wl'})", f"(en_rr - {d if tag=='O' else 'en_wl'})")
    h = "en_top - en_z0" if tag=="O" else "en_top - en_wall - en_z0 + 1 mm"
    cm += [C("solid.extrude", distance=h, taper="-en_lean", operation="new", body_name=body, name=f"{tag}Block")]
    if "cyl" in stage:
        cm += [C("solid.cylinder", radius=f"en_cr - {d}", height="400 mm", base=["-200 mm", 0, "en_top - en_cr"], axis="X", operation="intersect", targets=[body], name=f"{tag}Crown")]
    if "sph" in stage:
        cm += [C("solid.sphere", radius=f"en_cr - {d}", center=["-20 mm", 0, "en_top - en_cr"], operation="intersect", targets=[body], name=f"{tag}Crown")]
    return cm
cm = pars + block("O","0 mm","Enclosure")
yt = 97 - 58.575*math.tan(math.radians(1.5))
cm += [C("solid.fillet", edges=[[0, yt, 111 - yt**2/3600]], radius="en_sr", body="Enclosure", name="ShoulderRound")]
cm += block("I","en_wall","Inner")
yi = 97 - 3/math.cos(math.radians(1.5)) - (108-51.425)*math.tan(math.radians(1.5))
cm += [C("solid.fillet", edges=[[0, yi, 108 - yi**2/(2*1797)]], radius="en_sr - en_wall", body="Inner", name="InnerRound")]
cm += [C("solid.combine", target="Enclosure", tools=["Inner"], operation="cut", name="Hollow")]
ok,out,dt,r = run(cm, save=f"f_{stage}.sc", name=f"f_{stage}")
if ok: print(stage, json.dumps(summ(measure(f"f_{stage}.sc"))))
if ok: print([ (t['command'], round(t['ms'])) for t in out.get('timings',[]) if t['ms']>50], out.get('total_ms'))
