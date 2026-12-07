"""Re-place fiducial 2 after the motif reroute with layout/pdn/add_fiducials.py's own rule.

  python motif_fiducial.py <board.kicad_pcb>      (edits in place)

The old mark at (94.1, 9.55) now sits under limb 1's recovery contacts. The mark goes to the free point
nearest the same north-east target that add_fiducials.py uses for the logic board.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
src = (HERE.parent/'pdn/add_fiducials.py').read_text().rsplit('\nmain()', 1)[0]
ns = {'__file__': str(HERE.parent/'pdn/add_fiducials.py')}
exec(compile(src, 'add_fiducials.py', 'exec'), ns)
pcb = ns['pcb']

def main(path):
    b = pcb.LoadBoard(path)
    if any(z.GetIsRuleArea() and z.GetZoneName() == 'Fiducial 2 clearance' for z in b.Zones()):
        print('fiducial 2 present; nothing to do'); return
    (x, y), = ns['find'](b, ns['occupied'](b), 110, 112, [ns['TARGETS']['logic'][1]])
    ns['add_mark'](b, x, y, 2)
    print('fiducial 2 at', (x, y), 'refilled', ns['refill'](b, [(x, y)]))
    pcb.SaveBoard(path, b)

if __name__ == '__main__':
    main(sys.argv[1])
