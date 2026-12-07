"""D103 on pdn2: the logic outlet J_UMBILICAL_PDN_XT60 (already an XT30PW-F) takes the name J_UMBILICAL_PDN, and its
silk line "17.5 A MAX" reads "12 V LOGIC" (run from electronics/ after layout/logic/xt30_sources.py renamed the sources).

  python layout/pdn2/xt30_rename.py

The 17.5 A is the eFuse's fault limit, not a current the plug carries (sustained 12 V load about 10.7 A), so the
silk names the feed instead. The schematic is regenerated from the renamed sources (each symbol's UUID comes from its
reference), and the board's footprint takes the new reference, path and no-connect peg nets; nothing moves.
Replaced outputs go to tools/out/pdn2/superseded/before-xt30-rename/.
"""
import copy, re, shutil, sys, json
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(E/'tools')]
from common import Contract, dump
from gen import schematic

OLD, NEW = 'J_UMBILICAL_PDN_XT60', 'J_UMBILICAL_PDN'

def main():
    out = E/'tools/out/pdn2'; keep = out/'superseded'/'before-xt30-rename'; keep.mkdir(parents=True, exist_ok=True)
    for p in [out/'pdn2.kicad_pcb', *out.glob('*.kicad_sch'), out/'schematic.net', out/'nc-map.json', out/'schematic-check.json', out/'manifest.json']:
        if p.exists() and not (keep/p.name).exists(): shutil.copy2(p, keep/p.name)
    c = Contract(E/'pdn2')
    root, meta = schematic(c)
    path = '/' + root + '/' + meta[NEW]['sheet'] + '/' + meta[NEW]['uuid']
    pcb = (out/'pdn2.kicad_pcb').read_text()
    a = pcb.index(f'(property "Reference" "{OLD}"')
    start = pcb.rindex('\t(footprint ', 0, a); end = pcb.index('\n\t(footprint ', a) if '\n\t(footprint ' in pcb[a:] else len(pcb)
    fp = pcb[start:end]
    fp = re.sub(r'\(path "[^"]+"\)', f'(path "{path}")', fp, count=1)
    pcb = pcb[:start] + fp + pcb[end:]
    pcb = pcb.replace(OLD, NEW)
    n = pcb.count('(gr_text "17.5 A MAX"'); assert n == 1, n
    pcb = pcb.replace('(gr_text "17.5 A MAX"', '(gr_text "12 V LOGIC"')
    (out/'pdn2.kicad_pcb').write_text(pcb)
    m = json.loads(c.manifest.read_text()); c2 = Contract(E/'pdn2')
    m.update(inputs=c2.input_hashes(), parts=len(c2.parts), pins=len(c2.pins), nets=len(c2.nets)); dump(c2.manifest, m)
    print('renamed', OLD, '->', NEW, 'path', path)

if __name__ == '__main__':
    main()
