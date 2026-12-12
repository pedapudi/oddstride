"""KiCad mechanical outline and footprint extraction for the private chassis."""
import json
import re
from dataclasses import dataclass
from functools import lru_cache

import study as d
from study import HERE, ROOT, build, cmd, box, cyl, paint

PCB_ROOT = ROOT.parent.parent/"electronics/tools/out"
LAYOUTS = ("pdn","breakout6","logic","pdn2")


@dataclass(frozen=True)
class Footprint:
    ref: str
    package: str
    x: float
    y: float
    rotation: float
    side: str
    drill: float | None


@lru_cache(maxsize=4)
def mechanical(name):
    source = PCB_ROOT/name/f"{name}.kicad_pcb"
    pcb = source.read_text()
    edges = []
    parts = {}
    for item in re.split(r"(?m)^\t(?=\()",pcb):
        if item.startswith(("(gr_line","(gr_rect","(gr_arc")) and '(layer "Edge.Cuts")' in item:
            edges.extend(tuple(map(float,p)) for p in
                         re.findall(r"\((?:start|end|mid) ([\d.-]+) ([\d.-]+)\)",item))
        if item.startswith("(footprint "):
            package = re.match(r'\(footprint "([^"]+)',item)[1]
            ref = re.search(r'\(property "Reference" "([^"]+)',item)
            layer = re.search(r'\(layer "([FB])\.Cu"\)',item)
            at = re.search(r"\(at ([\d.-]+) ([\d.-]+)(?: ([\d.-]+))?\)",item)
            if not ref or not at or not layer:
                continue
            x,y = float(at[1]),float(at[2])
            drill = re.search(r'\(drill ([\d.]+)\)',item) if "MountingHole" in package else None
            parts[ref[1]] = Footprint(ref[1],package,x,y,float(at[3] or 0),
                                      layer[1],float(drill[1]) if drill else None)
    west = min(p[0] for p in edges)
    north = min(p[1] for p in edges)
    size = (round(max(p[0] for p in edges)-west,5),round(max(p[1] for p in edges)-north,5))
    parts = {k:Footprint(v.ref,v.package,round(v.x-west,5),round(v.y-north,5),
                        v.rotation,v.side,v.drill) for k,v in parts.items()}
    thick = float(re.search(r"\(thickness ([\d.]+)\)",pcb)[1])
    return source,size,thick,parts


@dataclass(frozen=True)
class Placement:
    key: str
    file: str
    origin: tuple
    turn: tuple
    color: str

    def point(self,x,y,z=0):
        xx,xy,yx,yy = self.turn
        return (self.origin[0]+xx*x+xy*y, self.origin[1]+yx*x+yy*y, self.origin[2]+z)

    def ref(self,name,z=0):
        p=mechanical(self.file)[3][name]
        return self.point(p.x,p.y,z)


# Rows on the two lower cartridges face their own leg. Each long direction
# points outward so the shortest-exit socket can go to the farthest motor.
PLACED = {
    "Core":Placement("Core","pdn",(-88,58,-5),(1,0,0,-1),"#3c7769"),
    "Logic":Placement("Logic","logic",(-57,56,22.8),(1,0,0,-1),"#497e9a"),
    "Front":Placement("FrontBreakout","breakout6",(2,34.5,-31),(1,0,0,-1),"#ab8746"),
    "Rear":Placement("RearBreakout","breakout6",(-2,-34.5,-31),(-1,0,0,1),"#bd9855"),
    "Power":Placement("ComputerPower","pdn2",(16.475,71,104.2),(0,1,-1,0),"#597d59"),
}

# Component bodies use the mechanical keep-ins or reserved height. Footprint
# centres and rotations always come from the authoritative board file.
def envelope(item,board):
    ref,p = item.ref,item.package
    if "XT30" in p: return (15.8,12.6,14,"#d1a456")
    if "XT60" in p: return (16,15,13,"#d1a456")
    if "16A2" in p: return (33.6,12,11,"#e4ded0")
    if "USB_C" in p: return (9,7,4,"#b6bfc1")
    if "JST_GH" in p: return (6,4.3,5,"#e4ded0")
    if "KF" in p: return (11,8,10.5,"#719387")
    if "FanPinHeader" in p: return (10.2,3,8.5,"#2b3335")
    if "FUSE_ATO_BODY" in p: return (19.2,5.3,19,"#c87e43")
    if "LINK_M5" in p: return (11,11,14,"#b3a17d")
    if ref=="C_BRK_BULK": return (12.5,12.5,17,"#344043")
    if board=="pdn2" and ref in ("C_12V_B","C_12V_C"): return (8.2,8.2,25,"#344043")
    if board=="pdn2" and ref.startswith("C_RAW_") and "HF" not in ref: return (10,10,16,"#344043")
    if ref=="L_BUCK": return (22,13.5,12,"#333d3d")
    if ref.startswith("Q_BUCK_") and board=="pdn2" and "TDSON" in p: return (6.15,5.15,1.2,"#293638")
    return None


def bounds(pl,x0,y0,x1,y1,z0,z1):
    a=pl.point(x0,y0,z0); b=pl.point(x1,y1,z1)
    return [min(i,j) for i,j in zip(a,b)],[max(i,j) for i,j in zip(a,b)]


def native():
    p=[]
    meta={}
    for pl in PLACED.values():
        source,size,t,parts = mechanical(pl.file)
        low,high = bounds(pl,0,0,*size,0,t)
        p += [box(pl.key,low,high)] + paint(pl.key,pl.color,"PLA")
        info = meta[pl.key] = {"source":str(source),"outline":size,"z":low[2],
                               "holes":{},"connectors":{}}
        for item in sorted(parts.values(),key=lambda f:f.ref):
            x,y,z=pl.point(item.x,item.y)
            if item.drill:
                info["holes"][item.ref]=[x,y,z,item.drill]
                p += [cyl(pl.key+item.ref,[x,y,z-.2],item.drill/2,t+.4,target=pl.key)]
            e=envelope(item,pl.file)
            if item.ref.startswith(("J","P_")):
                info["connectors"][item.ref]={"anchor":[x,y,z],"rotation":item.rotation,
                                              "footprint":item.package}
            if e is None:
                continue
            u,v,h,c=e
            if item.rotation%180==90:
                u,v=v,u
            name=pl.key+item.ref
            if item.ref.startswith("C_") and u==v:
                p += [cyl(name,[x,y,z+t],u/2,h)]
            else:
                lo,hi=bounds(pl,item.x-u/2,item.y-v/2,item.x+u/2,item.y+v/2,t,t+h)
                p += [box(name,lo,hi)]
            p += paint(name,c,"PLA")
        info["highest_keepin_above_pcb_bottom"]={"Core":26.6,"Logic":20,
                   "FrontBreakout":20.6,"RearBreakout":20.6,"ComputerPower":26.6}[pl.key]
    core=PLACED["Core"]
    # Centre and pitch of the four dedicated heatsink holes.
    x,y,z=core.point(55.0,52.5,1.6)
    p += [box("CoreSinkBase",[x-30.5,y-29,z+1.2],[x+30.5,y+29,z+5.2])]
    p += paint("CoreSinkBase","#859b9e")
    for i in range(12):
        yy=y+(i-5.5)*4.75
        name=f"CoreSinkFin{i}"
        p += [box(name,[x-30.5,yy-1,z+5.2],[x+30.5,yy+1,z+25])]
        p += paint(name,"#859b9e")
    p += [box("ComputerPowerSpreader",[43,-16,101],[93,44,103.2])]
    p += paint("ComputerPowerSpreader","#93a8a9")
    (HERE/"WorkingBoardCoordinates.json").write_text(json.dumps(meta,indent=1)+"\n")
    build("WorkingBoards",p)

if __name__=="__main__":
    native()
