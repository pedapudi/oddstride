"""Mounting lands and removable-door interfaces for the two CAD studies."""
from model import *
def cyl(name,body,base,d,h,axis,op='cut'):
    return cmd('solid.cylinder',name=name,targets=[body],base=base,diameter=d,height=h,axis=axis,operation=op)
def door_mount(v):
    c=[]; b='Hull'
    for k,z in enumerate([32,-8]):
        # Inner throat fits the 8 mm gap between the two nominal 94 mm packs.
        face=(103,105)[k] if v==1 else (107,113)[k]
        c.append(box('Throat'+str(k),[-3.5,96.6,z-6.3],[3.5,101,z+6.3],'join',b))
        # Mill the integrated boss and wall square to the screw. The smooth
        # outer surface can be approached from +Y. Head lies below the flat.
        c.append(cyl('Land'+str(k),b,[0,100,z],12.8,face+1-100,'Y','join'))
        c.append(cyl('Face'+str(k),b,[0,face,z],13.1,26,'Y'))
        c.append(cyl('Head'+str(k),b,[0,face-3.4,z],6.5,19,'Y'))
        c.append(cyl('Clear'+str(k),b,[0,95,z],3.4,35,'Y'))
    return c
def service_mount(c):
    # The upper boss has an open -Z face for a through-heat-set brass insert.
    b='Hull'
    for i,x in enumerate([-51,51]):
        c.append(cyl('UpperInsertLand'+str(i),b,[x,-83,DECK-9],11,9,'Z','join'))
        c.append(cyl('M3InsertPilot'+str(i),b,[x,-83,DECK-8],4.0,10,'Z'))
        # A shoulder underneath the floor lets the panel drop down for service.
        # The lower tangent rises toward -Y. Its slope comes from the common
        # tangent between the keel corner and the board corner.
        ya=-61; zface=-57.8
        c.append(cyl('FloorPad'+str(i),b,[x,ya,zface],12,FLOOR-SHEET-zface,'Z','join'))
        c.append(cyl('FlatSeat'+str(i),b,[x,ya,-71],12,71+zface,'Z'))
        c.append(cyl('M3Clear'+str(i),b,[x,ya,-69],3.4,23,'Z'))
    return c
def spar_mount():
    b='ShearWeb'; c=[]
    # Open 1 mm relief to the two side-equipment bracket columns.
    for x0,x1 in [(-98,-87),(87,98)]:
        c.append(box('ColumnClear'+str(x0),[x0,-81,-50],[x1,-79,50],'cut',b))
    for i,x in enumerate([-69,69]):
        c.append(box('IntegralLoadLand'+str(i),[x-6,-81,FLOOR],[x+6,-68,DECK],'join',b))
        for j,z in enumerate([FLOOR-1,DECK-10]):
            c.append(cyl(f'M4Pilot{i}{j}',b,[x,-74,z],3.3,11,'Z'))
    return c
def source_with_params(name):
    shared=json.loads((ROOT/'params.json').read_text())
    return [cmd('parameters.add',name=k,expression=p) for k,p in shared.items() if not k.startswith('_')]+read(ROOT/('parts/'+name+'.json'))
def receiver():
    c=source_with_params('pack_receiver')
    for item in c:
        p=item['params']
        if p.get('name')=='rc_fin_hw':
            # 102 mm pitch, 94 mm case and 0.5 mm running clearance per side.
            p['expression']='(2*rc_c - 94 mm)/2 - 0.5 mm'
        if p.get('name') in ('InsDoorTop','InsDoorBot','InsFinTop'):
            p['diameter']='4 mm'
    return c
def deck_blank():
    c=source_with_params('deck')
    for q in c:
        if q['params'].get('center')==[0,85]:q['params']['diameter']=3.4
    return c
def plates(v):
    f=[box('DoorEdge',[-160,89.2,-55],[160,125,-43],'cut','Floor'),
       box('ServiceEdge',[-160,-125,-55],[160,-67.5 if v==1 else -80,-43],'cut','Floor')]
    dk=deck(v)
    if v==1:
        for i,x in enumerate([-51,51]):
            f.append(cyl('PanelM3Tap'+str(i),'Floor',[x,-61,-51],2.5,7,'Z'))
            dk.append(cyl('ServiceM3Clear'+str(i),'Deck',[x,-83,48],3.4,6,'Z'))
    else:
        for i,x in enumerate([-69,69]):
            f.append(cyl('SparM4Clear'+str(i),'Floor',[x,-74,-51],4.5,7,'Z'))
            dk.append(cyl('SparM4Clear'+str(i),'Deck',[x,-74,48],4.5,6,'Z'))
    return f,dk
def refined(v,side):
    sign=1 if side=='door' else -1
    c=flank(v,sign)
    if v==1 and sign<0:
        for i in c:
            if i['params'].get('name')=='DeckReturn':
                i['params']['corner'][1]=-77
                i['params']['width']=77
        # Keep the board-bracket columns free at their two stations.
        for x in [-97,87.5]:
            c.append(box('UpperColumnClear'+str(x),[x,-80.5,39],[x+9.5,-75,51],'cut','Hull'))
        service_mount(c)
    if side=='door':c+=door_mount(v)
    return c
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    jobs=[('receiver7',receiver(),None)]
    for v in (1,2):
        f,d=plates(v)
        jobs += [(f'floor{v}',f,ROOT/'build/floor.sc'),(f'deck{v}',deck_blank()+d,None)]
        jobs += [(f'v{v}'+s,refined(v,s),D/f'v{v}master.sc') for s in ('door','service')]
    jobs += [('chord',chord()+spar_mount(),None)]
    def part(t):
        try:build(*t);print(t[0],flush=True)
        except Exception as e:print(e,flush=True);return False
        return True
    with ThreadPoolExecutor(max_workers=3) as pool:sys.exit(0 if all(list(pool.map(part,jobs))) else 1)
