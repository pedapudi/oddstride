from parts import *
import copy
from functools import partial
import numpy as np
BASE=ROOT/'scratch/cover_opts'
def placing(origin,target,R):
    R=np.array(R,float);M=np.column_stack([R,np.asarray(target)-R@np.asarray(origin)])
    return M.round(10).ravel().tolist()
def component_boards():
    source=read(ROOT/'scratch/elec_layout/install/board_stack.json')
    allpar=[C('parameters.add',name=k,expression=v) for k,v in {'deck_z':'49.25 mm','sheet_t':'3.175 mm','m3_clear':'3.4 mm','m4_clear':'4.5 mm'}.items()]+source[:41]
    for name,steps,bodies in [('logic',source[47:49],['BoardLogic','BoardLogicParts']),('core',source[41:47],['BoardCore','BoardCoreParts','BoardCoreHeatsink'])]:
        colors=['#326d50','#7b9d88','#939998']
        build(name,allpar+steps+[C('appearance.assign',bodies=[b],color=k) for b,k in zip(bodies,colors)])
    c=[]
    for i,(_,x,y) in enumerate(holes()):
        c.append(cylinder('Standoff'+str(i),'Post'+str(i),[x,y,DECK],5.5,30,op='new'))
    c.append(C('appearance.assign',bodies=['Standoff'+str(i) for i in range(len(holes()))],color='#aba89e'))
    build('standoffs',c)
    build('pad',rr('SupplyPad','HeatPad',131.5,-.75,189.9,36.05,65.425,.5,3)+color('SupplyPad',False,'#8a99a0'))
def boards():
    out=[];rotate=[[0,1,0],[-1,0,0],[0,0,1]]
    for n,o,r in [('Logic',(-133,-56,72.425),np.eye(3)),('Core',(-17,-65,82.425),rotate),
                  ('Power',(-54.5,-71,58.425),[[0,1,0],[1,0,0],[0,0,-1]])]:
        x,y,_=LAY[n];path=L/'pdn2_layout.sc' if n=='Power' else D/(n.lower()+'.sc')
        out.append(insert(path,n,placing(o,[x,y,PZ],r)))
    for n in ('RearBreakout','FrontBreakout'):
        x,y,a=LAY[n];out.append(insert(L/'breakout.sc',n,mtx(x,y,PZ,a)))
    return out+[insert(D/'standoffs.sc','BoardMounts'),insert(D/'pad.sc','ThermalPad')]
def body(cover=True,door=True,electronics=True,packs=True):
    c=[insert(D/'frame.sc','FrontFrame',mtx(DX)),insert(D/'frame.sc','RearFrame',mtx(-DX,angle=180))]
    for n in ['carrier','floor','spar','web','neck']+(['cover'] if cover else [])+(['door'] if door else []):
        c.append(insert(D/(n+'.sc'),n.capitalize()))
    for n in ['receiver','keeper']:c.append(insert(D/(n+'.sc'),n.capitalize(),mtx(y=-11.92)))
    # Fixed camera fascia mounts at the new forward bulkhead, above the deck.
    c += [insert(B/'puck_h0.sc','Scanner',mtx(CX-165,0,15)),insert(ROOT/'build/sensor_fascia.sc','CameraHead',mtx(TIP-274.4,0,82))]
    if packs:
        for s,n in [(1,'PackFront'),(-1,'PackRear')]:c.append(insert(D/'pack12.sc',n,mtx(s*57,98.4,-61,180)))
    return c+(boards() if electronics else [])
def legs():
    out=[]
    for e in read(BASE/'studio_frame_b.json'):
        p=e['params'];leg=p.get('name','')[:2]
        if leg not in ['FL','FR','RL','RR']:continue
        p['matrix'][3]+=DX*(1 if leg[0]=='F' else -1)
        out.append(e)
    return out
def original(which,closed=True):
    if which=='V2':f=B/'standing_belly_2.json'
    else:f=B/'standing_belly_0.json'
    c=[q for q in read(f) if q['params'].get('name','')[:2] not in ('FL','FR','RL','RR')]
    if not closed:
        c=[q for q in c if Path(q['params']['path']).stem!='today']
        c += [insert(ROOT/'build/board_stack.sc','OriginalBoards')]
    return c
def assembly(n,c):
    cli(n,['run',save(n,c),'--save',D/(n+'.sc'),'--results','--quiet','--allow-errors','--json-out',D/(n+'_placements.json')])
def prep():
    items=[('proposal',body()+legs()),('opened',body(False)+legs()),('today_open',original('Today',False)+[q for q in read(BASE/'studio_frame_b.json') if q['params'].get('name','')[:2] in ('FL','FR','RL','RR')])]
    with ThreadPoolExecutor(3) as ex:list(ex.map(lambda t:assembly(*t),items))
def pull():
    # One seating-to-extraction batch. Both pack sizes are installed at their
    # common rail-head datum. The nearest front/rear geometry is symmetric.
    c=body(cover=True,door=False,electronics=True,packs=False)
    c += [q for q in legs() if q['params']['name'].endswith('rollfixed')]
    c += [insert(D/'pack12.sc','Large',mtx(57,98.4,-61,180)),insert(ROOT/'build/m18_pack.sc','Small',mtx(-57,86.48,-46,180))]
    for n in ['Large','Small']:
        c.append(C('inspect.sweep_clearance',occurrence=n+':1',direction=[0,1,0],**{'from':0,'to':220,'step':10},clearance=0))
    cli('withdrawal',['run',save('withdrawal',c),'--results','--quiet','--json-out',D/'withdrawal_out.json'])
if __name__=='__main__':
    if sys.argv[1]=='boards':component_boards()
    if sys.argv[1]=='assembly':prep()
    if sys.argv[1]=='pull':pull()
