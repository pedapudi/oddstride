"""Route the named open escapes, then stitch overlapping plane islands."""
import csv
import json
import math
import time

from shapely.geometry import Point
from shapely.ops import unary_union

from build_noiso import ROOT_DIR, OUTPUT, common, pcb, refill, vec, nm, mm, LAYERS
import route

PCB_PATH = OUTPUT/'pdn2.kicad_pcb'

def point(item):
    return mm(item.GetStart().x), mm(item.GetStart().y)

def reposition(board, ref, location, angle=None):
    footprint = board.FindFootprintByReference(ref)
    footprint.SetPosition(vec(*location))
    if angle is not None:
        footprint.SetOrientationDegrees(angle)
    return (location[0], location[1], footprint.GetOrientationDegrees())

def main():
    c = common.Contract(ROOT_DIR/'pdn2')
    board = pcb.LoadBoard(str(PCB_PATH))
    moves = {}
    moves['R_OVP_UV_B'] = reposition(board,'R_OVP_UV_B',(85.6,42.3),0)
    moves['R_OVP_OV_B'] = reposition(board,'R_OVP_OV_B',(93.1,54.55),270)
    for path in (OUTPUT/'positions.csv', ROOT_DIR/'layout/pdn2/positions.csv'):
        with path.open() as stream:
            rows = list(csv.reader(stream))
        for row in rows:
            if row[0] in moves:
                row[1:4] = moves[row[0]]
        with path.open('w',newline='') as stream:
            csv.writer(stream).writerows(rows)
    for t in list(board.GetTracks()):
        net = t.GetNetname()
        x,y = point(t)
        if (net=='GND' and t.Type()!=pcb.PCB_VIA_T and
                ((86.9<=x<=94.3 and 54.9<=y<=57.2) or (x,y)==(85.4,53.4))
                or net == 'OVP_UV'
                or net == 'BUCK_FB' and t.GetLayer()==pcb.F_Cu and 31.5<=x<=33 and 58.7<=y<=59.9
                or net == 'BUCK_SS' and t.GetLayer()==pcb.F_Cu and 32.4<=x<=34.4 and 55.4<=y<=55.6
                or net == 'BUCK_HO' and t.GetLayer()==pcb.F_Cu and 37.5<=x<=39.05 and 55.4<=y<=55.65):
            board.RemoveNative(t)
    for net, settings in c.classes.items():
        settings['clearance'] = .62 if net=='VBAT_AUX' else settings['clearance']+.012
    class FilledViaEngine(route.Engine):
        def poly(self, geom, net, layer, clearance, pad=False, kind=0):
            super().poly(geom, net, layer, clearance, pad=False, kind=kind)
    engine = FilledViaEngine(c,board)
    added=[]
    failed=[]
    def critical_trace(net,layer,*pts,width=None):
        settings=dict(c.classes[net])
        if width is not None: settings['width']=width
        code=board.FindNet(net).GetNetCode()
        if not all(engine.clear(code,layer,settings['width'],settings['clearance'],a,b) for a,b in zip(pts,pts[1:])):
            failed.append((net,'manual path',pts))
            return False
        for a,b in zip(pts,pts[1:]):
            route.trace(board,engine,net,settings,layer,a,b,added)
        return True
    def add_via(net, at):
        code=board.FindNet(net).GetNetCode()
        settings=c.classes[net]
        if not engine.lib.router_clear_via(engine.ptr,code,.60,settings['clearance'],.30,*at):
            failed.append((net,'via',at))
            return False
        via=pcb.PCB_VIA(board)
        via.SetPosition(vec(*at))
        via.SetWidth(nm(.60))
        via.SetDrill(nm(.30))
        via.SetLayerPair(pcb.F_Cu,pcb.B_Cu)
        via.SetNet(board.FindNet(net))
        via.SetIsFree(True)
        board.Add(via)
        engine.add_track(via)
        return True
    def locate(ref,pin):
        return next(p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber()==pin)
    def place_escape(net, anchor, via_at, *corners):
        if critical_trace(net,0,anchor,*corners,via_at,width=.20):
            return add_via(net,via_at)
        return False
    def point_seed(xy, layer):
        return {(round(xy[0]/route.GRID),round(xy[1]/route.GRID),layer)}
    def route_layers(net, start, end, layers):
        code=board.FindNet(net).GetNetCode()
        settings=c.classes[net]
        for layer in layers:
            mask=1<<layer
            get=lambda item: engine.seeds(item,mask) if isinstance(item,pcb.PAD) else point_seed(item,layer)
            path, reason=engine.search(code,settings,get(start),get(end),mask,deadline=time.monotonic()+4)
            if path:
                route.lay(board,engine,net,settings,path,added)
                print(net, LAYERS[layer], flush=True)
                return
        failed.append((net,'layer path'))
    # Keep the analog feedback connected through a short inner-layer hop.
    fb1 = (33.0,58.75)
    fb2 = (30.175,60.2)
    if place_escape('BUCK_FB',(32.5,58.8),fb1) and add_via('BUCK_FB',fb2):
        route_layers('BUCK_FB',fb1,fb2,(2,5,3))
    for end in ('C_BUCK_COMP_P','C_BUCK_COMP_Z','C_BUCK_FF','R_BUCK_FB_T'):
        route_layers('BUCK_FB',locate('R_BUCK_FB_B','1'),locate(end,'2'),(0,))
    critical_trace('BUCK_HO',0,(37.65,55.5),(38.53,55.5),(38.75,55.55),width=.17)
    if add_via('BUCK_HO',(38.75,55.55)):
        place_escape('BUCK_HO',(52.725,47.2),(52.75,46.05))
        route_layers('BUCK_HO',(38.75,55.55),(52.75,46.05),(2,5,3))
    # Retain the pad pitch in the fan-out by keeping RT above the via row.
    critical_trace('BUCK_SS',0,(34.35,55.5),(33.97,55.5),(33.86,55.61),(32.82,55.61),
                   (32.66,55.45),width=.16)
    for net, anchor, via_at, chip in [
        ('BUCK_COMP',(30.225,62.05),(29.0,62.05),(33.4,56.06)),
        ('BUCK_SS',(30.225,58.3),(29.1,58.3),(32.66,55.45)),
        ('AUX_EN',(29.675,54.4),(28.55,54.4),None),
        ('PDN_PRI_I2C_SCL',(24.025,5.135),(24.025,5.135),None),
        ('PDN_I2C_SDA',(28.975,3.865),(30.05,3.95),None),
        ('PDN_I2C_SCL',(28.975,5.135),(30.05,5.2),None),
    ]:
        if place_escape(net,anchor,via_at) and chip is not None:
            route_layers(net,chip,via_at,(2,5,3))
    route_layers('AUX_EN',locate('J_LINK','14'),(28.55,54.4),(5,2,3))
    route_layers('AUX_EN',(28.55,54.4),(101.48,50.40),(2,5,3))
    route_layers('PDN_PRI_I2C_SCL',locate('J_LINK','13'),(24.025,5.135),(5,2,3))
    for net,x,y in [('PDN_I2C_SDA',49,14.65),('PDN_I2C_SCL',49,16.05)]:
        if add_via(net,(x,y)):
            route_layers(net,(30.05,3.95 if net.endswith('SDA') else 5.2),(x,y),(2,5,3))
    route_layers('+12V_SUP',(101.8,49.25),(108.6,55.0),(5,3,2))
    # The return-diode pads are on the front, with the remote bulk on the back.
    if add_via('BUCK_RAW',(32.34,40.35)):
        route_layers('BUCK_RAW',locate('C_RAW_1','1'),(32.34,40.35),(5,2,3))
    route_layers('OVP_UV',locate('U_OVP','2'),locate('R_OVP_UV_T','2'),(0,))
    if add_via('OVP_UV',(93.15,46.875)) and add_via('OVP_UV',(84.775,42.3)):
        route_layers('OVP_UV',(93.15,46.875),(84.775,42.3),(2,5,3))
    engine.close()
    refill(board)
    pcb.SaveBoard(str(PCB_PATH),board)
    (OUTPUT/'work/finish-log.json').write_text(json.dumps(failed,indent=2)+'\n')
    print(f'{len(failed)} unavailable paths or transitions',flush=True)

if __name__ == '__main__':
    main()
