"""Complete the plane connection and the signal escapes on the routed D81 board."""
import csv
import json
import math
import time

from build_noiso import OUTPUT, ROOT_DIR, add_trace, add_vias, common, mm, nm, pcb, rectangle, refill, vec
import route

PATH = OUTPUT/'pdn2.kicad_pcb'

def xy(p):
    return mm(p.x),mm(p.y)

def main():
    c=common.Contract(ROOT_DIR/'pdn2')
    b=pcb.LoadBoard(str(PATH))
    for t in list(b.GetTracks()):
        n=t.GetNetname()
        x,y=xy(t.GetStart())
        a,z=xy(t.GetEnd())
        if (n in ('GND','+12V_SUP') and t.Type()!=pcb.PCB_VIA_T
                and (86.8<=x<=94.25 and 54.8<=y<=57.25 and 86.8<=a<=94.25 and 54.8<=z<=57.25
                     or n=='GND' and abs(x-85.4)<.02 and abs(y-53.4)<.02)
            or n=='BUCK_BST'
            or n=='BUCK_HO' and t.GetLayer()==pcb.F_Cu and 37.5<x<39.2
            or n=='BUCK_RT' and 33.67<x<34.4 and 54.95<y<55.05 and t.GetLayer()==pcb.F_Cu
            or n=='BUCK_SS' and t.GetLayer()==pcb.F_Cu and 32.4<x<34.4 and 55.35<y<55.67
            or n=='GND' and t.Type()==pcb.PCB_VIA_T and 50.8<x<54 and 66<y<68):
            b.RemoveNative(t)
    # The fan and branch supplies share the same inner copper past the raw rail.
    rectangle(b,'+12V_SUP','In3.Cu',(79.0,41.8,113.5,46.5),40,.22)
    rectangle(b,'+12V_SUP','In3.Cu',(109.3,44.0,114.5,57.8),41,.22)
    add_vias(b,'GND',[(x,y) for x in (50.9,52.2,53.5,54.8) for y in (65.6,66.9,68.2,69.5)])
    for net,points in {
        'BUCK_HO':[(37.65,55.5),(38.48,55.5),(38.66,55.68)],
        'BUCK_BST':[(37.65,56),(37.98,56),(38.43,56.45),(40.43,56.45),(41.12,55.76),
                    (41.12,53.9),(40.445,53.225),(39.6,53.225)],
        'BUCK_RT':[(34.35,55),(33.8,55),(33.66,54.86)],
        'BUCK_SS':[(34.35,55.5),(32.75,55.5),(32.66,55.45)],
    }.items():
        add_trace(b,net,pcb.F_Cu,.16,*points)
    add_vias(b,'BUCK_HO',[(38.66,55.68)],.60,.30)
    add_vias(b,'BUCK_RT',[(33.66,54.86)],.60,.30)
    for item in list(b.GetTracks()):
        if item.GetNetname()=='BUCK_RT' and item.Type()==pcb.PCB_VIA_T and math.dist(xy(item.GetPosition()),(33.7,55.0))<.02:
            b.RemoveNative(item)
    add_trace(b,'BUCK_RT',pcb.In2_Cu,.17,(33.66,54.86),(33.7,55.0))
    for name,nc in c.classes.items():
        nc['clearance']=.61 if name=='VBAT_AUX' else nc['clearance']+.009
    class ViaEngine(route.Engine):
        def poly(self, geom, net, layer, clearance, pad=False, kind=0):
            super().poly(geom,net,layer,clearance,pad=False,kind=kind)
    e=ViaEngine(c,b)
    routed=[]
    failures=[]
    def new_via(n,p):
        code=b.FindNet(n).GetNetCode()
        if not e.lib.router_clear_via(e.ptr,code,.60,c.classes[n]['clearance'],.30,*p):
            return False
        add_vias(b,n,[p],.60,.30)
        t=list(b.GetTracks())[-1]
        e.add_track(t)
        return True
    def trace(n,la,p,q,w=.2):
        s=dict(c.classes[n],width=w)
        route.trace(b,e,n,s,la,p,q,routed)
    def pad(ref,pin):
        return next(p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber()==pin)
    def search(n,p,q,layers):
        for l in layers:
            def pts(a):
                return e.seeds(a,1<<l) if isinstance(a,pcb.PAD) else {(round(a[0]/route.GRID),round(a[1]/route.GRID),l)}
            result,why=e.search(b.FindNet(n).GetNetCode(),c.classes[n],pts(p),pts(q),1<<l,deadline=time.monotonic()+4)
            if result:
                route.lay(b,e,n,c.classes[n],result,routed)
                return True
        failures.append((n,str(p),str(q)))
        return False
    def escape(n,p,candidates):
        code=b.FindNet(n).GetNetCode()
        for q in candidates:
            if (math.dist(p,q)<.02 or e.clear(code,0,.17,c.classes[n]['clearance'],p,q)) and new_via(n,q):
                trace(n,0,p,q,.17)
                return q
        failures.append((n,'escape',p))
        return None
    for n,a,p,starts in [
        ('BUCK_COMP',(33.4,56.06),xy(pad('C_BUCK_COMP_P','1').GetPosition()),[(30.225,62.05),(29.5,62.05),(30,61.35)]),
        ('BUCK_HO',(38.66,55.68),xy(pad('R_BUCK_HG','1').GetPosition()),[(52.725,47.2),(52.35,47.2),(51.75,47.2)]),
        ('BUCK_FB',(32.5,58.8),xy(pad('R_BUCK_FB_B','1').GetPosition()),[(30.175,60.2),(29.7,60.2)]),
    ]:
        q=escape(n,p,starts)
        if q is not None:
            if n!='BUCK_FB':
                search(n,a,q,(2,5,3))
            elif new_via(n,a):
                search(n,a,q,(2,5,3))
            else:
                search(n,pad('U_BUCK','5'),pad('R_BUCK_FB_B','1'),(0,))
    a=escape('PDN_I2C_SCL',(28.975,5.135),[(28.975,5.135),(29.45,5.5),(30.4,5.5)])
    tap=(49.2,16.05)
    q=escape('PDN_I2C_SCL',tap,[(48.5,16.05),(48.6,16.6),(49.3,16.7),(49.4,16.05)])
    if a and q:search('PDN_I2C_SCL',a,q,(2,5,3))
    # The midpoint separates routes across the switch stage from routes to the link.
    for m in ((66.9,36.8),(68.3,38.0)):
        if new_via('AUX_EN',m):
            search('AUX_EN',(28.55,54.4),m,(5,2,3))
            search('AUX_EN',m,(101.48,50.4),(2,5,3))
            break
    e.close()
    refill(b)
    pcb.SaveBoard(str(PATH),b)
    (OUTPUT/'work/stitch-log.json').write_text(json.dumps(failures,indent=2)+'\n')

if __name__=='__main__':
    main()
