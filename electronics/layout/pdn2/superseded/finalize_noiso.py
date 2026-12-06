"""Connect the output capacitor lands and publish the checked schematic and PCB."""
import json
from build_noiso import OUTPUT, ROOT_DIR, add_trace, add_vias, common, gen, hashfile, nm, pcb, rectangle, refill, vec

PATH=OUTPUT/'pdn2.kicad_pcb'

def main():
    c=common.Contract(ROOT_DIR/'pdn2')
    b=pcb.LoadBoard(str(PATH))
    # The former brick pour is interrupted by the separate raw output. Join
    # the protected ceramic lands through the protected plane to their east.
    add_vias(b,'+12V_SUP',[(89.025,59.6),(94.025,60.1),(95.6,60.5)],.6,.3)
    add_trace(b,'+12V_SUP',pcb.In3_Cu,.55,(89.025,59.6),(93.525,59.6),(94.025,60.1),
              (95.2,60.1),(95.6,60.5))
    rectangle(b,'+12V_SUP','In3.Cu',(87.8,58.0,96.5,62.1),43,.23)
    # CSBX2212 data sheet, page 1. Rotate the recommended 5.5 × 7.0 mm
    # lands into the board's east-west current path, with a 9.5 mm gap.
    source=c.src/'lib.pretty/IND_CSBX2212.kicad_mod'
    body=source.read_text().replace('(at -7.5 0) (size 5.5 7)', '(at -8.25 0) (size 7 5.5)')
    body=body.replace('(at 7.5 0) (size 5.5 7)', '(at 8.25 0) (size 7 5.5)')
    body=body.replace('(start -11.55 -11.3) (end 11.55 11.3)', '(start -12.05 -11.55) (end 12.05 11.55)')
    source.write_text(body)
    (OUTPUT/'lib.pretty'/source.name).write_text(body)
    l=b.FindFootprintByReference('L_BUCK')
    for p in l.Pads():
        x=p.GetPosition()
        p.SetPosition(vec((x.x/1e6 + (-.75 if p.GetNumber()=='1' else .75)),x.y/1e6))
        p.SetSize(vec(7,5.5))
    for item in l.GraphicalItems():
        if item.GetLayer()==pcb.F_CrtYd and item.GetShape()==pcb.SHAPE_T_RECT:
            x,y=l.GetPosition().x/1e6,l.GetPosition().y/1e6
            item.SetStart(vec(x-12.05,y-11.55))
            item.SetEnd(vec(x+12.05,y+11.55))
    # Incoming branch indicators should not retain the removed footprint names.
    for item in list(b.GetDrawings()):
        if item.Type()==pcb.PCB_TEXT_T and 'isolat' in item.GetText().lower():
            b.RemoveNative(item)
    gen.schematic(c)
    refill(b)
    pcb.SaveBoard(str(PATH),b)
    common.dump(c.manifest,dict(inputs=c.input_hashes(),parts=len(c.parts),nets=len(c.nets),
          pins=len(c.pins),cli_version=common.run(['kicad-cli','version']).strip(),board_sha256=hashfile(PATH)))

if __name__=='__main__':
    main()
