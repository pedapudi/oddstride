"""Connect the open signal and plane escapes of the D81 placement."""
import json
from pathlib import Path
import sys
import time

from build_noiso import ROOT_DIR, OUTPUT, common, pcb, refill
import route

def main(report):
    contract = common.Contract(ROOT_DIR/'pdn2')
    board = pcb.LoadBoard(str(contract.pcb))
    for name, settings in contract.classes.items():
        settings['clearance'] = .62 if name == 'VBAT_AUX' else settings['clearance']+.02
    engine = route.Engine(contract,board)
    try:
        failures = route.route_open(contract,board,engine,json.loads(Path(report).read_text()),
                                    time.monotonic()+150,[])
    finally:
        engine.close()
    refill(board)
    pcb.SaveBoard(str(contract.pcb),board)
    (OUTPUT/'work/open-route.json').write_text(json.dumps(failures,indent=2)+'\n')
    print(f'{len(failures)} reported openings need manual closure')

if __name__ == '__main__':
    main(sys.argv[1])
