#!/usr/bin/env python3
"""Focused fixtures for 0.4 mm fanout, pair tuning and automatic placement."""
import shutil
from common import *

# Same routing load with a second fine-pitch QFN footprint.
src=ROOT/'fixtures/small';dest=ROOT/'fixtures/pitch04'
shutil.copytree(src,output(dest/'x').parent,dirs_exist_ok=True)
p=dest/'parts.csv';text=p.read_text().replace('QFN-32-1EP_5x5mm_P0.5mm_EP3.1x3.1mm','QFN-32-1EP_4x4mm_P0.4mm_EP2.65x2.65mm');p.write_text(text)
config=json.loads((dest/'board.json').read_text());config['thermal_vias']=True;dump(dest/'board.json',config)

# A centerline must turn 90 degrees around a copper keepout; the shorter lane needs tuning.
dest=output(ROOT/'fixtures/pairturn/x').parent
shutil.copytree(src/'lib.pretty',dest/'lib.pretty',dirs_exist_ok=True)
write_csv(dest/'parts.csv',HEADERS['parts'].split(','),[
    [r,'pair','','','board:Pair','USB','0','none',''] for r in ['J1','J2']])
write_csv(dest/'netlist.csv',HEADERS['netlist'].split(','),[[r,str(i),pin,net] for r in ['J1','J2'] for i,pin,net in [(1,'D+','USB_P'),(2,'D-','USB_N')]])
write_csv(dest/'subsystems.csv',HEADERS['subsystems'].split(','),[['USB','Differential turn','C','','']])
write_csv(dest/'netclasses.csv',HEADERS['netclasses'].split(','),[['USB','*',0,.16,.16,.3,.6,'track','','90','']])
write_csv(dest/'positions.csv',['ref','x','y','rotation','side'],[['J1',7,20,0,'top'],['J2',30,5,90,'top']])
dump(dest/'board.json',dict(size_mm=[40,30],zones=[],keepouts=[dict(rect_mm=[10,1,28,19],layers=['F.Cu'])],pairs=[dict(name='USB',nets=['USB_P','USB_N'],gap_mm=.34,tolerance_mm=.02)]))
(dest/'placement_notes.md').write_text('# Pair fixture\n\nThe keepout forces a turn. Match copper lengths within 0.02 mm.\n')
(dest/'CHANGES.md').write_text('# Fixture\n\nSynthetic differential-pair tuning test.\n')

# A small populated resistor network checks BOM grouping, bottom placement and rotation offsets.
dest=output(ROOT/'fixtures/automatic/x').parent
write_csv(dest/'parts.csv',HEADERS['parts'].split(','),[
    [r,'10k','0603WAF1002T5E','C25804','Resistor_SMD:R_0603_1608Metric','LOCAL','1','Basic',''] for r in ['R1','R2','R3','R4']])
write_csv(dest/'netlist.csv',HEADERS['netlist'].split(','),[[r,str(pad),f'P{pad}',f'N{(i+pad-1)%4}'] for i,r in enumerate(['R1','R2','R3','R4']) for pad in [1,2]])
write_csv(dest/'subsystems.csv',HEADERS['subsystems'].split(','),[['LOCAL','Resistor network','C','','']])
write_csv(dest/'netclasses.csv',HEADERS['netclasses'].split(','),[['Signal','*',0,.16,.16,.3,.6,'track','','','']])
dump(dest/'board.json',dict(size_mm=[25,20],zones=[]))
(dest/'placement_notes.md').write_text('# Placement\n\nKeep this resistor network together.\n')
(dest/'CHANGES.md').write_text('# Fixture\n\nSynthetic automatic placement and assembly export test.\n')
# A zero offset is explicit and still requires physical assembly preview for a production board.
write_csv(dest/'rotation_offsets.csv',['key','offset_deg','verified','evidence'],[['0603WAF1002T5E',90,1,'Synthetic rotation transform test; not a production offset']])

# Intentional unconnected pads must remain explicit no-connects in the schematic.
dest=output(ROOT/'fixtures/nc/x').parent
write_csv(dest/'parts.csv',HEADERS['parts'].split(','),[
    [r,'10k','','','Resistor_SMD:R_0603_1608Metric','LOCAL','0','none',''] for r in ['R1','R2']])
write_csv(dest/'netlist.csv',HEADERS['netlist'].split(','),[[r,str(pad),f'P{pad}','SIGNAL' if pad==1 else ''] for r in ['R1','R2'] for pad in [1,2]])
write_csv(dest/'subsystems.csv',HEADERS['subsystems'].split(','),[['LOCAL','Intentional no-connects','C','','']])
write_csv(dest/'netclasses.csv',HEADERS['netclasses'].split(','),[['Signal','*',0,.16,.16,.3,.6,'track','','','']])
dump(dest/'board.json',dict(size_mm=[20,15],zones=[]))
(dest/'placement_notes.md').write_text('# Placement\n\nPlace the resistors together. Pin 2 on each is intentionally unconnected.\n')
(dest/'CHANGES.md').write_text('# Fixture\n\nSynthetic no-connect export check.\n')
# One pad number occurs twice on the physical footprint; both instances remain isolated.
lib=dest/'lib.pretty';lib.mkdir(exist_ok=True)
(lib/'DuplicateNC.kicad_mod').write_text('''(footprint "DuplicateNC" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)
 (fp_rect (start -1.3 -1.2) (end 1.3 1.2) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
 (pad "1" smd circle (at -0.8 0) (size 0.6 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))
 (pad "2" smd circle (at 0.8 -0.7) (size 0.6 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))
 (pad "2" smd circle (at 0.8 0.7) (size 0.6 0.6) (layers "F.Cu" "F.Paste" "F.Mask")))''')
p=dest/'parts.csv';p.write_text(p.read_text().replace('R2,10k,,,Resistor_SMD:R_0603_1608Metric','R2,10k,,,board:DuplicateNC'))
