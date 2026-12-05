#!/usr/bin/env python3
"""Create deterministic routing fixtures, including a 150-part six-layer board."""
from common import *

def create(name,large):
    dest=output(ROOT/'fixtures'/name/'x').parent
    lib=dest/'lib.pretty'; lib.mkdir(exist_ok=True)
    # Two pins at 0.5 mm pitch provide matched differential launch geometry.
    (lib/'Pair.kicad_mod').write_text('''(footprint "Pair" (version 20241229) (generator "pcbnew") (layer "F.Cu")
      (attr smd) (fp_rect (start -0.9 -0.55) (end 0.9 0.55) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
      (pad "1" smd rect (at 0 -0.25) (size 1.2 0.25) (layers "F.Cu" "F.Paste" "F.Mask"))
      (pad "2" smd rect (at 0 0.25) (size 1.2 0.25) (layers "F.Cu" "F.Paste" "F.Mask")))''')
    parts=[]; pins=[]; positions=[]
    def add(ref,fp,sub,x,y,rot,nets,value='fixture',pop='0'):
        parts.append([ref,value,'','',fp,sub,pop,'none','Routing fixture; no assembly purchase'])
        libname,fpname=fp.split(':'); dr=lib if libname=='board' else Path('/usr/share/kicad/footprints')/(libname+'.pretty')
        f=pcb.FootprintLoad(str(dr),fpname)
        if f is None: raise ValueError(fp)
        for pad in sorted({p.GetNumber() for p in f.Pads()}):
            pins.append([ref,pad,f'PIN_{pad}',nets.get(pad,'')])
        positions.append([ref,x,y,rot,'top'])
    w,h=(100,78) if large else (45,32)
    regions=['A','B'] if large else ['A']
    for ri,r in enumerate(regions):
        centers=[(13,18),(34,18),(13,53),(34,53)] if large else [(15,16)]
        for t,(x,y) in enumerate(centers):
            x+=ri*51
            sub=f'{r}{t+1}'
            nets={str(i):f'{sub}_IO{i}' for i in range(1,33)}
            nets['1']=r+'_VCC'; nets['32']=r+'_GND'; nets['33']=r+'_GND'
            add('U'+sub,'Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.1x3.1mm',sub,x,y,0,nets,'QFN32')
            # Each resistor terminates two adjacent QFN pins; all 32 peripheral pads are exercised.
            # Pad ordering follows the footprint around the package.
            for j in range(16):
                side=j//4; k=j%4
                # Spread the pairs out enough for courtyards and multilayer escape.
                s=(k-1.5)*3.0
                if side==0: px,py,rot=x-7,y-s,90
                elif side==1: px,py,rot=x+s,y+7,0
                elif side==2: px,py,rot=x+7,y+s,90
                else: px,py,rot=x-s,y-7,0
                n1,n2=2*j+1,2*j+2
                # The ordering on each side matters to avoid crossed fanouts.
                if side in (0,3): a,b=nets[str(n2)],nets[str(n1)]
                else: a,b=nets[str(n1)],nets[str(n2)]
                add(f'R{sub}_{j+1}','Resistor_SMD:R_0603_1608Metric',sub,px,py,rot,{'1':a,'2':b},'1k')
            add('C'+sub,'Capacitor_SMD:C_0603_1608Metric',sub,x-4.6,y-4.5,0,{'1':r+'_VCC','2':r+'_GND'},'100n')
        # Through-hole edge connectors connect the plane and pour domains.
        add('J'+r,'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',r+'1',3+ri*51,3,0,
            {'1':r+'_VCC','2':r+'_GND'},'Power')
    # A differential pair on each isolation domain, including a small length skew for tuning.
    pairs=[]
    for ri,r in enumerate(regions):
        x=7+ri*51; y=73 if large else 27
        add('JP'+r+'1','board:Pair',r+'1',x,y,0,{'1':r+'_DP','2':r+'_DM'},'Pair launch')
        add('JP'+r+'2','board:Pair',r+'1',x+25 if large else x+20,y,0,{'1':r+'_DP','2':r+'_DM'},'Pair receive')
        pairs.append(dict(name=r+'_USB',nets=[r+'_DP',r+'_DM'],gap_mm=.34,tolerance_mm=.1,layer='F.Cu'))
    subs=[]
    for ri,r in enumerate(regions):
        for i in range(4 if large else 1): subs.append([r+str(i+1),f'Domain {r}, tile {i+1}','N' if i==0 else 'C','','Local fanout group'])
    write_csv(dest/'parts.csv',HEADERS['parts'].split(','),parts)
    write_csv(dest/'netlist.csv',HEADERS['netlist'].split(','),pins)
    write_csv(dest/'subsystems.csv',HEADERS['subsystems'].split(','),subs)
    cls=[['Signal','*',0,.16,.16,.3,.6,'track','','','']]
    zones=[]
    for ri,r in enumerate(regions):
        cls.extend([[r+'Power',r+'_VCC',.05,.16,.16,.3,.6,'pour','','',''],[r+'Ground',r+'_GND',.05,.16,.16,.3,.6,'plane','','','']])
        rect=[.5+ri*51,.5,(47.5 if large else w-.5)+ri*51,h-.5]
        for l in [1,4]: zones.append(dict(net=r+'_GND',layer=LAYER_NAMES[l],rect_mm=rect))
        for l in [2]: zones.append(dict(net=r+'_VCC',layer=LAYER_NAMES[l],rect_mm=rect))
        # Surface power pour also exercises fine-pitch clearances after fill.
        zones.append(dict(net=r+'_GND',layer='B.Cu',rect_mm=rect))
    write_csv(dest/'netclasses.csv',HEADERS['netclasses'].split(','),cls)
    write_csv(dest/'positions.csv',['ref','x','y','rotation','side'],positions)
    config=dict(size_mm=[w,h],layers=6,zones=zones,pairs=pairs,
        isolation=[dict(rect_mm=[47.5,0,51,78],domains=[['A_*'],['B_*']],min_mm=3.5)] if large else [],
        close=[dict(ref='C'+r+'1',target='U'+r+'1',pad='1',max_mm=7) for r in regions])
    dump(dest/'board.json',config)
    (dest/'placement_notes.md').write_text('''# Routing fixture\n\nKeep tile components local. J connectors face the north edge. Capacitors sit beside the QFN supply pins.\nThe board.json file specifies all geometry, pours, and differential-pair constraints.\nPositions are explicit reviewable fixture placements; they test that manual positions take precedence.\n''')
    (dest/'CHANGES.md').write_text('# Fixture\n\nSynthetic routing load; not a circuit derived from v8.6.\n')
    print(f'{dest.relative_to(ROOT)}: {len(parts)} parts, {len({r[3] for r in pins if r[3]})} nets')

if __name__=='__main__':
    create('sixlayer',True); create('small',False)
