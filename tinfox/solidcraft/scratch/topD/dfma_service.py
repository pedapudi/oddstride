"""Board placement and the fixed-wire installation study."""
import json
from dataclasses import dataclass
from pathlib import Path

import dfma_body as f
import working_boards as pcb
from working_harness import linework,LEGS,LOOP_LENGTH,CROSS,fixed_runs
from study import HERE,build,cmd,box,cyl,paint


@dataclass(frozen=True)
class Board:
    name:str
    file:str
    origin:tuple
    axes:tuple
    color:str

    def point(self,u,v,h=0):
        return tuple(self.origin[i]+u*self.axes[0][i]+v*self.axes[1][i]+h*self.axes[2][i]
                     for i in range(3))

    def ref(self,name,z=0):
        h=pcb.mechanical(self.file)[3][name]
        return self.point(h.x,h.y,z)


BOARDS={
    "Core":Board("DFCore","pdn",(-70,58,1),((1,0,0),(0,-1,0),(0,0,1)),"#3c7769"),
    "Logic":Board("DFLogic","logic",(-53,56,23.5),((1,0,0),(0,-1,0),(0,0,1)),"#497e9a"),
    "Front":Board("DFFrontBreakout","breakout6",(2,34.5,-31.2),((1,0,0),(0,-1,0),(0,0,-1)),"#ab8746"),
    "Rear":Board("DFRearBreakout","breakout6",(-2,-34.5,-31.2),((-1,0,0),(0,1,0),(0,0,-1)),"#ab8746"),
    "Power":Board("DFComputerPower","pdn2",(f.PDN_X,71,f.PDN_BOTTOM),
                  ((0,-1,0),(0,0,1),(1,0,0)),"#597d59"),
}

def bounds(p,u0,v0,u1,v1,z0,z1):
    a=p.point(u0,v0,z0); b=p.point(u1,v1,z1)
    return [min(i,j) for i,j in zip(a,b)],[max(i,j) for i,j in zip(a,b)]

def boards():
    info={}
    for key,p in BOARDS.items():
        source,size,thickness,parts=pcb.mechanical(p.file)
        n=p.name
        axis="X" if key=="Power" else "Z"
        lowered=0. if p.axes[2][2]>=0 else -(thickness+.3)
        recipe=[box(n,*bounds(p,0,0,*size,0,thickness))]+paint(n,p.color,"PLA")
        info[n]={"file":str(source),"points":{}}
        for item in parts.values():
            if item.ref.startswith(("J","F_")) or item.drill:
                info[n]["points"][item.ref]=p.point(item.x,item.y)
            if item.drill:
                recipe += [cyl(n+item.ref,list(p.point(item.x,item.y,lowered-.15)),
                               item.drill/2,thickness+.4,axis,target=n)]
            e=pcb.envelope(item,p.file)
            if e is None:continue
            u,v,h,color=e
            if item.rotation%180==90:
                u,v=v,u
            name=n+item.ref
            recipe += [box(name,*bounds(p,item.x-u/2,item.y-v/2,
                                         item.x+u/2,item.y+v/2,thickness,thickness+h))]
            recipe += paint(name,color,"PLA")
        build("DfmaBoard"+key,recipe)
    (HERE/"DfmaBoardDatums.json").write_text(json.dumps(info,indent=1)+"\n")


def wiring():
    # Fixed bundles follow the pan and release at the existing lower frame
    # gates. The moving roll bows are deliberately excluded from this print
    # and assembly study. Their packaging has its own unresolved test.
    routes=[]
    for leg,(sx,sy) in LEGS.items():
        board=BOARDS["Front" if sx>0 else "Rear"]
        base=0 if sx*sy>0 else 3
        # Trunk centre beside the socket row at the middle outlet. Keep it
        # on the removable cap's inner face, in four open clip corridors.
        anchor=board.ref(f"J_LIMB_XT30_2P2_{2+base}",9)
        def P(a,b,z):return [sx*a,sy*b,z]
        path=[[anchor[0],sy*44.5,anchor[2]],P(72,44.5,-42),P(94,36,-49),
              P(118,27,-54),P(134,30,-53),P(148,42,-41)]
        routes.append(linework(f"DFHarness{leg}",leg,path,CROSS,20.75))
    # The released upright power PCB sends its mated link down the central
    # rear face of the stem. The actual 16-way boot remains a fit check.
    start=BOARDS["Power"].ref("J_LINK",9)
    p=[list(start),[32,53,69],[41,51,57],[43,49,43],
       [43,48,28],[49,24,19],[57,-18,12],[49,-25,11]]
    routes.append(linework("DFPdnServiceLink","BAT",p,9,24))
    build("DfmaBellyHarness",[c for r in routes for c in r.commands])
    (HERE/"DfmaWiringLedger.json").write_text(json.dumps({r.name:{
            "length_mm":r.length,"min_radius_mm":r.radius,"diameter_mm":r.diameter,
            "points_mm":r.points} for r in routes},indent=1)+"\n")

if __name__=="__main__":
    boards()
    wiring()
