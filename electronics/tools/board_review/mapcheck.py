import json, re, sys
from PIL import Image, ImageDraw
B=json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/boards.json'))
def bbox(path):
    im=Image.open(path).convert('RGB'); W,H=im.size; px=im.load()
    xs=[];ys=[]
    for y in range(0,H,2):
        for x in range(0,W,2):
            r,g,b=px[x,y]
            if b<110 and g>=b: xs.append(x); ys.append(y)
    return min(xs),min(ys),max(xs),max(ys),im
out={}
for k in ['logic','pdn','pdn2','breakout6','usbpd']:
    W,Hb=B[k]['size']
    for side in ['top','bottom']:
        x0,y0,x1,y1,im=bbox(f'img/{k}_plan_{side}.png')
        sx=(x1-x0)/W; sy=(y1-y0)/Hb
        out[f'{k}_{side}']=dict(x0=x0,y0=y0,x1=x1,y1=y1,sx=sx,sy=sy)
        print(k,side,(x0,y0,x1,y1),round(sx,3),round(sy,3))
        if k in sys.argv[1:]:
            d=ImageDraw.Draw(im)
            for p in B[k]['parts']:
                if p['side']!=side or not re.match(r'(J|F|SW|U|XF|P_)',p['ref']): continue
                a,b_,c,e=p['box']
                X=(lambda v: x0+v*sx) if side=='top' else (lambda v: x1-v*sx)
                Y=lambda v: y1-v*sy
                xa,xb=sorted((X(a),X(c))); ya,yb=sorted((Y(b_),Y(e)))
                d.rectangle([xa,ya,xb,yb],outline=(255,0,0),width=3)
            im.save(f'chk_{k}_{side}.png')
json.dump(out,open('map.json','w'),indent=1)
