"""Publish the final D81 routes and export proof against the fixed project rules."""
import csv
import json

from build_noiso import OUTPUT, ROOT_DIR, add_trace, common, gen, hashfile, mm, pcb, rectangle, refill, vec

PATH=OUTPUT/'pdn2.kicad_pcb'

def main():
    board=pcb.LoadBoard(str(PATH))
    for t in list(board.GetTracks()):
        p=t.GetStart()
        if t.GetNetname()=='+12V_SUP' and t.GetLayer()==pcb.In3_Cu and t.Type()==pcb.PCB_TRACE_T and abs(mm(p.x)-89.025)<.01 and abs(mm(p.y)-59.6)<.01:
            board.RemoveNative(t)
    add_trace(board,'+12V_SUP',pcb.In3_Cu,.45,(89.025,59.6),(89.675,60.25),(92.875,60.25),(93.525,59.6))
    rectangle(board,'+12V_SUP','B.Cu',(97.1,62.65,106.5,65.5),43,.22)
    # This resistor clears the actual inductor land and courtyard.
    resistor=board.FindFootprintByReference('R_BUCK_HG')
    old=53.55
    new=52.94
    y=47.2
    resistor.SetPosition(vec(new,y))
    for n,dx in (('BUCK_HO',-.825),('BUCK_HG',.825)):
        add_trace(board,n,pcb.F_Cu,.20,(old+dx,y),(new+dx,y))
    for path in (OUTPUT/'positions.csv',ROOT_DIR/'layout/pdn2/positions.csv'):
        with path.open() as stream:
            rows=list(csv.reader(stream))
        for row in rows:
            if row[0]=='R_BUCK_HG':row[1:3]=[new,y]
        with path.open('w',newline='') as stream:
            csv.writer(stream).writerows(rows)
    c=common.Contract(ROOT_DIR/'pdn2')
    gen.schematic(c)
    refill(board)
    pcb.SaveBoard(str(PATH),board)
    common.dump(c.manifest,dict(inputs=c.input_hashes(),parts=len(c.parts),nets=len(c.nets),
        pins=len(c.pins),cli_version=common.run(['kicad-cli','version']).strip(),board_sha256=hashfile(PATH)))

if __name__=='__main__':
    main()
