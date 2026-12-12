"""Private tagged standing assembly, CAD captures, and static service queries."""
import json
import math
import os
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from model import D,ROOT,SC,TAG,read,cmd,dump
COVER=ROOT/'scratch/cover_opts'
ENV={**os.environ,'TINFOX_ASM_TAG':TAG,'SOLIDCRAFT_GPU':'software','RAYON_NUM_THREADS':'2','MESA_SHADER_CACHE_DISABLE':'true','PYTHONDONTWRITEBYTECODE':'1'}
CAMERAS={'quarter':dict(target=[-14,0,-90],distance=2300,yaw=.68,pitch=.235,fov=.30),'side':dict(target=[-14,0,-90],distance=12000,yaw=0,pitch=0,fov=.055)}
W,H=1000,810
def execute(name,args,limit=85):
    with (D/(name+'.log')).open('w') as log:
        p=subprocess.run([str(SC),*map(str,args)],cwd=ROOT,env=ENV,stdout=log,stderr=log,timeout=limit)
    if p.returncode: raise RuntimeError(name+' '+(D/(name+'.log')).read_text()[-1600:])
def inserts(v):
    old=read(COVER/'studio_frame_b.json')
    if not v:return old
    c=[]
    replace={'pack_receiver':'receiver7','end_frame':'end','deck':f'deck{v}','floor':f'floor{v}'}
    for item in old:
        p=item['params']; part=Path(p['path']).stem
        if part=='side_door':continue
        if part in replace:p['path']=str(D/(replace[part]+'.sc'))
        c.append(item)
    names={'ServiceSide':f'v{v}service','PullDoor':f'v{v}door'}
    names.update({'UnderfloorKeel':'keel'} if v==1 else {'SideChord':'chord'})
    return c+[cmd('component.insert_design',path=str(D/(n+'.sc')),name=occ) for occ,n in names.items()]
def assembly(v):
    tag=f'standing_{TAG}_{v}'
    c=inserts(v)+read(COVER/'studio_today.json')
    for q in c:
        if Path(q['params']['path']).stem=='lidar_puck':
            q['params']={'path':str(D/'puck_h0.sc'),'name':'Lidar'}
    dump(D/(tag+'.json'),c)
    execute(tag,['run',D/(tag+'.json'),'--save',D/(tag+'.sc'),'--allow-errors','--results','--quiet','--json-out',D/(tag+'_placed.json')])
def capture(q):
    v,view=q; tag=f'standing_{TAG}_{v}'; name=f'{view}_{v}'
    execute(name,['snapshot','--in',D/(tag+'.sc'),'--out',D/(name+'.png'),'--width',W,'--height',H,
                  '--camera',json.dumps(CAMERAS[view]),'--no-grid','--no-axes','--quality','coarse'],80)
def pack(v,nominal=False):
    n=f'pull_{v}'+('_94' if nominal else '')
    c=[q for q in inserts(v) if (q['params'].get('name','').endswith('rollfixed') or not q['params'].get('name','').startswith(('FL_','RL_','RR_','FR_'))) and q['params'].get('name')!='PullDoor']
    # Sweep over full extraction, with only known bearing contacts excluded from
    # the clearance number reported separately by surface. The actual packet
    # moves on its real receiver. The door is physically removed.
    if nominal:
        for q in c:
            if Path(q['params']['path']).stem=='m18_pack':q['params']['path']=str(D/'pack94.sc')
    for pack in ('PackRight:1','PackRight:2'):
        c.append(cmd('inspect.sweep_clearance',occurrence=pack,direction=[0,1,0],**{'from':0,'to':220,'step':10},clearance=0))
    dump(D/(n+'.json'),c)
    execute(n,['run',D/(n+'.json'),'--results','--quiet','--json-out',D/(n+'_results.json')])
def compose():
    from PIL import Image,ImageDraw,ImageFont
    header=74; separator=42
    canvas=Image.new('RGB',(3*W,header+2*H+separator),'#eaf0f3')
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('DejaVuSans.ttf',31)
    small=ImageFont.truetype('DejaVuSans.ttf',22)
    for k,title in enumerate(['Today  ·  frame B','V1  ·  Keel and chine','V2  ·  Roll-section side beam']):
        draw.text((k*W+32,header/2),title,font=font,anchor='lm',fill='#25343e')
        for view,y in [('quarter',header),('side',header+H+separator)]:
            with Image.open(D/f'{view}_{k}.png') as im:canvas.paste(im.convert('RGB'),(W*k,y))
        draw.text((k*W+32,header+H+separator/2),'Side elevation',font=small,fill='#46535c',anchor='lm')
        if k:draw.line((k*W,0,k*W,canvas.height),fill='#aab6c0',width=2)
    canvas.save(ROOT/'renders/belly_options.png')
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        if sys.argv[1]=='assemble': list(pool.map(assembly,[0,1,2]))
        elif sys.argv[1]=='render': list(pool.map(capture,[(v,k) for k in CAMERAS for v in range(3)]))
        elif sys.argv[1]=='pull':list(pool.map(pack,[1,2]))
        elif sys.argv[1]=='compose':compose()
