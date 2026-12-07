"""Draw exterior concepts from common interfaces and a small set of loft sections."""
from dataclasses import dataclass
from itertools import pairwise
from math import cos, pi, sin, sqrt
from pathlib import Path
from xml.etree import ElementTree as ET
import html

ROOT = Path.cwd()
PACK_A, PACK_B = -190.95, -56.35
ROOF, REAR_TOP, BELLY = 88, 52.425, -76.625
NECK_SEAT = (322, 0, 42)
SN, CS = sin(pi/12), cos(pi/12)
VIEWS = {
    "side": ((-390, -335, 825, 533), (0, -1, 0)),
    "plan": ((-390, -225, 825, 450), (0, 0, 1)),
    "iso": ((-246, -193, 580, 457), (1, 1, 1)),
    "front": ((-210, -335, 420, 533), (1, 0, 0)),
}
DETAIL = {
    "side": ((112, -103, 310, 260), (0, -1, 0)),
    "plan": ((112, -129, 310, 258), (0, 0, 1)),
}
SOURCE_SHAPES = {
    "side": ("rounded_tray_side.svg", "leg"),
    "plan": ("rounded_tray_plan.svg", "leg"),
    "front": ("rounded_tray_section.svg", "ref"),
}
NS = "{http://www.w3.org/2000/svg}"

@dataclass(frozen=True)
class Form:
    key: str
    label: str
    description: str
    roof_half: float
    shoulder_z: float
    shoulder_bow: float
    split_z: float
    rear_width: float
    deck_step: bool
    front_shift: float
    lift: float
    neck: str

FORMS = [
    Form("keel", "Continuous keel", "A low line under the packs climbs into the lower neck.", 63, 59, 18, 54, 97.4, False, 0, 31, "keel"),
    Form("dock", "Pack dock and foredeck", "A shallow pack collar meets a flat foredeck at a vertical reveal.", 84, 73, 9, 53, 103, True, 0, 4, "deck"),
    Form("crown", "Crowned shoulders", "A flat track band rolls out over a lower chine and recessed belly.", 55, 61, 27, 47, 98, False, 0, 0, "center"),
    Form("shoulder", "Shoulder extension", "The left shoulder sweeps forward to the centered L2.", 69, 67, 19, 48, 98, False, 19, 10, "offset"),
]

@dataclass(frozen=True)
class Neck:
    key: str
    label: str
    sections: tuple
    radius: float

# Sections are x, center y, half-width, lower z, upper z. They stop where the
# two loft rails reach the crowned collar, whose base axis is shared by all.
NECKS = {
    "keel": Neck("keel", "Rising keel", ((174,0,28,35,87),(226,0,19,54,86),(271,0,17,59,85),(295,0,24,56,84)), 10),
    "deck": Neck("deck", "Flat visor", ((174,0,36,58,87),(222,0,29,65,86),(270,0,25,63,85),(298,0,30,56,84)), 8),
    "center": Neck("center", "Centered neck", ((174,0,34,51,87),(227,0,20,58,86),(273,0,18,54,85),(296,0,29,40,84)), 10),
    "offset": Neck("offset", "Left shoulder neck", ((162,38,26,56,87),(213,21,22,62,86),(267,3,18,57,85),(296,0,29,40,84)), 10),
}

STYLE = """
.bg{fill:#faf9f6}.leg{fill:#f2f0eb;stroke:#b4b4a8;stroke-width:.85}
.ref{fill:none;stroke:#acb7b5;stroke-width:.8;stroke-dasharray:4 3}
.edge{fill:none;stroke:#34474a;stroke-width:1.2;stroke-linejoin:round;stroke-linecap:round}
.soft{fill:none;stroke:#6f8281;stroke-width:.78;stroke-linecap:round}
.split{fill:none;stroke:#40575a;stroke-width:1;stroke-dasharray:7 2}
.track{fill:#f4f3eb;stroke:#465a59;stroke-width:.95}
.alt{fill:none;stroke:#5b7080;stroke-width:1;stroke-dasharray:5 3}
.axis{fill:none;stroke:#738a8b;stroke-width:.65;stroke-dasharray:3 3}
.dim{fill:none;stroke:#617575;stroke-width:.75}
.vent{fill:none;stroke:#5b716f;stroke-width:1.3;stroke-linecap:round}
text{font:10px sans-serif;fill:#3e5657}
.title{font:bold 16px sans-serif;fill:#233a3b}
.note{font:bold 9px sans-serif;fill:#354c4d;paint-order:stroke;stroke:#faf9f6;stroke-width:2.5;stroke-linejoin:round}
"""

def mix(a,b,t):
    return a+(b-a)*t

def vecmix(a,b,t):
    return tuple(mix(x,y,t) for x,y in zip(a,b))

def bezier(a,b,c,d,steps=7):
    curves=[]
    for n in range(steps+1):
        t=n/steps
        lo=vecmix(vecmix(a,b,t),vecmix(b,c,t),t)
        hi=vecmix(vecmix(b,c,t),vecmix(c,d,t),t)
        curves.append(vecmix(lo,hi,t))
    return curves

def lerp_stations(stations, x):
    for a,b in pairwise(stations):
        if x <= b[0]+1e-7:
            return vecmix(a[1:],b[1:],(x-a[0])/(b[0]-a[0]))
    return stations[-1][1:]

def subdivide(stations, step):
    for a,b in pairwise(stations):
        n=max(1,round((b[0]-a[0])/step))
        for j in range(n):
            yield vecmix(a,b,j/n)
    yield stations[-1]

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def normal(points):
    u,v=(tuple(b-a for a,b in zip(points[0],p)) for p in points[1:3])
    q=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    length=sqrt(dot(q,q))
    return tuple(n/length for n in q) if length else (0,0,0)

def project(p, view):
    x,y,z=p
    if view=="iso":
        return (x-y)/sqrt(2),(2*z-x-y)/sqrt(6)
    if view=="front":
        return y,z
    return (x,y) if view=="plan" else (x,z)

def points2(coords):
    return " ".join(f"{a:.2f},{b:.2f}" for a,b in coords)

def projpoints(coords, view):
    return points2(project(p,view) for p in coords)

def hull(coords):
    ordered=sorted(set(coords))
    def half(ordered):
        chain=[]
        for p in ordered:
            while len(chain)>=2:
                a,b=chain[-2:]
                if (b[0]-a[0])*(p[1]-a[1])>(b[1]-a[1])*(p[0]-a[0]):
                    break
                chain.pop()
            chain.append(p)
        return chain[:-1]
    return half(ordered)+half(reversed(ordered))

def surface(rings, tone, order=1, caps=True):
    faces=[]
    for a,b in pairwise(rings):
        for j in range(len(a)):
            k=(j+1)%len(a)
            q=(a[j],b[j],b[k],a[k])
            faces.append((q[::order],tone))
    if caps:
        faces.extend([(tuple(rings[0][::order]),tone),(tuple(rings[-1][::-order]),tone)])
    return faces

def outline(rings, view):
    return hull(project(v,view) for ring in rings for v in ring)

def trace(rings, i):
    return [r[i] for r in rings]

def profile(form, x, rear=False):
    if rear:
        xstations = ((-164,48,28,51.9,-48),(-123,89,54,REAR_TOP,-68),
                     (-115.35,100.3,68,REAR_TOP,BELLY),(PACK_B,100.3,70,REAR_TOP,BELLY))
        h, flat, top, floor=lerp_stations(xstations,x)
        shoulder_z=top-(9 if form.deck_step else 15)
        chin=15
        roll=-47
        dy=0
        bottom=50
        bow=11
    else:
        xstations = ((PACK_B,100.3,form.roof_half,88,BELLY),(8,100.3,form.roof_half,88,BELLY),
                     (52,99,form.roof_half,88,BELLY),(94,90,min(form.roof_half,72),88,BELLY),
                     (130,77,min(form.roof_half,61),88,BELLY),(157,55,40,88,-74),
                     (174,45,33,87,-72))
        h, flat, top, floor=lerp_stations(xstations,x)
        shoulder_z=form.shoulder_z
        chin=15+form.lift*max(0,(x-8)/166)
        roll=-46 if x<=115 else mix(-46,-57,(x-115)/59)
        dy=form.front_shift*max(0,(x-63)/111)
        bottom=min(50,h-4)
        bow=form.shoulder_bow
        if form.key=="keel":
            flat=min(flat, mix(63,31,max(0,(x-8)/166)))
        elif form.key=="dock":
            flat=min(flat,max(33,h-13))
        elif form.key=="crown":
            bottom=min(bottom,50)
    movement=min(h*.08,8)
    shoulder_y=max(flat+3,h-movement)
    if x>156 and not rear:
        shoulder_z=min(shoulder_z,top-12)
    # The roof--shoulder curve begins horizontal and ends vertical.
    def half(sign):
        y_offset=dy*sign
        top_y=flat+y_offset
        sh_y=shoulder_y+y_offset
        flank_y=h+(y_offset if x>=68 else 0)
        if x>149 and not rear:
            flank_y-=max(0,(x-149)/25)*13
        sh_low=(sh_y,shoulder_z)
        chine=(flank_y,chin)
        wall_bottom=(min(flank_y,h),roll)
        belly=(min(bottom,wall_bottom[0]),floor)
        cross = [(top_y,top)]
        cross.extend(bezier((top_y,top),(min(sh_y,top_y+bow),top),
                            (sh_y,shoulder_z+(top-shoulder_z)*(.78 if form.key=="crown" else .60)),sh_low)[1:])
        cross.extend(bezier(sh_low,(sh_y,mix(shoulder_z,chin,.43)),
                            (flank_y,mix(shoulder_z,chin,.63)),chine)[1:])
        cross.append(wall_bottom)
        cross.extend(bezier(wall_bottom,(wall_bottom[0],roll-8),
                            (min(wall_bottom[0],belly[0]+23),floor),belly)[1:])
        # Use a shallow central front at roll height. The roof and camera
        # retain their full-length end-frame mounting lands.
        return [(x-max(0,(x-157)/17)*max(0,1-abs(z-1)/46)*14,y*sign,z) for y,z in cross]
    pos=half(1)
    neg=half(-1)
    return [*pos,*reversed(neg)]

def body_rings(form):
    rear_x=(-164,-141,-123,-115.35,-95,-76,PACK_B)
    fore_menu=(PACK_B,-28,8,30,52,73,94,111,130,144,157,166,174)
    return ([[*profile(form,x,True)] for x in rear_x],
            [[*profile(form,x)] for x in fore_menu])

def ring_neck(row, round_r):
    x,y,hw,lo,hi=row
    r=min(round_r,(hi-lo)/2-1,hw-1)
    result=[]
    for cy,cz,ang in ((y+hw-r,hi-r,90),(y+hw-r,lo+r,0),
                      (y-hw+r,lo+r,-90),(y-hw+r,hi-r,-180)):
        for i in range(5):
            t=(ang-i*22.5)*pi/180
            result.append((x,cy+r*cos(t),cz+r*sin(t)))
    return result

def ax(s, rad_y, rad_z):
    x,y,z=NECK_SEAT
    return x+s*CS+rad_z*SN,y+rad_y,z-s*SN+rad_z*CS

def axis_ring(s,r):
    return [ax(s,r*cos(t),-r*sin(t)) for t in (k*2*pi/44 for k in range(44))]

def collar_rings(key):
    aft = {
        "keel": ((-22,19),(-15,30),(-10,35),(-4,39.5)),
        "deck": ((-14,25),(-11,35),(-8,39),(-4,41)),
        "center": ((-17,24),(-14,30),(-9,36.5),(-5,40)),
        "offset": ((-17,23),(-13,32),(-8,37.5),(-4,41)),
    }[key]
    return [axis_ring(s,r) for s,r in (*aft,(0,43.5),(6,43.45),(11,42.5),(12,41.5))]

def collar_interior():
    return [axis_ring(s,40.5) for s in (0,12)]

def l2_base():
    return [axis_ring(s,r) for s,r in ((0,37.5),(2,37.5),(3,37),(23,37),(24,37.5),(26,37.5))]

def l2_arch():
    r=37.5
    circles=[]
    for s in (26,28,36,44,52,60,64,65):
        # The dome is the intersection of two perpendicular cylinders.
        # Its window is 32 wide across y.
        bound=sqrt(max(0,r*r-(s-27.5)**2))
        ring=[]
        for i in range(44):
            t=i*2*pi/44
            v=min(bound,abs(r*sin(t)))*(1 if sin(t)>=0 else -1)
            ring.append(ax(s,r*cos(t),-v))
        circles.append(ring)
    return circles

def box_rings(a,b):
    return [[(x,b[1],b[2]),(x,b[1],a[2]),(x,a[1],a[2]),(x,a[1],b[2])]
            for x in (a[0],b[0])]

def rounded_box(a,b,rad):
    ar,br=box_rings(a,b)
    return [ring_neck((p[0][0],(a[1]+b[1])/2,(b[1]-a[1])/2,a[2],b[2]),rad) for p in (ar,br)]

def join_for_neck(neckrings, collar):
    # Carry the top rail to the lip crown. The side rails meet the collar
    # farther aft, at heights where the lip's full radius is unnecessary.
    last=neckrings[-1]
    mid_z=(last[4][2]+last[9][2])/2
    directions=[]
    for _,y,z in last:
        dy=y
        dz=z-mid_z
        radius=sqrt(dy*dy+dz*dz)
        directions.append((dy/radius,dz/radius))
    rear=collar[1]
    tip=collar[4]
    ra=(max(p[1] for p in rear)-min(p[1] for p in rear))/2
    sa=(sum(p[0] for p in rear)/len(rear)-NECK_SEAT[0])/CS
    rt=(max(p[1] for p in tip)-min(p[1] for p in tip))/2
    target=[]
    for dy,dz in directions:
        q=max(0,dz)**3
        r=mix(ra,rt,q)
        target.append(ax(sa*(1-q),r*dy,r*dz))
    return [last,target]

class Sheet:
    def __init__(self, name, title, view, compact=False):
        self.name=name
        self.title=title
        self.view=view
        self.bounds,self.camera=(DETAIL if compact else VIEWS)[view]
        self.g=[]
        self.labels=[]

    def draw(self, pts, cls, closed=False, style=""):
        tag="polygon" if closed else "polyline"
        self.g.append(f'<{tag} class="{cls}" points="{projpoints(pts,self.view)}" {style}/>')

    def flat_line(self, pts, cls, closed=False, style=""):
        tag="polygon" if closed else "polyline"
        self.g.append(f'<{tag} class="{cls}" points="{points2(pts)}" {style}/>')

    def text(self, x,y,string,cls=""):
        self.labels.append(f'<text class="{cls}" x="{x}" y="{-y}">{html.escape(string)}</text>')

    def faces(self, faces):
        layers=[]
        for pts,tone in faces:
            unit=normal(pts)
            if dot(unit,self.camera)<=1e-4:
                continue
            depth=sum(dot(p,self.camera) for p in pts)/len(pts)
            # One material and one light for all panels. Light makes curvature legible.
            light=max(-.3,min(1,dot(unit,(.18,.34,.76))))
            t=tuple(max(0,min(255,round(c+26*light))) for c in tone)
            fill=f'rgb({t[0]},{t[1]},{t[2]})'
            layers.append((depth,pts,fill))
        for _,pts,fill in sorted(layers,key=lambda item:item[0]):
            # Subpixel self-colored strokes close antialiasing gaps between faces.
            self.draw(pts,"",True,f'fill="{fill}" stroke="{fill}" stroke-width=".72"')

    def save(self, subtitle):
        x,y,w,h=self.bounds
        self.text(x+14,y+h-18,self.title,"title")
        self.text(x+14,y+h-34,subtitle)
        a=x+w-72
        self.flat_line(((a,y+14),(a+50,y+14)),"dim")
        for end in (a,a+50):
            self.flat_line(((end,y+11),(end,y+17)),"dim")
        self.text(a+10,y+21,"50 mm")
        doc=(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {-y-h} {w} {h}" width="{w}" height="{h}">',
            f'<title>{html.escape(self.title)}</title>',f"<style>{STYLE}</style>",
            f'<rect class="bg" x="{x}" y="{-y-h}" width="{w}" height="{h}"/>',
            '<g transform="scale(1,-1)">',*self.g,"</g>",*self.labels,"</svg>",
        )
        (ROOT/f"{self.name}.svg").write_text("\n".join(doc)+"\n")

TONES = dict(shell=(200,207,202),dock=(196,202,194),neck=(198,205,200),
             pack=(209,206,197), base=(134,148,150), cap=(103,125,130), pane=(129,145,147))

def foreground_edges(sheet,form,rear,fore,neckrings,collar,detail=False):
    view=sheet.view
    n=0 if view=="iso" else 1
    side=len(fore[0])-1 if n else 0
    step=1 if not n else -1
    if view in ("side","iso","plan"):
        if not detail and view!="plan":
            sheet.draw(trace(fore,side),"edge")
        if view!="plan":
            for rings in (rear,fore):
                sheet.draw(trace(rings,side+step*7),"soft")
                sheet.draw(trace(rings,side+step*14),"edge")
                if form.key=="crown":
                    sheet.draw(trace(rings,side+step*15),"edge")
            # Split follows a constant-z cut on the upper flank where present.
            for rings in (rear,fore):
                split=[]
                for ring in rings:
                    half=ring[:len(ring)//2] if not n else ring[len(ring)//2:][::-1]
                    for a,b in pairwise(half):
                        if a[2]>=form.split_z>=b[2]:
                            split.append(vecmix(a,b,(a[2]-form.split_z)/(a[2]-b[2])))
                            break
                if len(split)>=2:
                    sheet.draw(split,"split")
            sill=[]
            for ring in [*rear,*fore]:
                it = ring[len(ring)//2-1] if not n else ring[len(ring)//2]
                sill.append((it[0],it[1],it[2]+1.5))
            sheet.draw(sill,"split")
            if form.deck_step:
                mid=profile(form,PACK_B)
                segment=mid[:16] if not n else mid[-16:][::-1]
                sheet.draw(segment,"edge")
            if form.key=="keel":
                i=14 if not n else len(neckrings[0])-13
                sheet.draw(trace(neckrings,i),"edge")
        if view in ("plan","iso"):
            for y in (-32,32):
                z=88.09
                sheet.draw([(-49,y-9.525,z),(106,y-9.525,z),(106,y+9.525,z),(-49,y+9.525,z)],"track",True)
                sheet.draw([(-48,y,z+.05),(105,y,z+.05)],"soft")
    if view=="iso":
        throat=collar[-1]
        sheet.draw(throat[11:33],"soft")
        sheet.draw(neckrings[0][0:10],"split")
    elif view=="front":
        sheet.draw(fore[-1],"soft",True)
        sheet.draw(collar[-1],"edge",True)
    else:
        viewer=((0,-1,0) if view=="side" else (0,0,1))
        s=collar[-1]
        arc=[pt for pt in s if dot(tuple(pt[i]-ax(12,0,0)[i] for i in range(3)),viewer)>0]
        if view=="side":
            sheet.draw(arc,"edge")

def draw_alt(sheet,neck):
    x,y,z=145,-42,88
    h=27.8
    if sheet.view=="iso":
        return
    if sheet.view=="side":
        sheet.flat_line(((x-h,z),(x+h,z),(x+h,z+23.1),(x+25,z+23.1),
                         (x+25,z+41.3),(x-25,z+41.3),(x-25,z+23.1),(x-h,z+23.1)),"alt",True)
    elif sheet.view=="plan":
        sheet.flat_line(((x-h,y-h),(x+h,y-h),(x+h,y+h),(x-h,y+h)),"alt",True)
        sheet.flat_line([(x+25*cos(j*pi/18),y+25*sin(j*pi/18)) for j in range(36)],"alt",True)
    else:
        sheet.flat_line(((y-h,z),(y+h,z),(y+h,z+23.1),(y+25,z+23.1),
                         (y+25,z+41.3),(y-25,z+41.3),(y-25,z+23.1),(y-h,z+23.1)),"alt",True)
    root=ring_neck(neck.sections[0],neck.radius)
    sheet.draw(root,"alt",True)

def feature_lines(sheet,form,rear,fore):
    view=sheet.view
    if view in ("side","iso"):
        # A slotted opening in the fan band, specified in the same body frame.
        y_sign=-1 if view=="side" else 1
        for x in range(-108,5,9):
            y=y_sign*(100.3+.15)
            sheet.draw(((x,y,-38),(x,y,8)),"vent")
    if form.deck_step:
        for y in (-54.2,54.2):
            rings=rounded_box((PACK_A-1,y-47,47),(PACK_B-.8,y+47,55),3.2)
            pts=outline(rings,view)
            if view!="iso":
                sheet.flat_line(pts,"edge",True)
    for yp in (-1,1):
        y0,y1=sorted((11*yp,97.4*yp))
        rings=rounded_box((PACK_A,y0,51.9),(PACK_B,y1,140.8),3)
        if view=="iso":
            a,b=rings
            if yp==1:
                sheet.draw([a[0],b[0]],"edge")
                sheet.draw([a[-5],b[-5]],"soft")
                sheet.draw(b[:6],"edge")
            else:
                sheet.draw([a[0],b[0]],"soft")
                sheet.draw([a[-5],b[-5]],"soft")
        else:
            sheet.flat_line(outline(rings,view),"edge",True)

def scene(form,neck,view,detail=False):
    viewlabel=dict(side="Side elevation",plan="Plan",iso="Front three-quarter",front="Front elevation")
    name=(f"neck_{neck.key}_{view}" if detail else f"form_{form.key}_{view}")
    sheet=Sheet(name,(neck.label if detail else form.label)+" / "+viewlabel[view],view,detail)
    if view in SOURCE_SHAPES:
        svg,cls=SOURCE_SHAPES[view]
        content=ET.parse(ROOT/svg).getroot()
        for el in content.iter(NS+"polygon"):
            if el.get("class")==cls:
                sheet.g.append(f'<polygon class="leg" points="{el.attrib["points"]}"/>')
        if view in ("side","front"):
            x,y,w,h=sheet.bounds
            sheet.flat_line(((x+14,-297.4),(x+w-14,-297.4)),"dim")
    rear,fore=body_rings(form)
    neckrings=[ring_neck(row,neck.radius) for row in subdivide(neck.sections,9)]
    collar=collar_rings(neck.key)
    arch=l2_arch()
    base=l2_base()
    faces=surface(rear,TONES["dock"])+surface(fore,TONES["shell"])
    faces+=surface(neckrings,TONES["neck"],caps=False)+surface(join_for_neck(neckrings,collar),TONES["neck"],caps=False)
    faces+=surface(collar,TONES["neck"],caps=False)+surface(collar_interior(),TONES["base"],order=-1,caps=False)
    faces+=surface([collar[-1],collar_interior()[-1]],TONES["neck"],caps=False)
    faces+=surface(base,TONES["base"])+surface(arch,TONES["cap"])
    for yp in (-1,1):
        y0,y1=sorted((11*yp,97.4*yp))
        pack=rounded_box((PACK_A,y0,51.9),(PACK_B,y1,140.8),3)
        faces+=surface(pack,TONES["pack"])
        if form.deck_step:
            y=54.2*yp
            faces+=surface(rounded_box((PACK_A-1,y-47,47),(PACK_B-.8,y+47,55),3.2),TONES["dock"])
    camera=rounded_box((174,-45.5,-73),(190.5,45.5,-46),6)
    faces+=surface(camera,TONES["neck"])
    if view!="plan":
        faces+=surface(rounded_box((190.2,-42.5,-71.8),(190.6,42.5,-47.8),6),TONES["pane"])
    sheet.faces(faces)
    for rs in (camera,):
        if view!="iso":
            sheet.flat_line(outline(rs,view),"edge",True)
    foreground_edges(sheet,form,rear,fore,neckrings,collar,detail)
    if view=="side":
        # The silhouette of a pitched sensor is set by the arch and cylindrical base.
        sheet.flat_line(outline(base,view),"edge",True)
        sheet.flat_line(outline(arch,view),"edge",True)
    if view=="plan":
        sheet.flat_line(outline(arch,view),"edge",True)
    # Window boundaries on the dome. At the top of the dome the window runs
    # across y between the two recessed edges.
    if view in ("plan","iso","front"):
        for y in (-16,16):
            r=sqrt(37.5**2-y*y)
            curve=[ax(27.5+r*sin(t),y,-r*cos(t)) for t in (k*pi/24 for k in range(25))]
            if view=="iso":
                curve=[p for p in curve if p[2]>=32]
            sheet.draw(curve,"edge")
    feature_lines(sheet,form,rear,fore)
    if not detail:
        draw_alt(sheet,neck)
        if view in ("side","plan","front"):
            coord=dict(side=(115,139),plan=(108,-101),front=(-117,151))[view]
            sheet.text(*coord,"Dashed outline · C1 build","note")
    else:
        for i,(x,y,hw,lo,hi) in enumerate(neck.sections,1):
            station_y=hi+8 if view=="side" else y+hw+10
            sheet.text(x-2,station_y,str(i),"note")
            if view=="side":
                sheet.flat_line(((x,lo),(x,hi)),"axis")
            else:
                sheet.flat_line(((x,y-hw),(x,y+hw)),"axis")
        if view=="side":
            sheet.flat_line(((173.8,-46),(173.8,49.25)),"alt")
            sheet.text(119,30,"Front end frame","note")
        else:
            sheet.flat_line(((160.8,-97),(160.8,97)),"alt")
            sheet.flat_line(((173.8,-97),(173.8,97)),"alt")
            sheet.text(117,-106,"Front end frame","note")
    if view=="iso":
        subtitle=form.description
    elif detail:
        subtitle="Loft sections 1–4 · Ø87 collar · axis 15° down"
    else:
        subtitle={"side":"Stand pose · x forward → · z up ↑",
                  "plan":"Stand pose · x forward → · y left ↑",
                  "front":"Stand pose · y left → · z up ↑"}[view]
    sheet.save(subtitle)

if __name__=="__main__":
    for form in FORMS:
        for view in VIEWS:
            scene(form,NECKS[form.neck],view)
    crown=FORMS[2]
    for key in ("center","offset"):
        for view in DETAIL:
            scene(crown,NECKS[key],view,detail=True)
