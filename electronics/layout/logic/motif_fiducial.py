"""Re-place a logic fiducial with layout/pdn/add_fiducials.py's own rule.

  python motif_fiducial.py <board.kicad_pcb> [n]      (edits in place; n = 2 by default)

Fiducial 2's old mark at (94.1, 9.55) sat under limb 1's recovery contacts after the motif reroute; fiducial 1's at
(27.65, 14.2) sits under the J_ORIN_12V XT30 body after D103. A mark that a part now covers is removed (its copper and
mask discs and its clearance area) and goes to the free point nearest the same target add_fiducials.py uses.
"""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
src = (HERE.parent/'pdn/add_fiducials.py').read_text().rsplit('\nmain()', 1)[0]
ns = {'__file__': str(HERE.parent/'pdn/add_fiducials.py')}
exec(compile(src, 'add_fiducials.py', 'exec'), ns)
pcb = ns['pcb']; mm = pcb.ToMM

def main(path, n=2):
    b = pcb.LoadBoard(path)
    name = f'Fiducial {n} clearance'
    rule = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == name]
    if rule:
        bb = rule[0].GetBoundingBox(); cx, cy = mm(bb.GetCenter().x), mm(bb.GetCenter().y)
        covered = any(f.GetCourtyard(pcb.F_CrtYd).Collide(pcb.VECTOR2I(bb.GetCenter()), pcb.FromMM(ns['R_KEEP']))
                      for f in b.GetFootprints() if f.GetCourtyard(pcb.F_CrtYd).OutlineCount())
        if not covered: print(f'fiducial {n} present and clear; nothing to do'); return
        for d in list(b.GetDrawings()):
            if d.GetLayer() in (pcb.F_Cu, pcb.F_Mask) and d.GetShape() == pcb.SHAPE_T_CIRCLE \
               and abs(mm(d.GetCenter().x) - cx) < .01 and abs(mm(d.GetCenter().y) - cy) < .01: b.Remove(d)
        b.Remove(rule[0]); print(f'fiducial {n} removed from', (round(cx, 2), round(cy, 2)))
        pcb.SaveBoard(path, b); os.execv(sys.executable, [sys.executable, __file__, path, str(n)])   # removed items leave stale SWIG handles and a second LoadBoard in one process fails: start again on the saved board
    (x, y), = ns['find'](b, ns['occupied'](b), 110, 112, [ns['TARGETS']['logic'][n - 1]])
    ns['add_mark'](b, x, y, n)
    print(f'fiducial {n} at', (x, y), 'refilled', ns['refill'](b, [(x, y)]))
    pcb.SaveBoard(path, b)

if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2)
