"""The shared H 0 stack and first-order air and plate calculations."""
import math
import struct
from model import D, ROOT, commands, op, sc, write, box, paint, insert, rounded

source = commands(ROOT / "scratch/elec_layout/install/board_stack.json")
DECK = 52.425
ZPCB = DECK + 6
TOP_CAP = ZPCB + 1.6 + 25
BRICK_LID = ZPCB + 1.6 + 14.9
CORE_PARTS_TOP = 82.425 + 1.6 + 21.5


def common(indices, pdn):
    shared = [op("parameters.add", name=n, expression=v)
              for n,v in {"deck_z":"49.25 mm","sheet_t":"3.175 mm","m3_clear":"3.4 mm","m4_clear":"4.5 mm"}.items()]
    for entry in source[:41]:
        par = entry["params"]
        vals = {"bs_l_s": "6 mm", "bs_p_zb": f"{ZPCB} mm"}
        if par["name"] in vals:
            shared.append(op("parameters.add", name=par["name"], expression=vals[par["name"]]))
        else:
            shared.append(entry)
    selected = [source[i] for i in indices]
    if pdn:
        selected.append(paint(["BoardCompPower"], "#2f624a"))
        selected.append(paint(["BoardCompPowerCapacitor"], "#393d42"))
        selected.append(paint(["BoardCompPowerBrick"], "#899294"))
    else:
        selected.append(paint(["BoardCore","BoardLogic"], "#2f624a"))
        selected.append(paint(["BoardCoreParts","BoardLogicParts"], "#7b9d88"))
    return shared+selected


def build():
    for n,ids,pdn in (("pdn2_layout",range(55,79),True),
                      ("logic_core",[*range(41,46),47,48,*range(79,109)],False)):
        sc("run",write(n,common(ids,pdn)),"--quiet","--save",D/f"{n}.sc", log=n)
    shift=[1,0,0,32.5,0,1,0,-8,0,0,1,0]
    steps = [insert(D/"pdn2_layout.sc","ComputerPower",shift),
             insert(D/"logic_core.sc","LogicAndCore")]
    # A bridge leaves the PDN and its 25 mm capacitor on the six-millimeter plane.
    zplate = BRICK_LID+0.5
    steps.extend(rounded("Spreader",[1,-55,79,47],zplate,4,5))
    for name,corner,size in (("DeckLeg",[57,-46,DECK],[17,93,zplate-DECK+.05]),
                             ("CoreLand",[30,-27,zplate+3.95],[40,54,3.05])):
        step=box(name,corner,size)
        step["params"].pop("body_name")
        step["params"].update(operation="join", targets=["Spreader"])
        steps.append(step)
    steps.append(box("BrickPad",[15.4,-50.55,BRICK_LID],[36.8,58.4,.5]))
    steps.append(paint(["Spreader"],"#899294"))
    sc("run",write("shared_stack",steps),"--quiet","--save",D/"shared_stack.sc",log="shared_stack")


def calculations():
    import numpy as np
    stl = (D / "cover_reference.stl").read_bytes()
    size,=struct.unpack_from("<I",stl,80)
    facets=np.frombuffer(stl,dtype=np.dtype([("n","<f4",(3,)),("v","<f4",(3,3)),("attr","<u2")]),
                         count=size,offset=84)["v"].astype(float)
    v0=facets[:,0]; a=facets[:,1]-v0; b=facets[:,2]-v0
    det=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    mask=np.abs(det)>1e-9
    def roof(x,y):
        d=v0[:,:2]-[x,y]
        with np.errstate(divide="ignore",invalid="ignore"):
            w=(b[:,0]*d[:,1]-b[:,1]*d[:,0])/det
            u=(a[:,1]*d[:,0]-a[:,0]*d[:,1])/det
            hit = mask & (w>=-1e-7) & (u>=-1e-7) & (w+u<=1.0000001)
        zs=np.sort(v0[hit,2]+w[hit]*a[hit,2]+u[hit]*b[hit,2])
        return list(np.unique(np.round(zs[zs>70],3)))
    for name,x,y in (("cap_min_footprint_bound",42.35,-78.3),("cap_center",36.1,-72.05),
                     ("core_high_front",80.5,-65),("core_high_rear",-17,65),
                     ("logic_rear_corner",-133,-56),("logic_front_corner",-23,56),
                     ("fan_rear_edge",-117,-30)):
        print(name,roof(x,y))
    rho,cp,dt=1.20,1005,15
    q=30/(rho*cp*dt)
    velocity=2
    print("Q L/s, CFM, free area mm²",q*1000,q*2118.88,q/velocity*1e6)
    ap=0.0584*0.0368
    rpad=.0005/(3*ap)
    # Radial thin-plate spread, then the single broad return into the deck.
    rs=math.log(.050/math.sqrt(ap/math.pi))/(2*math.pi*167*.004)
    rleg=.023/(167*.017*.093)
    re=2*.116/(1.6e-5)
    h=.664*math.sqrt(re)*.71**(1/3)*.026/.116
    rc=1/(h*.035)
    print("Rpad, Rspread, Rleg, h, Rconv, Tcase (40C, outlet air)",rpad,rs,rleg,h,rc,
          40+15+21*(rpad+rs+rleg+rc))


if __name__=="__main__":
    import sys
    if sys.argv[1]=="calc":
        calculations()
    else:
        build()
