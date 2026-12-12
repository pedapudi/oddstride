"""Hand calculations and the nominal CAD review, confined to the study."""
from model import *
from checks import KIT, POSES
from math import acos, sqrt, atan2, cos, sin, radians, pi

def mechanical():
    radius=ROLL_R-WALL/2
    top=DECK_UNDER+SHEET/2
    cut=acos(top/radius)
    chord=2*ROLL_Y+2*sqrt(radius**2-top**2)
    area=4*ROLL_Y*radius+pi*radius**2-2*ROLL_Y*(radius-top)-radius**2*(cut-sin(cut)*cos(cut))
    open_skin=2*ROLL_Y+2*radius*(pi-cut)
    theta=33800*277.9/(4*area**2*26000)*(open_skin/WALL+chord/SHEET)
    result={"median_area_mm2":area,"ideal_twist_deg":math.degrees(theta)}
    def foot(x,q):
        r,h,k=map(radians,q)
        zz=-170*cos(h)-148*cos(h+k)
        return (x-170*sin(h)-148*sin(h+k),71*sin(r)+zz*cos(r))
    for name,qs in POSES.items():
        a,b=foot(221.9,qs["FL"]),foot(-221.9,qs["RL"])
        dx,dz=a[0]-b[0],a[1]-b[1]
        nx,nz=-dz/math.hypot(dx,dz),dx/math.hypot(dx,dz)
        plane=nx*a[0]+nz*a[1]-22
        current=min(-abs(nx)*110+nz*(-49.25),
                    -abs(nx)*142.5+nz*(-53.175))-plane
        result[name]={"foot_plane_pitch_deg":math.degrees(atan2(nx,nz)),
                      "body_ground_clearance_mm":current}
    result["modeled_scan_mm"]=SCAN
    result["lower_ray_nega_mm"]=PACK_TOP+2+math.tan(radians(6))*math.hypot(165+PACK_X+PACK_H/2,PACK_L/2)
    return result

def thermal():
    q=30/(1.2*1005*12)
    gap=0.0025
    y=PDN_Y+PCB+15.4
    heights=[(min(y+18.5,ROLL_Y+sqrt((ROLL_R-WALL-1)**2-(-14+i*3.5)**2))-y-4)*.001 for i in range(14)]
    depth=sum(heights)/len(heights)
    free=13*gap*depth
    diameter=2*gap*depth/(gap+depth)
    h=4*.027/diameter
    fin_eff=.985
    area=(2*sum(heights)*.095*fin_eff + .095*.034)
    pad=.0005/(3*.0584*.0368)
    spread=math.log(.05/math.sqrt(.0584*.0368/pi))/(2*pi*167*.004)
    conv=1/(h*area)
    v=q/free
    re=1.2*v*diameter/1.92e-5
    duct=70/re*(.095/diameter)*1.2*v*v/2
    t=40+12+21*(pad+spread+conv)
    return dict(flow_lps=q*1000,cross_section_mm2=free*1e6,velocity_mps=v,
                diameter_mm=diameter*1000,Re=re,h=h,plate_area_m2=area,
                Rpad=pad,Rspread=spread,Rconv=conv,channel_dp_Pa=duct,
                plate_C=t, target_C=85)

def kit_check():
    def joint_points(name,q):
        sx=1 if name.startswith("F") else -1
        sy=1 if name.endswith("L") else -1
        r,h,k=map(radians,q)
        def point(x,y,z):
            return (sx*221.9+x,sy*(68+y*cos(r)-z*sin(r)),y*sin(r)+z*cos(r))
        knee=(-170*sin(h),71,-170*cos(h))
        foot=(knee[0]-148*sin(h+k),71,knee[2]-148*cos(h+k))
        return [point(0,0,0),point(*knee),point(*foot)]
    def intersects(a,b,lo,hi):
        t0,t1=0,1
        for p,q,m,n in zip(a,b,lo,hi):
            if p==q:
                if not m<=p<=n: return False
                continue
            s,t=sorted(((m-p)/(q-p),(n-p)/(q-p)))
            t0,t1=max(t0,s),min(t1,t)
        return t0<=t1
    hits={}
    for row in KIT:
        motion=row["motion"]
        if motion not in ("sit","self-right"): continue
        for leg,q in row["joints_deg"].items():
            p=joint_points(leg,q)
            for name,xy,level in (("Deck",(112,DECK_Y),DECK),("PackWidth",(PACK_X+PACK_H/2,PACK_L/2),PACK_TOP)):
                hit=any(intersects(a,b,[-xy[0],-xy[1],level],[xy[0],xy[1],450]) for a,b in zip(p,p[1:]))
                if hit:
                    hits.setdefault(f"{motion}:{name}",[]).append([row["n"],row["phase"],leg,q])
    return {k:{"count":len(v),"first":v[0]} for k,v in hits.items()}

def static():
    names=json.loads((HERE/"CurrentNames_out.json").read_text())[-1]["bodies"]
    names=[r["name"] for r in names]
    print(names)
    focus=("EndFrame","LidarPuck","Capsule","FrameShoe","ServiceDeck","HeadCradle","ForwardExtension",
           "M18Pack","RailReceiver","ControlLogic","MotorCore","FrontBreakout",
           "RearBreakout","ComputerPower","FinnedSpreader","AxialFan","PDNCap")
    selected=[n for n in names if n.startswith(focus)]
    check=cmd("inspect.clearance",bodies=selected,against=selected,clearance=0)
    script("NominalGate",[check],source=HERE/("standing_"+TAG+".sc"),save=False,results=True)
    run("ParamGate","run","--in",HERE/"BellyMaster.sc","--param","Shoulder=8.75mm",
        "--save",HERE/"ParamGate.sc","--quiet")

if __name__=="__main__":
    result={"mechanical":mechanical(),"thermal":thermal(),"kit":kit_check()}
    (HERE/"formula_results.json").write_text(json.dumps(result,indent=1)+"\n")
    print(json.dumps(result,indent=1))
    if len(sys.argv)>1: static()
