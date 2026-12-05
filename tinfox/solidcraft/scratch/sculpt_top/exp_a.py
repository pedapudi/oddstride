from lab import *
def outline(name, z, x0, x1, hy, rf, rr):
    return [C("sketch.create", plane="XY", offset=z, name=name),
     C("sketch.line", points=[[f"{x0} + {rr}", f"-{hy}"], [f"{x1} - {rf}", f"-{hy}"]]),
     C("sketch.arc.center_point", center=[f"{x1} - {rf}", f"-{hy} + {rf}"], start="l1.end", end=[x1, f"-{hy} + {rf}"], clockwise=False),
     C("sketch.line", points=["a1.end", [x1, f"{hy} - {rf}"]]),
     C("sketch.arc.center_point", center=[f"{x1} - {rf}", f"{hy} - {rf}"], start="l2.end", end=[f"{x1} - {rf}", hy], clockwise=False),
     C("sketch.line", points=["a2.end", [f"{x0} + {rr}", hy]]),
     C("sketch.arc.center_point", center=[f"{x0} + {rr}", f"{hy} - {rr}"], start="l3.end", end=[x0, f"{hy} - {rr}"], clockwise=False),
     C("sketch.line", points=["a3.end", [x0, f"-{hy} + {rr}"]]),
     C("sketch.arc.center_point", center=[f"{x0} + {rr}", f"-{hy} + {rr}"], start="l4.end", end="l1.start", clockwise=False),
     C("sketch.finish")]
pars = [P("en_x0","-145 mm"),P("en_x1","105 mm"),P("en_hy","97 mm"),P("en_z0","deck_z + sheet_t"),
        P("en_top","111 mm"),P("en_rf","46 mm"),P("en_rr","34 mm"),P("en_sr","30 mm"),P("en_lean","1.5 deg"),P("en_wall","3 mm")]
base = pars + outline("CoverOutline","en_z0","en_x0","en_x1","en_hy","en_rf","en_rr") + [
  C("solid.extrude", distance="en_top - en_z0", operation="new", body_name="Enclosure", name="CoverBlock")]
if __name__ == "__main__":
    import sys
    if __name__ != "__main__": pass
    stage = sys.argv[1]
    cm = list(base)
    if stage in ("draft","fillet","shell"):
        cm += [C("solid.draft", faces=[[0,97,80],[0,-97,80],[105,0,80],[-145,0,80],
              [105-46+46*0.7071, 97-46+46*0.7071, 80],[105-46+46*0.7071, -(97-46+46*0.7071), 80],
              [-145+34-34*0.7071, 97-34+34*0.7071, 80],[-145+34-34*0.7071, -(97-34+34*0.7071), 80]],
              angle="en_lean", neutral={"origin":[0,0,"en_z0"],"normal":[0,0,1]}, pull=[0,0,1], name="WallLean")]
    if stage in ("fillet","shell"):
        cm += [C("solid.fillet", edges=[[0, 97-58.575*0.02619, 111]], radius="en_sr", name="ShoulderRound")]
    if stage == "shell":
        cm += [C("solid.shell", faces=[[0,0,52.425]], thickness="en_wall", name="CoverShell")]
    ok,out,dt,r = run(cm, save=f"a_{stage}.sc", name=f"a_{stage}")
    if ok: print(json.dumps(summ(measure(f"a_{stage}.sc")))) 
    if ok: print([ (t['command'], round(t['ms'])) for t in out.get('timings',[]) if t['ms']>20])
