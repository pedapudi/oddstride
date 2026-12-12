"""Lay out the four study plates. Dimensions are taken from the CAD datums."""
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter, ImageOps
from layout import *
import sys

PAPER="#f2f5f4"; INK="#26393d"; MUTED="#567074"; GRAY="#a7b4b5"
CORE="#78ada4"; LOGIC="#b5c88c"; BRK="#de9f6d"; PDN="#6fa3c2"
PACK="#9b4c48"; COOL="#397fa2"; FUSE="#b55f37"; HOT="#a36337"
W,H=1000,810
B=ROOT/"scratch/belly"

def font(n,bold=False):
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",n)
def txt(draw,xy,s,n=24,fill=INK,bold=False,anchor=None):
    draw.text(xy,s,font=font(n,bold),fill=fill,anchor=anchor)
def arrow(d,a,b,color=INK,width=3):
    d.line((a,b),fill=color,width=width)
    theta=math.atan2(b[1]-a[1],b[0]-a[0])
    tip=12
    d.polygon([b,*[(b[0]-tip*math.cos(theta+t),b[1]-tip*math.sin(theta+t)) for t in (-.5,.5)]],fill=color)
def crop_renders(view):
    filename="quarter" if view=="studio" else "side"
    return [Image.open(p).convert("RGB") for p in [B/f"{filename}_0.png",B/f"{filename}_2.png",HERE/f"{filename}.png"]]

def comparison(view):
    imgs=crop_renders(view)
    side=view=="side"
    base=Image.new("RGB",(3*W,75+H+(210 if side else 0)),PAPER)
    d=ImageDraw.Draw(base)
    names=["Today · frame B","V2 · roll-section side beam","Packs on top · private study"]
    for i,(im,name) in enumerate(zip(imgs,names)):
        base.paste(im,(i*W,75))
        txt(d,(i*W+30,35),name,32,bold=True,anchor="lm")
        if i: d.line((i*W,0,i*W,75+H),fill=GRAY,width=2)
    if side:
        # Each scanline has the same renderer background at the left image
        # border. Extract and trace the complete visible foreground silhouette.
        panel=Image.new("RGB",(W,H),"#e8eeee")
        for i,color in [(0,"#587b87"),(1,"#7b9490"),(2,"#874a47")]:
            im=imgs[i]; bg=im.crop((0,0,1,H)).resize((W,H))
            mask=ImageChops.difference(im,bg).convert("L").point(lambda g: 255 if g>18 else 0)
            edge=ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(7)))
            panel.paste(Image.new("RGB",(W,H),color),(0,0),edge)
        panel.thumbnail((340,190),Image.Resampling.LANCZOS)
        base.paste(panel,(50,75+H+12))
        txt(d,(420,75+H+51),"Whole silhouette overlay",28,bold=True)
        for i,(color,label) in enumerate([("#587b87","Today"),("#7b9490","V2"),("#874a47","Packs on top")]):
            x=420+i*220
            d.line((x,75+H+111,x+32,75+H+111),fill=color,width=4)
            txt(d,(x+42,75+H+111),label,23,anchor="lm")
        txt(d,(2050,75+H+58),f"Deck Z {DECK:.1f}   ·   pack tops Z {PACK_TOP:.1f}   ·   scan Z {SCAN:.1f}",28,bold=True)
        txt(d,(2050,75+H+112),"Level-ray margin 2 mm in normal scan mode",24,fill=MUTED)
    base.save(ROOT/"renders"/f"top_{view}.png")

class Plot:
    def __init__(self, draw, x,y,scale):
        self.d,self.x,self.y,self.s=draw,x,y,scale
    def point(self,p): return (self.x+p[0]*self.s,self.y-p[1]*self.s)
    def line(self,pts,color=INK,width=3):
        self.d.line([self.point(p) for p in pts],fill=color,width=width,joint="curve")
    def poly(self,pts,fill,outline=INK,width=2):
        self.d.polygon([self.point(p) for p in pts],fill=fill,outline=outline,width=width)
    def rect(self,a,b,fill=None,outline=INK,width=2):
        self.d.rectangle((self.point((a[0],b[1])),self.point((b[0],a[1]))),fill=fill,outline=outline,width=width)
    def round(self,a,b,r,fill=None,outline=INK,width=2):
        self.d.rounded_rectangle((self.point((a[0],b[1])),self.point((b[0],a[1]))),r*self.s,
                                 fill=fill,outline=outline,width=width)
    def circ(self,p,r,fill=None,outline=INK,width=2):
        x,y=self.point(p); rr=r*self.s
        self.d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=fill,outline=outline,width=width)
    def label(self,p,s,n=23,fill=INK,anchor="mm",bold=False):
        txt(self.d,self.point(p),s,n,fill,bold,anchor)
    def arrow(self,a,b,col=INK):
        arrow(self.d,self.point(a),self.point(b),col)
    def dashed(self,a,b,col=GRAY,width=2):
        ap,bp=self.point(a),self.point(b)
        length=math.dist(ap,bp)
        for i in range(0,int(length),15):
            f=i/length; g=min((i+8)/length,1)
            s=[a+(b-a)*f for a,b in zip(ap,bp)]
            e=[a+(b-a)*g for a,b in zip(ap,bp)]
            self.d.line((tuple(s),tuple(e)),fill=col,width=width)

def plan(d):
    p=Plot(d,650,455,1.94)
    p.round((-END_X,-117),(END_X,117),20,"#e1e8e7",GRAY)
    for sx in [-1,1]:
        for sy in [-1,1]:
            a,b=sorted([sx*98,sx*176.9])
            p.round((a,sy*68-43.5),(b,sy*68+43.5),8,"#cfd9d7",GRAY)
    p.rect((-96,-65),(20,65),CORE)
    for sx in (-1,1):
        x=BREAK_X[sx]
        p.rect((x,BRK_Y),(x+69,BRK_Y+91),BRK)
        for u,v in BRK_HOLES: p.circ(brk(sx,u,v)[:2],1.2,PAPER)
        for u in (-23.5,0,23.5):
            for edge in (x,x+69): p.line(((edge,u),(edge+(-24.5 if edge==x else 24.5),u)),HOT,3)
    p.rect((-23,-56),(87,56),None,"#617741",5)
    for u,v in LOGIC_HOLES.values():p.circ(logic(u,v)[:2],1.2,PAPER,"#617741")
    p.rect((-71,PDN_Y),(71,PDN_Y+1.6),PDN,COOL,3)
    p.rect((-79,90),(16,104),PDN,COOL,3)
    p.rect((74,69),(84,109),PDN,COOL,3)
    p.arrow((-93,106),(65,105),COOL); p.arrow((84,90),(96,109),COOL)
    p.arrow((-90,132),(-90,108),COOL)
    for x in (-PACK_X,PACK_X):
        for y in (-PACK_L/2,PACK_L/2):
            p.dashed((x-PACK_H/2,y),(x+PACK_H/2,y),PACK)
        for a in (-PACK_H/2,PACK_H/2):p.dashed((x+a,-PACK_L/2),(x+a,PACK_L/2),PACK)
    p.arrow((-PACK_X,70),(-PACK_X,103),PACK); p.arrow((PACK_X,-70),(PACK_X,-103),PACK)
    p.dashed((-END_X,0),(165,0))
    routes=json.loads((HERE/"routes.json").read_text())
    for n in ("FR","RR"):
        path=[q[:2] for q in routes["CAN"][n]["path"]]
        for a,b in zip(path,path[1:]):
            p.dashed(a,b,"#69578f",3)
    p.label((-3,-87),"CAN trunk examples",17,fill="#69578f")
    p.label((-67,-45),"Rear breakout",20,bold=True)
    p.label((56,-45),"Front breakout",20,bold=True)
    p.label((-55,58),"Motor core below",18,bold=True)
    p.label((42,47),"Logic over front board",18,fill="#3b552c",bold=True)
    p.label((-5,76),"pdn2 on edge",18,fill=COOL,bold=True)
    p.label((-64,105),"IN",18,fill=COOL,bold=True)
    p.label((84,114),"OUT",18,fill=COOL,bold=True)
    p.arrow((132,-97),(165,-97)); p.label((171,-97),"+X",19,anchor="lm")
    p.arrow((132,-97),(132,-68)); p.label((132,-62),"+Y",19)

def yz(d):
    p=Plot(d,570,1203,2.82)
    r=ROLL_R
    theta=math.asin(DECK_UNDER/r)
    angles=[-math.pi/2+(theta+math.pi/2)*i/120 for i in range(121)]
    outside=[(68+r*math.cos(t),r*math.sin(t)) for t in angles]
    radial=r-WALL
    inside=[(68+radial*math.cos(t),radial*math.sin(t)) for t in angles]
    p.poly(outside+inside[::-1],"#9aa9aa")
    p.poly([(-x,z) for x,z in outside+inside[::-1]],"#9aa9aa")
    p.rect((-68,-r),(68,-r+WALL),"#9aa9aa")
    p.rect((-DECK_Y,DECK_UNDER),(DECK_Y,DECK),"#d5d9cf")
    p.rect((-PACK_L/2,PACK_BOTTOM),(PACK_L/2,PACK_TOP),"#c68880",PACK)
    p.rect((-65,CORE_Z),(65,CORE_Z+PCB),CORE)
    p.rect((-29,CORE_Z-25),(29,CORE_Z),CORE)
    p.rect((BRK_Y,UPPER_Z),(BRK_Y+91,UPPER_Z+PCB),BRK)
    p.rect((PDN_Y,PDN_Z0),(PDN_Y+PCB,PDN_Z0+76),PDN)
    p.rect((PDN_Y+PCB,PDN_Z0+37.3),(PDN_Y+PCB+14.9,PDN_Z0+74.1),PDN,COOL)
    p.rect((86,-15),(104,31),"#b0c7d3",COOL)
    p.dashed((-118,0),(118,0))
    p.arrow((0,-75),(0,-54),MUTED)
    p.label((0,-82),"Lower pan · 3 mm skin",20)
    p.label((0,93),"Side-on pack",26,bold=True)
    p.arrow((69,90),(112,90),PACK)
    p.label((89,102),"Pull +Y",19,PACK)
    p.label((0,58),"3 mm above deck",19)
    p.label((-99,40),"R49.25",19)
    p.label((91,17),"pdn2",20,COOL)
    p.label((0,-36),"Core sink",19)
    p.label((0,-8),"Core PCB Z −16.3",19)
    p.label((74,56),"Deck Z "+str(round(DECK,1)),19,anchor="lm")
    p.label((-8,21),"Rear breakout",19)

def xz(d):
    p=Plot(d,1655,1264,2.62)
    p.rect((-110,-49.25),(110,-46.25),"#a8b5b6")
    p.rect((-112,DECK_UNDER),(112,DECK),"#cfd7d3")
    p.rect((105,42.8),(112.2,DECK_UNDER),"#a8b5b6")
    p.rect((112.2,42.8),(175.45,42.8+SHEET),"#a8b5b6")
    for sign in (-1,1):
        root=sign*(PACK_X+PACK_H/2)
        bounds=sorted([root,root-sign*66.8])
        p.rect((bounds[0],PACK_BOTTOM),(bounds[1],PACK_TOP),"#c68880",PACK)
        other=root-sign*PACK_H
        p.dashed((other,PACK_BOTTOM),(other,PACK_TOP),PACK)
        p.dashed((root,PACK_TOP),(other,PACK_TOP),PACK)
    p.rect((-96,CORE_Z),(20,CORE_Z+PCB),CORE)
    p.rect((-68.5,CORE_Z-25),(-7.5,CORE_Z),CORE)
    p.rect((24,FRONT_Z),(93,FRONT_Z+PCB),BRK)
    p.rect((-96,UPPER_Z),(-27,UPPER_Z+PCB),BRK)
    p.rect((-96,UPPER_Z+PCB),(-27,UPPER_Z+PCB+14),"#f2dbac",BRK)
    p.rect((24,FRONT_Z+PCB),(93,FRONT_Z+20.6),"#f2dbac",BRK)
    p.rect((-23,LOGIC_FACE),(87,LOGIC_TOP),LOGIC)
    p.rect((-23,LOGIC_FACE-10),(-15,LOGIC_FACE),LOGIC)
    p.poly([(128,42.8+SHEET),(202,42.8+SHEET),(213,SEAT),(117,SEAT)],"#d5d9cf")
    p.rect((120,SEAT),(210,SEAT+8),"#a6b4b7")
    p.rect((127,SEAT+8),(203,SEAT+48),"#7a929a")
    p.dashed((165,SCAN),(-120,SCAN),COOL,4)
    p.label((-105,SCAN+10),"0° limiting ray · 2 mm above pack tops",19,COOL,anchor="lm")
    p.label((161,SEAT+55),f"L2 seat Z {SEAT:.1f}",21,bold=True)
    p.label((-64,77),"Rear pack",23,bold=True)
    p.label((53,77),"Front pack",23,bold=True)
    p.label((3,-63),"5 mm below core sink",18)
    p.label((-67,21),"20.6 mm fuses",18)
    p.label((52,-20),"Front fuses",18)
    p.label((39,27),"Logic, inverted",18)
    p.arrow((-10,15),(-21,27),HOT)
    p.label((0,10),"2 mm rear plug gap",18,HOT,anchor="lm")
    p.arrow((99,-65),(132,-65));p.label((137,-65),"+X",19,anchor="lm")

def sections():
    im=Image.new("RGB",(2390,1515),PAPER)
    d=ImageDraw.Draw(im)
    txt(d,(44,35),"Packs on top · package and clearances",41,bold=True)
    txt(d,(46,95),"Body coordinates in mm  ·  board and pack envelopes",25,MUTED)
    for box in [(35,146,1238,723),(1260,146,2355,723),(35,748,1140,1450),(1160,748,2355,1450)]:
        d.rounded_rectangle(box,22,fill="#fafcfa",outline="#d7e0de",width=2)
    txt(d,(64,164),"Plan · deck removed",29,bold=True)
    txt(d,(1293,166),"Service and construction",29,bold=True)
    txt(d,(64,770),"YZ · rear pack at X −40",29,bold=True)
    txt(d,(1195,770),"XZ · centreline",29,bold=True)
    plan(d); yz(d); xz(d)
    items=[
        ("Pack service","Rails run along Y. The packs pull in opposite directions.\nPinch vertically through the 22 mm deck slot and from above."),
        ("Fuse service","Remove packs and six captive M4 deck screws.\nPull rear fuses +Z with 40 mm available.\nRelease two more tray screws to expose the front row."),
        ("Cable exits","Both knee leads use the outboard socket row.\nMotor leads 191–380 mm; breakout links 128–153 mm.\nKeep the 15 mm connector exits and the hip-axis loops."),
        ("Thermal path","21 W plate → 0.5 mm pad → 6061 fin bank.\nSide intake aft, forward exhaust, 2.07 L/s at 30 W.")]
    for i,(title,s) in enumerate(items):
        y=231+i*118
        txt(d,(1293,y),title,24,bold=True)
        txt(d,(1293,y+32),s,22,MUTED)
    txt(d,(45,1474),"The level tuck interferes with the shell. The sectioned layout is a study with provisional rail, duct and harness interfaces.",23,MUTED)
    im.save(ROOT/"renders/top_sections.png")

def opened():
    im=Image.new("RGB",(1670,900),PAPER)
    im.paste(Image.open(HERE/"open.png").convert("RGB"),(20,70))
    d=ImageDraw.Draw(im)
    txt(d,(34,29),"Electronics under the lift-off deck",38,bold=True)
    rows=[
        ((493,533),"Rear breakout","Fuses pull +Z after the six deck screws.",BRK),
        ((428,610),"Motor core","Low control stage with a 25 mm sink below.",CORE),
        ((656,565),"Front breakout","Open the logic tray for fuse and plug reach.",BRK),
        ((661,293),"Control logic · lifted","Components face down in the installed position.",LOGIC),
        ((369,405),"pdn2 · outboard flank","Supply plate clamps to the finned 6061 member.",PDN),
        ((309,367),"Cooling and harness","Fin channels and fan path are shown in the plan.",COOL),
    ]
    for i,(p,name,detail,color) in enumerate(rows):
        yy=158+i*107
        d.ellipse((p[0]-16,p[1]-16,p[0]+16,p[1]+16),fill=color,outline="#ffffff",width=2)
        txt(d,p,str(i+1),18,"#ffffff",True,anchor="mm")
        d.ellipse((1065,yy-15,1106,yy+26),fill=color)
        txt(d,(1086,yy+6),str(i+1),22,"#ffffff",True,anchor="mm")
        txt(d,(1123,yy),name,25,bold=True)
        txt(d,(1123,yy+38),detail,19,MUTED)
    im.save(ROOT/"renders/top_open.png")

if __name__=="__main__":
    for view in ("studio","side"): comparison(view)
    sections()
    opened()
