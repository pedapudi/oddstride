"""Clear limb 1's label strip: R_INT_CANFD_TERM_1 moves beside limb 1's CAN-FD contacts (run from electronics/).

  python cell_strip.py <board.kicad_pcb>      (edits in place)

The cell labels (LIMB n, A, B) sit in the 4 mm strip between each limb's A and B plugs, the one place in the cell
outside every courtyard (verify.py D40: a label crosses no courtyard). Only row 1 had a part there, the far-end
terminator of the internal CAN-FD bus. It belongs at that end of the bus, so it goes to the nearest free place
beside POGO_XIAO1_CANH/CANL; the top-layer copper that met its old pads goes, and motif_finish.py unstub and
signal join it again.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import pcb, LAYERS, pad_shape
import free_spot as fs
from shapely.geometry import Point, LineString

REF = 'R_INT_CANFD_TERM_1'

def main(path):
    b = pcb.LoadBoard(path); mm = pcb.ToMM
    a, c = (b.FindFootprintByReference(r).GetPosition() for r in ('POGO_XIAO1_CANH', 'POGO_XIAO1_CANL'))
    near = ((mm(a.x) + mm(c.x))/2, (mm(a.y) + mm(c.y))/2)
    f = b.FindFootprintByReference(REF)
    old = [(q.GetNetname(), pad_shape(q, pcb.F_Cu)) for q in f.Pads()]
    spot = fs.find(b, REF, near, reach=10); print(REF, 'to', spot)
    fs.move(b, REF, spot)
    gone = 0
    for t in list(b.GetTracks()):
        if t.Type() == pcb.PCB_VIA_T or t.GetLayer() != pcb.F_Cu: continue
        s, e = t.GetStart(), t.GetEnd()
        g = LineString([(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth())/2)
        if any(t.GetNetname() == n and g.intersects(p) for n, p in old): b.RemoveNative(t); gone += 1
    print('tracks lifted', gone)
    b.BuildConnectivity(); pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b)

if __name__ == '__main__':
    main(sys.argv[1])
