import math,sys,pathlib
from PIL import Image,ImageDraw
D=pathlib.Path("/home/sunil/git/oddstride/tinfox/solidcraft/releases/quote-frames")
KEY={2.5:("M3 tap",(220,30,30)),3.3:("M4 tap",(220,30,30)),3.4:("M4 tap",(220,30,30)),5.4:("PEM S-M4-2 nut",(30,70,220)),4.5:("clearance",(20,150,60)),8.06:("hip sleeve socket (reamed, not tapped)",(240,140,0))}
def parse(f):
    L=[x.strip() for x in open(f).read().split("\n")]
    ents=[];cur=None;inent=False
    for i in range(0,len(L)-1,2):
        c,v=L[i],L[i+1]
        if c=="0":
            cur={"t":v,"d":{}} ;ents.append(cur)
        elif cur is not None and c not in cur["d"]: cur["d"][c]=v
        elif cur is not None and c in("10","20","11","21") : pass
    return ents
def parse2(f):
    L=[x.strip() for x in open(f).read().split("\n")]
    out=[];cur=None;ent=False
    for i in range(0,len(L)-1,2):
        c,v=L[i],L[i+1]
        if c=="0":
            cur={"t":v};out.append(cur)
        elif cur is not None: cur.setdefault(c,v)
    return [e for e in out if e["t"] in("LINE","ARC","CIRCLE")]
for f in sorted(D.glob("*/*.dxf")):
    E=parse2(f); pts=[]
    for e in E:
        if e["t"]=="CIRCLE": x,y,r=float(e["10"]),float(e["20"]),float(e["40"]); pts+= [(x-r,y-r),(x+r,y+r)]
        elif e["t"]=="LINE": pts+=[(float(e["10"]),float(e["20"])),(float(e["11"]),float(e["21"]))]
        else: x,y,r=float(e["10"]),float(e["20"]),float(e["40"]); pts+=[(x-r,y-r),(x+r,y+r)]
    x0=min(p[0] for p in pts);x1=max(p[0] for p in pts);y0=min(p[1] for p in pts);y1=max(p[1] for p in pts)
    s=min(2000/(x1-x0),1100/(y1-y0)); m=40
    W=int((x1-x0)*s)+2*m; H=int((y1-y0)*s)+2*m+150
    im=Image.new("RGB",(W,H),"white"); d=ImageDraw.Draw(im)
    P=lambda x,y:(m+(x-x0)*s, m+(y1-y)*s)
    used=set()
    for e in E:
        lay=e.get("8")
        col=(0,0,0) if lay=="CUT" else ((0,0,255) if lay=="BEND_UP" else (200,0,200))
        if e["t"]=="LINE":
            d.line([P(float(e["10"]),float(e["20"])),P(float(e["11"]),float(e["21"]))],fill=col,width=2)
        elif e["t"]=="ARC":
            cx,cy,r=float(e["10"]),float(e["20"]),float(e["40"]); a0,a1=float(e["50"]),float(e["51"])
            (px,py)=P(cx,cy); rr=r*s
            d.arc([px-rr,py-rr,px+rr,py+rr],start=-a1,end=-a0,fill=col,width=2)
        else:
            cx,cy,r=float(e["10"]),float(e["20"]),float(e["40"]); k=round(2*r,2)
            lab,c=KEY.get(k,("other %.2f"%k,(120,120,120))); used.add((k,lab,c))
            (px,py)=P(cx,cy); rr=max(r*s,3)
            d.ellipse([px-rr,py-rr,px+rr,py+rr],fill=c,outline="black")
            if k in(3.3,3.4,2.5): d.line([px-rr-3,py,px+rr+3,py],fill=c,width=1);d.line([px,py-rr-3,px,py+rr+3],fill=c,width=1)
    yy=H-140; d.text((m,yy),f"{f.parent.name}/{f.name}  units mm  (outline black, bend lines blue/magenta dashed layers BEND_UP/BEND_DOWN)",fill="black"); yy+=18
    cnt={}
    for e in E:
        if e["t"]=="CIRCLE": cnt[round(2*float(e["40"]),2)]=cnt.get(round(2*float(e["40"]),2),0)+1
    for k,lab,c in sorted(used):
        d.ellipse([m,yy,m+12,yy+12],fill=c,outline="black"); d.text((m+20,yy),f"dia {k} mm x {cnt[k]}: {lab}",fill="black"); yy+=18
    im.save(f.with_suffix(".png")); print(f.name,W,H,cnt)
