"""Print the stationary combs and the two sides of each gland into their skins."""
import argparse
import json

from fixed_design import export_one
from port_layout import DIR, HERE, cmd, ins, make, read, study


def joined(name, base, body, components, lands):
    ops = [ins(path, label) for label, path in components]
    tools = [label for label, _ in components]
    for index, (x0,x1,y0,y1,z0,z1) in enumerate(lands):
        rib = f"PrintLand{index+1}"
        ops.extend(study.rounded(rib,"XY",z0,[x0,y0],[x1,y1],.55,z1-z0))
        tools.append(rib)
    ops.append(cmd("solid.combine",target=body,tools=tools,operation="join"))
    make(name,ops,base)
    make(name+"Measure",[cmd("inspect.measure")],DIR/(name+".sc"),keep=False,results=True)
    result=json.loads((DIR/(name+"Measure_out.json")).read_text())[-1]["bodies"]
    if len(result)!=1:
        raise ValueError(f"{name} contains {len(result)} separate bodies")
    export_one(name)


def retention():
    sources={c["params"]["name"]:c["params"]["path"] for c in read(DIR/"AnchorGlands.json")}
    for label, path in sources.items():
        name="ReleaseLiner"+label
        if label in ("RLTop","RRTop"):
            # The detached inside lip follows the pan, so its removal
            # leaves the cable's side of the split open.
            make(name,[cmd("solid.remove",bodies=["ExtendedPan (1)"]),
                       cmd("body.rename",body="ExtendedPan",name=name)],path)
            inside="ReleaseInner"+label[:2]
            make(inside,[cmd("solid.remove",bodies=["ExtendedPan"]),
                         cmd("body.rename",body="ExtendedPan (1)",name=inside)],path)
        else:
            make(name,[cmd("body.rename",body="ExtendedPan",name=name)],path)

    def component(label):
        name="ReleaseLiner"+label
        return (name,DIR/(name+".sc"))

    def mirrored(x0,x1,y0,y1,z0,z1,sy):
        y0,y1=sorted((sy*y0,sy*y1))
        return x0,x1,y0,y1,z0,z1

    for sy, hand, side, base, body in (
        (-1,"Right","R",DIR/"ReleaseCrown.sc","CrownWithTail"),
        (1,"Left","L",HERE/"CloseAccessDoor.sc","CrownWithTail"),
    ):
        lands=[mirrored(*values,sy) for values in (
            (27.5,35.5,106.5,116.,-1.25,1.3),
            (56.,63.5,105.,116.,-1.25,1.3),
            (-42.,-33.,114.1,116.7,-1.1,1.3),
            (-57.5,-51.,114.1,116.7,-1.1,1.3),
        )]
        joined(f"Release{hand}GlandSkin",base,body,
               [component("F"+side+"Top"),component("R"+side+"Top")],lands)

    lands=[]
    for sy in (-1,1):
        specs=[
            (27.5,31.8,38.75,41.0,-50.55,-47.65),
            (-86.,-80.,39.65,43.45,-50.5,-48.55),
            (-36.,-28.,39.65,43.45,-50.5,-48.55),
            (-89.,-80.,42.,46.0,-40.65,-38.1),
            (73.0,77.5,24.,40.,-66.55,-63.7),
            (73.0,77.5,37.65,40.,-64.1,-59.15),
        ]
        if sy>0:
            specs.append((68.5,72.3,39.55,42.4,-50.5,-48.8))
        lands.extend(mirrored(*values,sy) for values in specs)
    pieces=[component(leg+"Bottom") for leg in ("FL","FR","RL","RR")]
    pieces += [(n,DIR/(n+".sc")) for n in ("ReleaseInnerRL","ReleaseInnerRR")]
    joined("ReleasePanIntegrated",DIR/"ReleasePan.sc","MotionMachinedPan",pieces,lands)


if __name__ == "__main__":
    study.ENV["TINFOX_ASM_TAG"]="mechanical_release"
    retention()
