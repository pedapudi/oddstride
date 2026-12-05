"""Apply the reviewed circuit to the released logic-board copper."""
from collections import defaultdict
import argparse
import csv
import json
import shutil
import time

from common import Contract, ROOT, mm, nm, pcb, vec
from finish_copper import Map, piece
from gen import schematic
from patch_dec05 import lookup_net, pinmap, point_cells
from route_cuts import E, OUT, R, F, IN2, IN3, B, LAYERS, engine, position, segment, shield_for, save
from route_logic import new_via, search, via_ok
from route_once import trace
from shapely.geometry import LineString

HOME = E / 'layout/logic/neon-review'
BASE = E / 'layout/logic/ref/pre-neon-review/project'
GEN = ROOT / '.work/logic-neon'
BOARD = HOME / 'logic.kicad_pcb'
GND = 'LOGIC_GND'
SIGNALS = (1<<F)|(1<<IN2)|(1<<IN3)|(1<<B)

# Cut each signal at the accessible top-layer segment nearest its resistor.
# The second endpoint belongs to the transceiver side.
RX_CUTS = {
    1: ((81.15,18.2),(85.65,18.2)),
    2: ((81.6,42.45),(84.95,42.45)),
    3: ((80.85,64.5),(84.55,60.8)),
    4: ((55.05,53.85),(63.8,62.6)),
}

def key(xy):
    return tuple(round(v,3) for v in xy)

def update_rx(b):
    for i, ends in RX_CUTS.items():
        mcu = f'CAN{i}_MCU_RXD'
        phy = lookup_net(b,f'CAN{i}_PHY_RXD')
        tracks = [t for t in b.GetTracks() if t.GetNetname()==mcu]
        edges = defaultdict(list)
        inserted = None
        for t in tracks:
            if t.Type()==pcb.PCB_VIA_T:
                continue
            a, z = map(key,segment(t))
            if {a,z}==set(ends):
                inserted=t
            else:
                edges[a].append((z,t)); edges[z].append((a,t))
        if inserted is None:
            raise ValueError(f'Missing CAN{i} splice')
        b.RemoveNative(inserted)
        seen = set()
        pending = [ends[1]]
        while pending:
            node=pending.pop()
            if node in seen:
                continue
            seen.add(node)
            for dest,t in edges[node]:
                t.SetNet(phy)
                pending.append(dest)
        for t in tracks:
            if t.Type()==pcb.PCB_VIA_T and key(position(t)) in seen:
                t.SetNet(phy)

def prepare(c):
    GEN.mkdir(parents=True,exist_ok=True)
    out=c.out
    c.out=GEN
    root, paths=schematic(c)
    c.out=out
    b=pcb.LoadBoard(str(BASE/'logic.kicad_pcb'))
    coords={r['ref']:r for r in csv.DictReader((c.src/'positions.csv').open())}
    fps={f.GetReference():f for f in b.GetFootprints()}
    for ref, part in c.byref.items():
        fp=fps.get(ref)
        if fp is None:
            fp=c.footprint(part)
            b.Add(fp)
            place=coords[ref]
            fp.SetPosition(vec(float(place['x']),float(place['y'])))
            fp.SetOrientationDegrees(float(place['rotation']))
            fp.Reference().SetVisible(False)
            fp.Value().SetVisible(False)
        if ref.startswith('U_XIAO_'):
            fp.SetAttributes(fp.GetAttributes()|pcb.FP_EXCLUDE_FROM_BOM|pcb.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetValue(part['value'])
        path=paths[ref]
        fp.SetPath(pcb.KIID_PATH(f"/{root}/{path['sheet']}/{path['uuid']}"))
        for pad in fp.Pads():
            row=c.pins[ref,pad.GetNumber()]
            if row['net'] and row['net']!=pad.GetNetname():
                pad.SetNet(lookup_net(b,row['net']))
                pad.SetPinType('passive')
                pad.SetPinFunction(row['pin_name'])
    update_rx(b)
    for name in ('logic.kicad_pro','logic.kicad_dru','fp-lib-table'):
        shutil.copy2(BASE/name,HOME/name)
    shutil.copytree(c.src/'lib.pretty',HOME/'lib.pretty',dirs_exist_ok=True)
    for file in GEN.iterdir():
        if file.suffix=='.kicad_sch' or file.name in ('schematic.net','nc-map.json','schematic-check.json'):
            shutil.copy2(file,HOME/file.name)
    save(b,BOARD)
    print('Prepared',len(c.parts),'components and',len(c.nets),'nets.')

def signal(c,b,en,pad,to,mask,added):
    n=pad.GetNetname()
    s=en.seeds(pad,mask)
    path,why=search(en,pad.GetNetCode(),c.classes[n],s,to,mask,
                    deadline=time.monotonic()+10,paddings=(1.7,3))
    if not path:
        return why
    R.lay(b,en,n,c.classes[n],path,added)
    return None

def expansion_anchor(c,b):
    # The D6 through vias already join In3. Transfer the connecting segment
    # there and jog around the grounded mounting tab's new through barrel.
    replacements=[
        ('SUP_D6_GPIO',F,((52.9,75.6),(52.9,69.8)),IN3,
         [(52.9,69.8),(52.9,71.9),(53.35,72.35),(53.35,74.45),(52.9,74.9),(52.9,75.6)]),
        ('ORIN_REARM',IN2,((49.,76.9),(54.,71.9)),IN2,
         [(49.,76.9),(51.5,74.4),(51.5,73.8),(53.4,71.9),(54.,71.9)]),
    ]
    for n,old_layer,old,_,_ in replacements:
        line=next(t for t in b.GetTracks()
                  if t.GetNetname()==n and t.GetLayer()==LAYERS[old_layer] and segment(t)==old)
        b.RemoveNative(line)
    en=engine(c,b,shield_for(b).buffer(.37))
    added=[]
    at=(52.7,73.45)
    assert via_ok(en,b.FindNet(GND).GetNetCode(),c.classes[GND],*at)
    new_via(b,en,GND,c.classes[GND],*at,added)
    trace(b,en,GND,.30,F,(51.725,73.4),at,added)
    for name,_,_,layer,points in replacements:
        for a,z in zip(points,points[1:]):
            assert en.clear(b.FindNet(name).GetNetCode(),layer,.16,.168,a,z)
            trace(b,en,name,.16,layer,a,z,added)
    en.close()

def route(c):
    b=pcb.LoadBoard(str(BOARD))
    expansion_anchor(c,b)
    p=pinmap(b); en=engine(c,b,shield_for(b).buffer(.37))
    added=[]; faults=[]
    for i, ends in RX_CUTS.items():
        for j,xy in enumerate(ends,1):
            term=f'R_CAN_RX_SER_{i}.{j}'
            why=signal(c,b,en,p[term],point_cells([xy],F),1<<F,added)
            if why:
                why=signal(c,b,en,p[term],point_cells([xy],F),SIGNALS,added)
            if why: faults.append((term,why))
    en.close()
    save(b,BOARD)
    print('Local signal joins:',faults or 'complete')

def branches(c):
    b=pcb.LoadBoard(str(BOARD))
    copper=Map(b)
    for net in ('+12V_LOGIC', 'LIPO_UPS_VBAT_BUS', GND):
        n, missed=copper.route(net)
        print(net,n,'connections, open pads',missed,flush=True)
    save(b,BOARD)

def trim(c):
    b=pcb.LoadBoard(str(BOARD))
    drc=json.loads((HOME/'branch-drc.json').read_text())
    removed=json.loads((HOME/'trim-drc.json').read_text())
    reconnect={
        p['description'].split('[',1)[1].split(']',1)[0]
        for v in removed['unconnected_items'] for p in v['items']
        if '[' in p['description']
    }
    dangling={v['items'][0]['uuid'] for v in drc['violations']
              if v['type'] in ('track_dangling','via_dangling')}
    islands={v['items'][0]['uuid'] for v in drc['violations']
             if v['type']=='isolated_copper'}
    trimmed=0
    for track in list(b.GetTracks()):
        n=track.GetNetname()
        if track.m_Uuid.AsString() in dangling and n not in reconnect and c.classes[n]['method']=='track':
            b.RemoveNative(track)
            trimmed+=1
    for zone in b.Zones():
        if zone.m_Uuid.AsString() in islands:
            zone.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    save(b,BOARD)
    print(f'Removed {trimmed} dangling copper items and refilled {len(islands)} zones with isolated fill.')

def usb(c):
    b=pcb.LoadBoard(str(BOARD))
    net='USBC_15W_2_DN_CONN'
    replaced={
        ((8.645,54.25),(9.6467,54.25)),
        ((9.6467,53.25),(9.6467,54.25)),
    }
    for t in list(b.GetTracks()):
        ends=segment(t)
        if (t.GetNetname()==GND and (10.55,54.) in ends) or (t.GetNetname()==net and ends in replaced):
            b.RemoveNative(t)
    en=engine(c,b,shield_for(b).buffer(.37))
    added=[]
    # Advance the ESD ground via 0.45 mm toward the pad. The drill remains
    # outside the solderable pad and the shorter return clears the A7 branch.
    at=(11.,54.)
    new_via(b,en,GND,c.classes[GND],*at,added)
    trace(b,en,GND,.30,F,(11.8625,54.),at,added)
    # Delay the A7 branch alone. The B7 path already matches B6.
    points=[(8.645,54.25),(10.43,54.25),(10.43,53.62),
            (9.6467,53.62),(9.6467,53.25)]
    for a,z in zip(points,points[1:]):
        trace(b,en,net,.20,F,a,z,added)
    en.close()
    save(b,BOARD)

def bucks(c):
    b=pcb.LoadBoard(str(BOARD))
    en=engine(c,b,shield_for(b).buffer(.37))
    pads=pinmap(b)
    added=[]
    vin=pads['U_BUCK_5V_BANK2.2']
    net=vin.GetNetname()
    at=(18.65,81.675)
    barrel=dict(c.classes[net],drill=.4,via=.7)
    assert via_ok(en,vin.GetNetCode(),barrel,*at)
    if en.clear(vin.GetNetCode(),F,.35,.168,position(vin),at):
        # The short pad branch supplements the existing VIN pour.
        join=LineString([position(vin),at]).buffer(.175,quad_segs=6)
        piece(b,net,pcb.F_Cu,join,180)
    new_via(b,en,net,barrel,*at,added)
    # The second ground tap short carries 0.436 A here in the first model.
    # A 0.40 mm drill carries that current with the 25% sharing allowance.
    esd_return=next(t for t in b.GetTracks() if t.Type()==pcb.PCB_VIA_T
                    and t.GetNetname()==GND and position(t)==(10.55,36.))
    esd_return.SetDrill(nm(.4))
    esd_return.SetWidth(nm(.7))
    en.close()
    save(b,BOARD)

def publish(c):
    for file in HOME.iterdir():
        if file.suffix=='.kicad_sch' or file.name in ('schematic.net','nc-map.json','schematic-check.json'):
            shutil.copy2(file,OUT/file.name)
    shutil.copy2(BOARD,OUT/BOARD.name)
    shutil.copy2(c.src/'positions.csv',OUT/'positions.csv')
    shutil.copytree(c.src/'lib.pretty',OUT/'lib.pretty',dirs_exist_ok=True)
    manifest=json.loads(c.manifest.read_text())
    manifest.update(inputs=c.input_hashes(),parts=len(c.parts),nets=len(c.nets),pins=len(c.pins))
    c.manifest.write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('prepare','route','branches','usb','bucks','trim','publish'))
    globals()[parser.parse_args().stage](Contract(E/'logic'))
