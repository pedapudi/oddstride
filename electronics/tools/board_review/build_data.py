import json, re
from PIL import Image
import os
A=os.path.dirname(os.path.abspath(__file__))+'/build/'
G=A+'iso/'
B=json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/boards.json'))
L=json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout_compact.json'))
M=json.load(open(A+'map.json'))
CU={k:json.load(open(A+f'copper_{k}.json')) for k in ['logic','pdn','pdn2','breakout6','usbpd'] if os.path.exists(A+f'copper_{k}.json')}
RULES=[(re.compile(r['match']),r['cls'],r['why']) for r in L['service_rules']]
NAMES={'logic':'Logic board','pdn':'PDN core','pdn2':'PDN2','breakout6':'Leg breakout','usbpd':'USB-PD board'}
NOTE={'logic':'One per robot. Leg CAN, USB, controller sockets and peripheral plugs.',
      'pdn':'One per robot. Battery input, master switching, brake and 58 V distribution.',
      'pdn2':'One per robot. Low-voltage rails; sits on its finned plate.',
      'breakout6':'Two per robot, one beside each leg pair. Six leg XT30s with fuses.',
      'usbpd':'Not optimized, and no intended use yet. Two USB-C Power Delivery ports, fed from the PDN2 12V EXT outlet.'}
KEY=re.compile(r'^(J|F|SW|U|XF|P|Q|LED|BT|K|Y)_')
MAR=90
out=[]
for k in ['logic','pdn','pdn2','breakout6','usbpd']:
    b=B[k]; W,H=b['size']; parts=b['parts']
    views=[]
    for side in ['top','bottom']:
        m=M[f'{k}_{side}']; im=Image.open(A+f'img/{k}_plan_{side}.png').convert('RGB')
        cx0,cy0=max(0,m['x0']-MAR),max(0,m['y0']-MAR); cx1,cy1=min(im.width,m['x1']+MAR),min(im.height,m['y1']+MAR)
        im.crop((cx0,cy0,cx1,cy1)).save(A+f'site/img/{k}_{side}.jpg',quality=86)
        views.append(dict(side=side,src=f'img/{k}_{side}.jpg',w=cx1-cx0,h=cy1-cy0,
                          x0=m['x0']-cx0,y0=m['y0']-cy0,x1=m['x1']-cx0,y1=m['y1']-cy0,sx=m['sx'],sy=m['sy']))
    im=Image.open(G+f'{k}_top.png').convert('RGB'); im.save(A+f'site/img/{k}_iso.jpg',quality=84)
    views.append(dict(side='3d',src=f'img/{k}_iso.jpg',w=im.width,h=im.height))
    for c in CU.get(k,[]):   # copper layers, seen from the top (copper.py)
        views.append(dict(side='cu-'+c['layer'],label=c['layer'],src=c['src'],w=c['w'],h=c['h'],x0=c['x0'],y0=c['y0'],
                          x1=c['x1'],y1=c['y1'],sx=(c['x1']-c['x0'])/W,sy=(c['y1']-c['y0'])/H))
    ps=[]
    for p in parts:
        if not KEY.match(p['ref']): continue
        name=f"{k}:{p['ref']}"; cls,why='',''
        for rx,c,w in RULES:
            if rx.search(name): cls,why=c,w; break
        ps.append(dict(s='B' if p.get('side')=='bottom' else 'F',r=p['ref'],v=p.get('value',''),fp=p['fp'].split(':')[-1],c=[round(v,2) for v in p['c']],
                       bx=[round(v,2) for v in p['box']],h=p.get('h'),m=p.get('mate_hint'),cls=cls,why=why,
                       pop=p.get('populate','1')))
    ORD=['J','P','F','XF','SW','U','Q','LED','BT','K','Y']
    ps.sort(key=lambda q:(ORD.index(q['r'].split('_')[0]) if q['r'].split('_')[0] in ORD else 99, q['r']))
    t=open(f'/home/sunil/git/oddstride/electronics/tools/out/{k}/{k}.kicad_pcb').read()
    nfp=len(re.findall(r'^\s*\(footprint ',t,re.M)); nmod=len(re.findall(r'\(model ',t))
    out.append(dict(id=k,name=NAMES[k],note=NOTE[k],size=[W,H],nparts=len(parts),nfp=nfp,nmod=nmod,views=views,parts=ps))
json.dump(out,open(A+'site/boards.json','w'),separators=(',',':'))
for o in out: print(o['id'],len(o['parts']),o['nfp'],o['nmod'],[ (v['w'],v['h']) for v in o['views']])
