"""Rebuild the D81 board using the verified USB-C and branch copper as a seed."""
import csv
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
TOOLS = ROOT_DIR / 'tools'
OUTPUT = TOOLS / 'out/pdn2'
WORKDIR = OUTPUT / 'work'
WORKDIR.mkdir(exist_ok=True)
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
sys.dont_write_bytecode = True
sys.path.insert(0, str(TOOLS))
# The shared tools place transient state beside their own scripts by default.
# Redirect transient state to this board's output folder.
spec = importlib.util.spec_from_file_location('common', TOOLS / 'common.py')
common = importlib.util.module_from_spec(spec)
sys.modules['common'] = common
body = spec.loader.get_source('common')
body = body.replace("ROOT / '.work'", f"Path({str(WORKDIR)!r})")
body = body.replace("ROOT/'.cache'", "WORK/'cache'")
exec(compile(body, str(TOOLS / 'common.py'), 'exec'), common.__dict__)

import gen
from common import LAYERS, LAYER_NAMES, electrical_pad, fill, hashfile, mm, nm, pcb, vec

GROUND = {'PWR_GND': 'GND', 'LOGIC_GND': 'GND'}
RENAME_NET = {
    **GROUND, 'PDN_ISO_3V3_IN': '+3V3_TELEM',
    **{f'{prefix}I2C_{signal}':f'PDN_I2C_{signal}' for prefix in ('PDN_ISO_', 'PDN_ISOB_')
       for signal in ('SCL', 'SDA')},
}
RENAME_REF = {'C_ISO12_IN':'C_BUCK_IN', 'TP_LOGIC_GND':'TP_GND',
              **{f'C_ISO12_OUT_{k}':f'C_12V_{k}' for k in ('1','2','B','C','D')}}

def refill(board):
    # pcbnew's standalone loader does not load KiCad's custom rule file.
    # Apply its outer VBAT clearance to zone filling before CLI DRC evaluates it.
    design = board.GetDesignSettings()
    # Standalone pcbnew starts with editor defaults. Mirror the committed
    # fabrication minima for the fill operation, without changing the project.
    design.m_HoleClearance = nm(.30)
    design.m_CopperEdgeClearance = nm(.30)
    design.m_MinClearance = nm(.16)
    design.m_TrackMinWidth = nm(.16)
    design.m_ViasMinSize = nm(.60)
    design.m_ViasMinAnnularWidth = nm(.15)
    settings = design.m_NetSettings
    battery = pcb.NETCLASS('VBAT fill')
    battery.SetClearance(nm(.61))
    settings.SetNetclass('VBAT fill', battery)
    settings.SetNetclassPatternAssignment('VBAT_AUX', 'VBAT fill')
    settings.ClearAllCaches()
    board.SynchronizeNetsAndNetClasses(True)
    # Via placement is explicit in a power board. KiCad must not infer a
    # different net from the geometry where zones and small signal pads meet.
    for item in board.GetTracks():
        if item.Type()==pcb.PCB_VIA_T:
            item.SetIsFree(True)
    fill(board)

def rectangle(board, net, layer, bounds, priority=10, clearance=.20):
    gen.add_zone(board, net, LAYERS[LAYER_NAMES.index(layer)],
                 bounds, {'width':.20, 'clearance':clearance}, f'{net} {layer}')
    zone = list(board.Zones())[-1]
    used = {z.GetAssignedPriority() for z in board.Zones() if z != zone and z.GetLayer()==zone.GetLayer()
            and z.GetBoundingBox().Intersects(zone.GetBoundingBox())}
    while priority in used:
        priority += 1
    zone.SetAssignedPriority(priority)
    return zone

def add_trace(board, net, layer, width, *points):
    for a, b in zip(points, points[1:]):
        track = pcb.PCB_TRACK(board)
        track.SetStart(vec(*a))
        track.SetEnd(vec(*b))
        track.SetWidth(nm(width))
        track.SetLayer(layer)
        track.SetNet(board.FindNet(net))
        board.Add(track)

def add_vias(board, net, points, diameter=.8, drill=.4):
    for point in points:
        via = pcb.PCB_VIA(board)
        via.SetPosition(vec(*point))
        via.SetWidth(nm(diameter))
        via.SetDrill(nm(drill))
        via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        via.SetNet(board.FindNet(net))
        board.Add(via)

def build():
    c = common.Contract(ROOT_DIR/'pdn2')
    root, metadata = gen.schematic(c)
    board = pcb.LoadBoard(str(OUTPUT/'superseded/isolated.kicad_pcb'))
    for net in c.nets:
        if not board.FindNet(net):
            board.Add(pcb.NETINFO_ITEM(board, net))
    positions = {r['ref']:(float(r['x']),float(r['y']),float(r['rotation']))
                 for r in common.rows(OUTPUT/'positions.csv')}
    previous = {}
    for fp in list(board.GetFootprints()):
        ref = RENAME_REF.get(fp.GetReference(), fp.GetReference())
        if ref in c.byref:
            previous[ref] = fp
        else:
            board.RemoveNative(fp)
    for ref, part in c.byref.items():
        fp = previous.get(ref)
        if not fp:
            fp = c.footprint(part)
            board.Add(fp)
        x, y, angle = positions[ref]
        if ref not in previous or fp.GetReference()!=ref:
            fp.SetReference(ref)
        if fp.GetValue()!=part['value']:
            fp.SetValue(part['value'])
        if fp.GetPosition()!=vec(x,y):
            fp.SetPosition(vec(x,y))
        if fp.GetOrientationDegrees()%360!=angle%360:
            fp.SetOrientationDegrees(angle)
        fp.SetPath(pcb.KIID_PATH('/'+root+'/'+metadata[ref]['sheet']+'/'+metadata[ref]['uuid']))
        attrs = fp.GetAttributes()
        if part['populate']=='0':
            attrs |= pcb.FP_DNP
        else:
            attrs &= ~pcb.FP_DNP
        fp.SetAttributes(attrs)
        for pad in fp.Pads():
            row = c.pins[ref,pad.GetNumber()]
            pad.SetPinFunction(row['pin_name'])
            pad.SetPinType('passive' if row['net'] else 'no_connect')
            if electrical_pad(pad) and row['net']:
                pad.SetNet(board.FindNet(row['net']))
            elif electrical_pad(pad) and ref not in previous:
                net = c.nc_names[ref,pad.GetNumber()]
                if not board.FindNet(net):
                    board.Add(pcb.NETINFO_ITEM(board,net))
                pad.SetNet(board.FindNet(net))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
    for item in list(board.GetTracks()):
        net = item.GetNetname()
        xs = [mm(item.GetStart().x), mm(item.GetEnd().x)]
        if (net in ('ISO_VINN','AUX_EN','+5V_LINK','PDN_PRI_I2C_SDA','PDN_PRI_I2C_SCL')
                or net == 'PWR_GND' and min(xs)>8 and max(xs)<35 and mm(item.GetStart().y)>48
                or net in ('PDN_ISO_3V3_IN','PDN_ISO_I2C_SCL','PDN_ISO_I2C_SDA','PDN_ISOB_I2C_SCL','PDN_ISOB_I2C_SDA') and min(xs)<49
                or net == '+12V_SUP' and (min(xs)<38 or (item.Type()==pcb.PCB_VIA_T and 94.5<xs[0]<106.5 and 51<mm(item.GetStart().y)<58.2))
                or net == 'VBAT_AUX' and max(xs)>30
                or net=='GND' and item.Type()==pcb.PCB_VIA_T and (xs[0], mm(item.GetStart().y))==(97.7,58.25)):
            board.RemoveNative(item)
        elif net in RENAME_NET:
            item.SetNet(board.FindNet(RENAME_NET[net]))
    for zone in list(board.Zones()):
        net = zone.GetNetname()
        if 'Isolation' in zone.GetZoneName() or net in ('ISO_VINN','VBAT_AUX',*GROUND):
            board.RemoveNative(zone)
    for layer in (0, 1, 4, 5):
        clearance = .61 if layer in (0,5) else .41
        rectangle(board, 'GND', LAYER_NAMES[layer], (.5,.5,53,75.5), 1, clearance)
        rectangle(board, 'GND', LAYER_NAMES[layer], (52,.5,141.5,75.5), 0)
    for f in (c.src/'lib.pretty').glob('*.kicad_mod'):
        (c.out/'lib.pretty'/f.name).write_bytes(f.read_bytes())
    used = {p['footprint'].split(':',1)[0] for p in c.parts}
    table = '(fp_lib_table\n'
    for name in sorted(used):
        uri = '${KIPRJMOD}/lib.pretty' if name=='board' else f'/usr/share/kicad/footprints/{name}.pretty'
        table += f'(lib (name "{name}") (type "KiCad") (uri "{uri}") (options "") (descr ""))\n'
    (c.out/'fp-lib-table').write_text(table+')\n')
    power_copper(board)
    pcb.SaveBoard(str(c.pcb), board)
    refill(board)
    pcb.SaveBoard(str(c.pcb), board)
    common.dump(c.manifest, dict(inputs=c.input_hashes(), parts=len(c.parts), nets=len(c.nets),
             pins=len(c.pins), cli_version=common.run(['kicad-cli','version']).strip(),
             board_sha256=hashfile(c.pcb)))
    print(f'{len(c.parts)} parts, {len(c.nets)} nets. Schematic export verified.')

def power_copper(board):
    top = pcb.F_Cu
    # The battery enters through five connector pins. The back and inner fills
    # carry current across the ceramic bank without interrupting the top ground
    # apron between the ceramic returns and the low-side shunt.
    for layer in ('F.Cu','B.Cu','In3.Cu'):
        margin = .61 if layer in ('F.Cu','B.Cu') else .41
        rectangle(board,'VBAT_AUX',layer,(4.0,30.0,28.0,58.8),32,margin)
        rectangle(board,'VBAT_AUX',layer,(21.5,37.0,52.0,46.0),32,margin)
        rectangle(board,'VBAT_AUX',layer,(27.0,23.0,37.0,42.0),32,margin)
        rectangle(board,'VBAT_AUX',layer,(27.0,43.0,35.0,49.3),32,margin)
    for layer in ('B.Cu','In3.Cu'):
        rectangle(board,'VBAT_AUX',layer,(42.0,42.6,51.6,57.0),32,.61)
    rectangle(board,'VBAT_AUX','F.Cu',(44.0,49.4,51.4,56.8),35,.61)
    add_vias(board,'VBAT_AUX',[(x,y) for x in (47.3,48.7,50.1) for y in (51.2,52.6,54.0)])
    add_vias(board,'VBAT_AUX',[(x,y) for x in (41.7,45.2,49.2) for y in (40.025,45.125)])
    add_vias(board,'GND',[(x,y) for x in (41.2,45.2,49.2) for y in (42.975,48.075)])
    add_vias(board,'GND',[(51.0,66.1),(52.4,66.1),(53.6,66.1),(51.0,67.6),(52.4,67.6),(53.6,67.6),
                          (35.65,55.85),(36.35,55.85),(35.65,57.15),(36.35,57.15),(48.775,56.45)],.60,.30)
    rectangle(board,'BUCK_SW','F.Cu',(49.0,50.25,61.9,63.0),25,.61)
    # Wide local source pour to the low-side current-sense shunt.
    rectangle(board,'BUCK_LS_SOURCE','F.Cu',(44.0,57.65,47.8,68.4),27)
    # Raw output and protected output join only through the pass switch and shunt.
    for layer in ('F.Cu','B.Cu','In3.Cu'):
        rectangle(board,'BUCK_RAW',layer,(69.5,47.0,100.75,57.8),30)
        rectangle(board,'BUCK_RAW',layer,(56.2,57.8,85.4,71.0),30)
        rectangle(board,'BUCK_RAW',layer,(69.5,56.0,85.4,60.5),30)
    for layer in ('B.Cu','In2.Cu'):
        rectangle(board,'BUCK_RAW',layer,(29.0,11.0,33.5,27.0),24)
        rectangle(board,'BUCK_RAW',layer,(30.0,15.0,40.0,33.0),24)
        rectangle(board,'BUCK_RAW',layer,(35.0,22.0,43.0,74.0),24)
        rectangle(board,'BUCK_RAW',layer,(35.0,70.0,61.0,74.0),24)
        rectangle(board,'BUCK_RAW',layer,(56.8,67.0,68.0,74.0),24)
    add_vias(board,'BUCK_RAW',[(x,y) for x in (72,73.4,74.8,76.2) for y in (48.6,50.0,51.4,52.8)])
    add_vias(board,'BUCK_RAW',[(x,y) for x in (97.6,98.9,100.15) for y in (54.8,55.95,57.1)])
    rectangle(board,'OVP_SENSE','F.Cu',(101.9,53.8,107.2,57.8),34)
    rectangle(board,'+12V_SUP','F.Cu',(109.6,52.7,115.0,59.0),34)
    add_vias(board,'+12V_SUP',[(x,y) for x in (109.35,110.75,112.7,114.0) for y in (54.8,56.15,57.5) if (x,y)!=(109.35,57.5)])
    # The sense lands remain exposed to fine Kelvin escapes on the top.
    add_trace(board,'LINK_LOOP',top,.30,(14.44,11.3),(19.94,11.3))

if __name__ == '__main__':
    build()
