#!/usr/bin/env python3
"""Break copied boards and require the full checker to reject every fault."""
import shutil
from common import *
from check import check


def run_faults():
    c=Contract(ROOT/'fixtures/sixlayer');baseline=hashfile(c.pcb);results=[]
    for kind in ['pad_net','short','thin_track','isolation_inner','unconnected','courtyard','pour_width']:
        folder=output(ROOT/'out/faults'/kind/'x').parent
        for f in c.out.glob('*.kicad_*'): shutil.copyfile(f,output(folder/f.name))
        shutil.copyfile(c.out/'fp-lib-table',output(folder/'fp-lib-table'))
        shutil.copytree(c.out/'lib.pretty',folder/'lib.pretty',dirs_exist_ok=True)
        path=folder/c.pcb.name;b=pcb.LoadBoard(str(path))
        if kind=='pad_net':
            fp=b.FindFootprintByReference('RA1_2');fp.Pads()[0].SetNet(b.FindNet('A_VCC'))
        elif kind=='short':
            fp=b.FindFootprintByReference('JA');pads={p.GetNumber():p for p in fp.Pads()}
            t=pcb.PCB_TRACK(b);t.SetNet(b.FindNet('A_VCC'));t.SetLayer(pcb.F_Cu);t.SetWidth(nm(.16));t.SetStart(pads['1'].GetPosition());t.SetEnd(pads['2'].GetPosition());b.Add(t)
        elif kind=='thin_track':
            next(t for t in b.GetTracks() if t.Type()==pcb.PCB_TRACE_T).SetWidth(nm(.08))
        elif kind=='isolation_inner':
            t=pcb.PCB_TRACK(b);t.SetNet(b.FindNet('A_DP'));t.SetLayer(pcb.In3_Cu);t.SetWidth(nm(.16));t.SetStart(vec(46,40));t.SetEnd(vec(53,40));b.Add(t)
        elif kind=='unconnected':
            b.RemoveNative(next(t for t in b.GetTracks() if t.GetNetname()=='A_DP'))
        elif kind=='courtyard':
            a=b.FindFootprintByReference('RA1_2');d=b.FindFootprintByReference('RA1_3');d.SetPosition(a.GetPosition())
        elif kind=='pour_width':
            next(z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()=='A_VCC').SetMinThickness(nm(.08))
        fill(b);pcb.SaveBoard(str(output(path)),b)
        result=check(c,path,'fault-'+kind)
        if result['ok']: raise AssertionError(f'checker incorrectly passed {kind}')
        expected={'pad_net':'pad parity','short':'KiCad DRC errors','thin_track':'track below','isolation_inner':'isolation gap',
                  'unconnected':'unconnected','courtyard':'courtyard overlap','pour_width':'pour minimum width'}[kind]
        if not any(expected in e for e in result['errors']): raise AssertionError(f'{kind}: missing expected diagnostic {expected}')
        results.append(dict(fault=kind,rejected=True,drc_errors=result['drc_errors'],unconnected=result['unconnected'],diagnostics=result['errors']))
    if baseline!=hashfile(c.pcb): raise AssertionError('baseline board changed during fault tests')
    nc=Contract(ROOT/'fixtures/nc')
    for kind in ['nc_connected','nc_copper']:
        folder=output(ROOT/'out/faults'/kind/'x').parent
        for f in nc.out.glob('*.kicad_*'): shutil.copyfile(f,output(folder/f.name))
        shutil.copyfile(nc.out/'fp-lib-table',output(folder/'fp-lib-table'))
        shutil.copytree(nc.out/'lib.pretty',folder/'lib.pretty',dirs_exist_ok=True)
        path=folder/nc.pcb.name;b=pcb.LoadBoard(str(path))
        pad=next(p for p in b.FindFootprintByReference('R1').Pads() if p.GetNumber()=='2')
        if kind=='nc_connected': pad.SetNet(b.FindNet('SIGNAL'))
        else:
            t=pcb.PCB_TRACK(b);t.SetNet(pad.GetNet());t.SetLayer(pcb.F_Cu);t.SetWidth(nm(.16));t.SetStart(pad.GetPosition());t.SetEnd(pad.GetPosition()+vec(1,0));b.Add(t)
        pcb.SaveBoard(str(output(path)),b);result=check(nc,path,'fault-'+kind)
        if result['ok'] or not any('no-connect' in e for e in result['errors']): raise AssertionError(f'NC fault accepted: {kind}')
        results.append(dict(fault=kind,rejected=True,drc_errors=result['drc_errors'],unconnected=result['unconnected'],diagnostics=result['errors']))
    dump(ROOT/'out/fault-tests.json',results)
    print(f'{len(results)} deliberately broken boards rejected; baseline unchanged')

if __name__=='__main__':run_faults()
