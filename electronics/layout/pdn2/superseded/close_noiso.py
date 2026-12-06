"""Close the power transitions and the fine-pitch escapes that need explicit geometry."""
import csv
from pathlib import Path

from build_noiso import OUTPUT, ROOT_DIR, add_trace, add_vias, mm, pcb, refill, vec

PCB_PATH = OUTPUT/'pdn2.kicad_pcb'

def track_point(item):
    return mm(item.GetStart().x), mm(item.GetStart().y)

def main():
    board = pcb.LoadBoard(str(PCB_PATH))
    for track in list(board.GetTracks()):
        net = track.GetNetname()
        x,y = track_point(track)
        if (net in {'OVP_UV','OVP_OV','OVP_GATE','OVP_SENSE','BUCK_RT','BUCK_BST','BUCK_EN','BUCK_FB'}
                or net=='GND' and ((x,y)==(97.7,58.25) or (33.0<=x<=34.4 and 56.85<=y<=57.15))
                or net=='+12V_SUP' and track.Type()==pcb.PCB_VIA_T and (88<x<97 and 54<y<57)):
            board.RemoveNative(track)
    moves = {'R_OVP_UV_T':(93.15,47.7,90),'R_OVP_OV_T':(93.15,50.85,90),
             'R_OVP_OV_B':(93.1,54.8,270),'R_OVP_SLEW':(103.45,48.45,0),
             'R_OVP_UV_B':(93.05,45.0,0),'C_OVP_IN':(96.15,51.9,0),'C_OVP_SLEW':(106.8,48.45,0)}
    for ref, point in moves.items():
        fp = board.FindFootprintByReference(ref)
        fp.SetPosition(vec(*point[:2]))
        fp.SetOrientationDegrees(point[2])
    for path in (OUTPUT/'positions.csv', ROOT_DIR/'layout/pdn2/positions.csv'):
        with path.open() as stream:
            rows = list(csv.reader(stream))
        for row in rows:
            if row[0] in moves:
                row[1:4] = moves[row[0]]
        with path.open('w',newline='') as stream:
            csv.writer(stream).writerows(rows)
    def trace(net,layer,width,*points):
        add_trace(board,net,layer,width,*points)
    def top(net,*points,width=.20):
        trace(net,pcb.F_Cu,width,*points)
    def via(net,*points):
        add_vias(board,net,points,.60,.30)
    for net, points in {
        'OVP_GATE':[(100.0125,47.5),(100.80,47.5),(101.55,46.75)],
        'OVP_SENSE':[(100.0125,48.0),(101.55,48.0)],
        '+12V_SUP':[(100.0125,48.5),(101.05,48.5),(101.8,49.25)],
        'AUX_EN':[(100.0125,49.5),(100.58,49.5),(101.48,50.40)],
    }.items():
        top(net,*points,width=.24 if net=='+12V_SUP' else .18 if net!='AUX_EN' else .20)
        via(net,points[-1])
    top('BUCK_EN',(31.325,54.4),(31.95,53.775),(33.625,53.775),
        (34.35,54.5))
    top('BUCK_EN',(29.675,52.5),(30.95,53.775),(31.95,53.775))
    top('BUCK_RT',(34.35,55),(33.7,55),width=.17)
    via('BUCK_RT',(33.7,55))
    top('BUCK_SS',(34.35,55.5),(33.65,55.5),(33.6,55.45),(32.66,55.45),width=.17)
    via('BUCK_SS',(32.66,55.45))
    top('BUCK_COMP',(34.35,56),(33.6,56),(33.4,56.06),width=.17)
    via('BUCK_COMP',(33.4,56.06))
    top('BUCK_FB',(34.35,56.5),(33.99,56.5),(33.75,56.74),(32.5,56.74),
        (32.5,58.8),(31.55,59.75),(30.175,59.75),width=.17)
    top('GND',(34.35,57),(35.3,57),width=.16)
    top('BUCK_HO',(37.65,55.5),(38.9,55.5),(38.95,55.55),width=.17)
    via('BUCK_HO',(38.95,55.55))
    top('BUCK_BST',(37.65,56),(38.12,56),(38.36,56.24),(40.53,56.24),
        (41.1,55.67),(41.1,53.9),(40.42,53.22),(39.6,53.22),width=.17)
    via('BUCK_SW',(39.6,54.75),(53.85,54.05))
    trace('BUCK_SW',pcb.B_Cu,.20,(39.6,54.75),(40.85,54.75),(41.35,55.25),
          (52.65,55.25),(53.85,54.05))
    # Stitch the fan trunk to the output pours at the overlap near the inner fan leg.
    add_vias(board,'+12V_SUP',[(x,y) for x in (81.8,83,84.2,85.4) for y in (45.4,46.45)],.80,.40)
    refill(board)
    pcb.SaveBoard(str(PCB_PATH),board)

if __name__ == '__main__':
    main()
