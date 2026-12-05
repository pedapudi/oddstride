"""Add service identifiers and pin maps to the nine GH8 footprints in the generated project."""
import csv
from pathlib import Path
import pcbnew as k

root = Path(__file__).resolve().parents[2]
project = root / 'tools/out/logic/logic.kicad_pcb'
board = k.LoadBoard(str(project))
pins = {(r['ref'], r['pad']): r for r in csv.DictReader((root/'logic/netlist.csv').open())}
ratings = {r['ref']: r for r in csv.DictReader((root/'logic/switch_ratings.csv').open())}
ports = {f.GetReference(): f for f in board.GetFootprints() if f.GetReference().startswith('J_EXP_')}
if set(ports) != {f'J_EXP_{p}_{n}' for p in 'AB' for n in range(1,5)} | {'J_EXP_SUP'}:
    raise ValueError('Expected all nine expansion ports')
short = {'D7_RX_PEER_TX':'D7/RX', 'D6_TX_PEER_RX':'D6/TX'}

def label(fp, layer, value, x, y, size):
    if any(isinstance(i,k.PCB_TEXT) and i.GetLayer()==layer and i.GetText()==value for i in fp.GraphicalItems()):
        return
    item = k.PCB_TEXT(fp)
    item.SetText(value)
    item.SetLayer(layer)
    item.SetMirrored(layer==k.B_SilkS)
    item.SetTextSize(k.VECTOR2I(k.FromMM(size), k.FromMM(size)))
    item.SetTextThickness(k.FromMM(.15 if size < 1.5 else .23))
    item.SetFPRelativePosition(k.VECTOR2I(k.FromMM(x), k.FromMM(y)))
    item.SetTextAngleDegrees(fp.GetOrientationDegrees())
    fp.Add(item)

for ref, fp in ports.items():
    name = ref.removeprefix('J_EXP_').replace('_','')
    label(fp,k.F_SilkS,name,0,-4.35,1.5)
    label(fp,k.F_SilkS,'1',-4.375,3.65,.85)
    for pair in range(4):
        names = []
        for n in (2*pair+1,2*pair+2):
            row = pins[ref,str(n)]
            if n==7 and float(ratings[ref]['five_volt_load_a'])>0:
                value = ('NC/0mA' if not row['net'] else
                         f"5V/{float(ratings[ref]['five_volt_load_a'])*1000:.0f}mA")
            else:
                value = short.get(row['pin_name'], row['pin_name'])
            names.append(f'{n} {value}')
        label(fp,k.B_SilkS,'   '.join(names),0,(pair-1.5)*1.28,.82)

k.SaveBoard(str(project),board)
saved=k.LoadBoard(str(project))
for fp in saved.GetFootprints():
    if fp.GetReference() in ports:
        service_text=[i for i in fp.GraphicalItems() if isinstance(i,k.PCB_TEXT)]
        if sum(i.GetLayer()==k.B_SilkS and i.IsMirrored() for i in service_text)!=4:
            raise ValueError(f'Incomplete back-side pin legend at {fp.GetReference()}')
print(f'{len(ports)} top identifiers and pin-1 numerals, {len(ports)*8} pin names on back silk')
