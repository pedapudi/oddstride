"""Stationary outlet routes and the assembled follow-up body."""
import json
from dataclasses import replace

import numpy as np

from dfma_views import PART_ORDER, base, boards, extra, translation
from harness_interfaces import sources
from harness_raceway import outlet_stubs
from study import HERE, box, build, cmd, ins
from working_harness import LEGS, linework


def runs():
    motors, ports = sources()
    routes = [p for p in outlet_stubs() if p.leg.startswith("R")]
    target = {"Roll": (80.,49.,-57.), "Hip": (91.,48.,-61.),
              "Knee": (111.,49.,-55.)}
    for leg in ("FL","FR"):
        _, side = LEGS[leg]
        for role, (x,y,z) in target.items():
            port=motors[leg+role]
            # A side-exit right-angle mate must turn the current path
            # inside its rigid contact block. The flexible cable then
            # starts tangent to X inside the tuck exclusion envelope.
            a=port.point(7.)
            a[0]+=8.05
            path=[a,a+[12.9,0.,0.],[x,side*y,z]]
            routes.append(linework("Fixed"+leg+role,leg,path,4.68,12.9))
    core=ports["Core"]
    ports["Core"]=replace(core,mouth=core.mouth+[-5.5,0.,0.],boot_length=19.6)
    hi,lo = (ports[k].point(ports[k].boot_length) for k in ("Power","Core"))
    riser = lo[0]+18.2
    # Turn aft at the right-angle plug, behind the front shin's
    # positive-roll tuck projection. Descend outboard of both PCBs.
    p=[hi,[hi[0],112.,hi[2]],[-17.,112.,hi[2]],[-17.,-77.,hi[2]],
       [-17.,-77.,lo[2]],[riser,-77.,lo[2]],[riser,lo[1],lo[2]],lo]
    link=linework("PdnLinkFixed","BAT",p,9.,18.)
    return routes,motors,link,ports


def parts():
    routes, motors, link, ports = runs()
    p=[a for r in routes for a in r.commands]
    p += [a for k,v in motors.items() for a in v.commands("Boot"+k)]
    build("CloseFixedOutlets",p)
    p=[a for k,v in ports.items() for a in v.commands("LinkMate"+k)]
    build("ClosePowerLink",p+link.commands)
    p=[box("InternalLinkChannel",[44.3,-47.,51.55],[57.7,114.,64.95],"cut","PrintBay")]
    build("CloseBayChannel",p,HERE/"CloseBay.sc")
    # Fractional pan relief determined by the crossing's lower support.
    pan=[
        box("BarrelLeadPass", [124.,-48.,-57.5], [133.8,-28.,-40.],"cut","ExtendedPan"),
        box("BarrelLeadPass", [124.,28.,-57.5], [133.8,48.,-40.],"cut","ExtendedPan"),
    ]
    front=[r for r in routes if r.leg.startswith("F")]

    def chase(target, cable, gap):
        commands=[]
        for p in cable.commands:
            token=p["command"]
            if token.startswith(("material.","appearance.")):
                continue
            args=dict(p["params"])
            if token=="solid.pipe":
                args["diameter"]+=2*gap
            commands.append(cmd(token,**args))
        commands.append(cmd("solid.combine",target=target,tools=[cable.name],operation="cut"))
        return commands

    for cable in front:
        pan += chase("ExtendedPan",cable,2.15)
    build("ClosePanLeadPass",pan,HERE/"ClosePan.sc")
    upper=[
        box("AftLinkRiser",[-24.,-84.,18.],[-10.,-69.8,53.], "cut", "CrownWithTail"),
    ]
    build("CloseUpperWithLink",upper+chase("CrownWithTail",link,2.15),HERE/"CloseUpper.sc")
    seals=[]
    for leg in LEGS:
        for half in ("Top","Bottom"):
            n=f"CloseSeal{leg}{half}"
            path=HERE/(n+".sc")
            if leg.startswith("F"):
                edits=[p for r in front if r.leg==leg for p in chase("ExtendedPan",r,2.0)]
                build(n+"Channel",edits,path)
                path=HERE/(n+"Channel.sc")
            seals.append(ins(path,n))
    build("CloseSplitSeals",seals)
    data={r.name:{"length_mm":r.length,"radius_mm":r.radius,"points":r.points,
                  "diameter_mm":r.diameter} for r in [*routes,link]}
    (HERE/"CloseFixedLengths.json").write_text(json.dumps(data,indent=1)+"\n")


REPLACEMENTS = {
    "DfmaUpper":"CloseUpperWithLink","DfmaBay":"CloseBayChannel","DfmaBayLid":"CloseBayLid",
    "DfmaHead":"CloseHead","DfmaPan":"ClosePanLeadPass","DfmaRack":"CloseRack",
    "DfmaBridge":"CloseBridgeCapture",
}


def body(door=True):
    p=base(full=True,packs=True,optics=True)
    p += extra(REPLACEMENTS.get(k,k) for k in PART_ORDER)
    p += boards(("Front","Rear","Logic"))
    p += [ins(HERE/"HarnessBoardCore.sc","CircuitCore",translation(-5.5,0,0)),
          ins(HERE/"HarnessBoardPower.sc","CircuitPower")]
    p += extra(["CloseSplitSeals","CloseRailCatches","CloseFixedOutlets","ClosePowerLink"])
    if door:
        p += extra(["CloseAccessDoor"])
    return p


if __name__=="__main__":
    parts()
    build("CloseInstalled", body())
