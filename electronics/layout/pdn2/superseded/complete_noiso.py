"""Close remaining plane islands and rerun the checked export."""
import json
import math
import time

from shapely.geometry import Point
from shapely.ops import polylabel, unary_union

from build_noiso import OUTPUT, ROOT_DIR, LAYERS, add_trace, add_vias, common, gen, hashfile, mm, nm, pcb, refill, vec
import route

PATH = OUTPUT/'pdn2.kicad_pcb'

class FilledVias(route.Engine):
    def poly(self, geom, net, layer, clearance, pad=False, kind=0):
        super().poly(geom,net,layer,clearance,pad=False,kind=kind)

def xy(p):
    return mm(p.x),mm(p.y)

def polygons(shape):
    if shape.is_empty:
        return []
    if shape.geom_type=='Polygon':
        return [shape]
    return [poly for poly in shape.geoms if poly.geom_type=='Polygon']

def main():
    c=common.Contract(ROOT_DIR/'pdn2')
    b=pcb.LoadBoard(str(PATH))
    for t in list(b.GetTracks()):
        n=t.GetNetname()
        x,y=xy(t.GetStart())
        if (n=='+12V_SUP' and (t.Type()==pcb.PCB_VIA_T and 86.9<=x<=94.25 and 54.98<=y<=56.82
                or any(math.dist((x,y),p)<.025 for p in ((87,55),(89.3,56.9),(93.9,57.1))))
                or n=='GND' and t.Type()==pcb.PCB_VIA_T and 50.5<x<55.2 and abs(y-66.9)<.025):
            b.RemoveNative(t)
    add_vias(b,'GND',[(x,64.35) for x in (50.9,52.2,53.5,54.8)])
    add_vias(b,'BUCK_SS',[(32.66,55.45)],.6,.3)
    add_trace(b,'BUCK_FB',pcb.F_Cu,.16,(32.5,58.8),(32.95,58.8),(33.12,58.97))
    add_vias(b,'BUCK_FB',[(33.12,58.97),(32.6,61.1)],.6,.3)
    for n, nc in c.classes.items():
        nc['clearance']=.61 if n=='VBAT_AUX' else nc['clearance']+.01
    e=FilledVias(c,b)
    code=b.FindNet('BUCK_FB').GetNetCode()
    def seed(p,l):
        return {(round(p[0]/route.GRID),round(p[1]/route.GRID),l)}
    for layer in (2,5,3):
        path,_=e.search(code,c.classes['BUCK_FB'],seed((33.12,58.97),layer),seed((32.6,61.1),layer),
                        1<<layer,deadline=time.monotonic()+3)
        if path:
            route.lay(b,e,'BUCK_FB',c.classes['BUCK_FB'],path,[])
            break
    e.close()
    refill(b)
    e=FilledVias(c,b)
    report=[]
    for net in ('GND','+12V_SUP'):
        zones=[z for z in b.Zones() if z.GetNetname()==net and not z.GetIsRuleArea()]
        geometry=[(z.GetLayer(),poly) for z in zones
                  for poly in polygons(common.shape(z.GetFilledPolysList(z.GetLayer())))]
        drilled=[Point(*xy(t.GetPosition())) for t in b.GetTracks() if t.GetNetname()==net and t.Type()==pcb.PCB_VIA_T]
        drilled.extend(Point(*xy(p.GetPosition())) for f in b.GetFootprints() for p in f.Pads()
                       if p.GetNetname()==net and p.GetDrillSize().x)
        for layer,poly in sorted(geometry,key=lambda z:-z[1].area):
            if layer!=pcb.F_Cu or poly.area<.35 or any(poly.buffer(.14).covers(p) for p in drilled):
                continue
            other=unary_union([shape for plane,shape in geometry if plane!=layer and shape.area>poly.area])
            for pocket in sorted(polygons(poly.intersection(other)),key=lambda p:-p.area):
                at=polylabel(pocket,tolerance=.04)
                if not e.lib.router_clear_via(e.ptr,b.FindNet(net).GetNetCode(),.6,.21,.3,at.x,at.y):
                    continue
                add_vias(b,net,[(at.x,at.y)],.6,.3)
                e.add_track(list(b.GetTracks())[-1])
                drilled.append(at)
                report.append([net,round(at.x,3),round(at.y,3)])
                break
    e.close()
    for part in c.parts:
        ref=part['ref']
        fp=b.FindFootprintByReference(ref)
        if fp.GetValue()!=part['value']:
            fp.SetValue(part['value'])
    gen.schematic(c)
    refill(b)
    pcb.SaveBoard(str(PATH),b)
    common.dump(c.manifest,dict(inputs=c.input_hashes(),parts=len(c.parts),nets=len(c.nets),
          pins=len(c.pins),cli_version=common.run(['kicad-cli','version']).strip(),board_sha256=hashfile(PATH)))
    (OUTPUT/'work/stitches.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    main()
