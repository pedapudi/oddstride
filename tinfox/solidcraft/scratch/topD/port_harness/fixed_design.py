"""Open pan penetrations and fixed power routes serving the two outlet boards."""
from functools import lru_cache
from port_layout import *
from close_fixed import runs
from terminal_paths import rear_roll_release
from study import box,cyl,rounded
from working_harness import linework,PALETTE

@lru_cache(None)
def fixed_design():
    old,motors,link,ports=runs()
    routes={}
    for run in old:
        leg=run.leg;role=run.name[7:]
        if leg[0]=='F':
            p=motors[leg+role];a=p.point(11.8);a[2]-=4.5
            endpoint=np.array(run.points[-1]);endpoint[2]=a[2]-14.
            if role=="Roll":
                endpoint[1]=31.*LEGS[leg][1]
            elif role=="Hip":
                endpoint[1]=36.*LEGS[leg][1]
            # Bottom-exit 90 degree plug. All conductors descend below
            # neighbouring plugs before turning out toward the bearings.
            run=linework(run.name,leg,[a,[a[0],a[1],endpoint[2]],endpoint],4.68,13.2)
        elif role=="Knee":
            # Exit past the ends of the hip races before moving outward.
            # Retain the original boot tangent and the original lead fall.
            start=np.array(run.points[0]);tangent=np.array([0.,float(LEGS[leg][1]),0.])
            y=abs(run.points[-1][1]);corner=start+(y-abs(start[1]))*tangent
            end=np.array(run.points[-1]);end[0]-=18.
            end[2]+=18.*(run.points[-1][2]-run.points[-2][2])/abs(run.points[-1][0]-run.points[-2][0])
            run=linework(run.name,leg,[start,corner,end],4.68,13.2)
        routes[run.name]=run
    return routes,motors,link,ports

def export_one(name,source=None):
    make(name+"Mesh",[cmd("file.export",path=str(DIR/(name+".stl")),chord=.045)],
         source or DIR/(name+".sc"),keep=False)

def build_runs(only=None):
    routes,motors,link,ports=fixed_design()
    for n,r in routes.items():
        if only and n not in only:continue
        commands=r.commands
        if r.leg[0]=="R" and n.endswith("Roll"):
            import copy
            commands=copy.deepcopy(commands)
            pt,_=rear_roll_release(r,layout()[r.leg+"Roll"][3])
            next(c for c in reversed(commands) if c["command"]=="sketch.line3d")["params"]["points"][-1]=pt.tolist()
        make(n,commands);export_one(n)

def build_fixed():
    build_runs()
    routes,motors,_,_=fixed_design()
    # Local wire exits open to the vertical cutter from underneath the pan.
    # The transverse window is only as wide as the paired wire and its
    # envelope plus cutter radius. The skin keeps its lower floor intact.
    # Use the analytical standing route for any shallow grazing segment.
    from port_routes import poly
    for leg in LEGS:
        sy=LEGS[leg][1];front=leg.startswith('F')
        for half in ('Top','Bottom'):
            n="CloseSeal"+leg+half; edits=[]
            for role in ('Roll','Hip','Knee'):
                run=routes['Fixed'+leg+role];p=motors[leg+role]
                if front:
                    a=np.array(run.points[0])
                    # Straight through bore from the bottom to the intentional
                    # plug gasket. It also clears the start of the wire elbow.
                    edits.append(cyl("Drop"+role,[a[0]+1.,a[1],-52.],6.,12.3,target="ExtendedPan"))
                elif half=='Top':
                    x,y,z=p.point(p.boot_length)
                    low,high=sorted((sy*(abs(y)-.25),sy*124))
                    edits += rounded("OuterThroat"+role,"XZ",low,[x-5.2,-z-5.2],[x+5.2,-z+5.2],
                                     3.2,high-low,op="cut",target="ExtendedPan")
            src=HERE/(n+".sc"); dest=leg+half+"Gland"
            if edits:make(dest,edits,src);src=DIR/(dest+".sc")
            export_one(dest,src)
    # Each drop peels outward through the lower pan near the boot.
    edits=[]
    for leg in ("FL","FR"):
        for role in ('Roll','Hip','Knee'):
            a=np.array(routes['Fixed'+leg+role].points[0]);sy=LEGS[leg][1]
            # A bottom-facing pocket opens out through the side wall.
            # The X extent includes the 13.2 mm projected elbow.
            low,high=sorted((sy*(abs(a[1])-5.2),sy*68.))
            edits+=rounded("CableDrop"+leg+role,"XY",-63.8,[a[0]-5.2,low],[a[0]+23.,high],
                          3.2,20.,op="cut",target="ExtendedPan")
    make("PortPan",edits,HERE/"ClosePanLeadPass.sc");export_one("PortPan")
    # Straight milled relief for the pdn2 cable at the exposed rack jamb.
    make("PortRack",[box("WireRelief",[-25.,-80.,2.],[-9.,-70.,39.],"cut","ServiceRack")],
         HERE/"CloseRack.sc");export_one("PortRack")
    # Cable projects through the front axial wall and through four local
    # roof windows beneath the removable electronics bay.
    from dfma_service import BOARDS
    edits=[]
    for i in range(4):
        a=BOARDS['Logic'].ref("J_CAN_BUS_"+str(i+1))
        edits+=rounded("DataExit"+str(i+1),"XY",40.,[a[0]+1.0,a[1]-4.2],
                      [a[0]+25.,a[1]+4.2],3.2,11.,op="cut",target="CrownWithTail")
    make("PortCrown",edits,HERE/"CloseUpperWithLink.sc");export_one("PortCrown")

if __name__=='__main__':build_fixed()
