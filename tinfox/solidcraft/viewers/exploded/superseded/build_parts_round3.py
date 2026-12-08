import json,struct,re,sys
X=sys.argv[1]
b=open(X+'/tinfox.glb','rb').read(); L=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+L])
LAY=json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout_belly_top.json'))['boxes']
parent={c:i for i,n in enumerate(J['nodes']) for c in n.get('children',[])}
def bb(n):
    a=J['accessors'][J['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION']]; return a['min'],a['max']
BOARD={'logic':'logic','opi':'opi','pdn':'pdn','pdn2':'pdn2','breakout6':'brkR','breakout6_front':'brkF'}
G={}
def body_group(nm,n):
    base=re.sub(r' \(\d+\)$','',nm)
    if base=='body_v10' or base.startswith('Grommet'): return 'shell'
    if base in('TrackL','TrackR','RadioBlock','KnobRadio','GnssBlock','KnobGnss'): return 'track'
    if base.startswith('L2'): return 'l2'
    if base in('FrontCover','StopCap','Cowl'): return 'nose'
    if base in('CamPane','CamBoard'): return 'camera'
    if base in('RearCover','RearStopCap'): return 'rear'
    if base.startswith('SkinL') or base=='InletMesh': return 'skinL'
    if base.startswith('SkinR') or base=='ExhMesh': return 'skinR'
    if base=='BottomPanel': return 'bottom'
    if base=='EndFrame': return 'frameF' if bb(n)[0][0]>0 else 'frameR'
    if base in('Pack','RubberBase'): return 'packs'
    if base in('BrakePackBridge','TwinPackReceiver') or base.startswith(('RailCatch','PivotPin','Release')): return 'dock'
    m=re.fullmatch(r'I(\d+)',base)
    if m:
        q=LAY[int(m.group(1))]; k=q['kind']
        if q['board'] in BOARD: return BOARD[q['board']]
        return {'plate':'plates','web':'plates','deck':'plates','fan':'fans','resistor':'resistor','recv':'dock'}.get(k,'plates')
    return None
out={}
for i,n in enumerate(J['nodes']):
    if 'mesh' not in n: continue
    nm=n.get('name',''); p=J['nodes'][parent[i]].get('name','')
    if p.startswith(('FL_','FR_','RL_','RR_')): g=p[:2]; lab=re.sub(r' \(\d+\)$','',nm)
    else:
        g=body_group(nm,n); lab=re.sub(r' \(\d+\)$','',nm)
        m=re.fullmatch(r'I(\d+)',nm)
        if m: lab=LAY[int(m.group(1))]['n']
    if g is None: print('UNGROUPED',nm); g='other'
    out[i]=[g,lab]
json.dump(out,open(X+'/site/parts.json','w'),separators=(',',':'))
import collections; print(collections.Counter(v[0] for v in out.values()))
