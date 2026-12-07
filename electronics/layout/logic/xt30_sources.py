"""D103 source changes for the logic board's 12 V plugs, and the pdn2 outlet rename (run once from electronics/).

Owner, D103: XT60 leaves Tinfox; the 12 V computer feeds use XT30. On the logic board the input J_UMBILICAL_LOGIC_XT60
(XT60PW-M) becomes J_UMBILICAL_LOGIC, an XT30PW-M (C431092, the usbpd input part), and the computer output
J_ORIN_12V_XT60 (XT60PW-F) becomes J_ORIN_12V, an XT30PW-F (C2913282, the part pdn2 uses). pdn2's outlet
J_UMBILICAL_PDN_XT60 is already an XT30PW-F and becomes J_UMBILICAL_PDN. The basis: the sustained 12 V load is
about 10.7 A (logic 5.61 A, Jetson port capped at 5.04 A) against the XT30's 15 A drawing rating; the pdn2 eFuse's
17.5 A is its fault limit. Every edited file is first copied to <dir>/superseded/before-xt30/.

Since 2026-12-06 the Jetson outlet J_ORIN_12V is gone (the Jetson takes 12 V from pdn2's 12V EXT) and two fan
headers take its place, so the logic input now carries about 7.25 A (both 5 V bucks at 11.4 V, 5.6 A, plus two fan
headers at 0.83 A each), 2.07x inside the XT30's 15 A. layout/logic/fans.py made that change; this script is history.

Historical rebuild scripts (layout/*/link_xt30.py, shrink.py, route_d81.py, orin_rearm.py, finish_layout.py) keep the
old names: they rerun from reference boards that carry them.
"""
import re, shutil
from pathlib import Path
E = Path(__file__).resolve().parents[2]

REN = {'J_UMBILICAL_LOGIC_XT60': 'J_UMBILICAL_LOGIC', 'J_ORIN_12V_XT60': 'J_ORIN_12V', 'J_UMBILICAL_PDN_XT60': 'J_UMBILICAL_PDN'}

def keep(p):
    d = p.parent / 'superseded' / 'before-xt30'; d.mkdir(parents=True, exist_ok=True)
    if not (d / p.name).exists(): shutil.copy2(p, d / p.name)

def edit(rel, fn):
    p = E / rel; s = p.read_text(); keep(p); t = fn(s)
    if t != s: p.write_text(t); print('edited', rel)
    else: print('unchanged', rel)

def rename(s):
    for a, b in REN.items(): s = s.replace(a, b)
    return s

def sub(s, old, new, count=1):
    if old not in s and new in s: return s      # already applied (rerun)
    assert old in s, old[:80]
    return s.replace(old, new, count)

def logic_parts(s):
    s = rename(s)
    s = sub(s, 'J_UMBILICAL_LOGIC,XT60PW-M right angle,XT60PW-M,C98732,board:XT60PW-M,POWER_IN,1,Extended,"Factory fitted, through-hole (D64). 12 V from the power board"',
            'J_UMBILICAL_LOGIC,"XT30PW-M 12 V input, right angle",XT30PW-M30.G.Y,C431092,board:XT30PW-M,POWER_IN,1,Extended,"Factory fitted, through-hole (D64). 12 V from the power board; male load side, mates pdn2 J_UMBILICAL_PDN. D103: 15 A drawing rating against about 10.7 A sustained. Any brand with the same shape"')
    s = sub(s, 'J_ORIN_12V,XT60PW-F right angle,XT60PW-F,C428722,board:XT60PW-F,POWER_IN,1,Extended,"Factory fitted, through-hole (D64). 12 V computer output"',
            'J_ORIN_12V,"XT30PW-F 12 V computer output, right angle",XT30PW-F20.G.Y,C2913282,board:XT30PW-F,POWER_IN,1,Extended,"Factory fitted, through-hole (D64). 12 V computer output; female source side, the same part as pdn2. D103: 15 A drawing rating against the 5.04 A port limit. Any brand with the same shape"')
    return s.replace('The 12 V XT60 carries the board-to-board return.', 'The 12 V XT30 carries the board-to-board return.')

def logic_ratings(s):
    s = rename(s)
    rows = s.splitlines(keepends=True)
    out = []
    for r in rows:
        if r.startswith('J_UMBILICAL_LOGIC,'):
            r = 'J_UMBILICAL_LOGIC,connector,XT30PW-M30.G.Y,12 V input for everything,13.65,17.5,pdn2 eFuse limit 13.77 to 17.5 A,12.6,15,500,15 A in the Amass drawing,1.10,1,"0.8 mohm per contact, 0.3 W at 13.65 A","Amass XT30PW-M drawing (C431092); D103 owner choice, 2.0x target not met",below target\n'
        elif r.startswith('J_ORIN_12V,'):
            r = 'J_ORIN_12V,connector,XT30PW-F20.G.Y,12 V computer port,5.75,7.02,sensor delay: 1.3 ms,12.6,15,500,15 A in the Amass drawing,2.61,2,"0.8 mohm per contact, 0.05 W",Amass XT30PW-F sheet V1.2 (C2913282),pass\n'
        out.append(r)
    return ''.join(out)

def verify(s):
    s = rename(s)
    s = sub(s, 'C428722|XT60PW-F|Extended', 'C2913282|XT30PW-F20.G.Y|Extended')
    s = sub(s, 'C98732|XT60PW-M|Extended', 'C431092|XT30PW-M30.G.Y|Extended')
    s = sub(s, "'XT60PW-M':8.4,'XT60PW-F':8.1,", "'XT30PW-M':5.2,'XT30PW-F':5.2,")
    s = sub(s, "# both XT60: 'x'", "# XT30 body 5.2 mm, as tools/models3d.py (estimate, from the XT30PW-M drawing)")
    s = sub(s, "(('C98732','XT60 male'),('C428722','XT60 female'),", "(('C431092','XT30 male'),('C2913282','XT30 female'),")
    s = sub(s, "THT64 = {'T508','XT60PW-M','XT60PW-F',", "THT64 = {'T508','XT30PW-M30.G.Y','XT30PW-F20.G.Y',")
    # 12 V plug kinds, now XT30 on both boards (D103); the pdn2 outlet takes its new name
    s = sub(s, "ok(PP.get('J_UMBILICAL_PDN',{}).get('mpn') == 'XT60PW-F' and all(parts[r]['mpn'] == 'XT60PW-M' for r in parts if r.startswith('J_UMBILICAL')) and parts['J_ORIN_12V']['mpn'] == 'XT60PW-F', '12 V plugs: live side female, our inputs male, all right-angle')",
            "ok(PP.get('J_UMBILICAL_PDN',{}).get('mpn','').startswith('XT30PW-F') and all(parts[r]['mpn'].startswith('XT30PW-M') for r in parts if r.startswith('J_UMBILICAL')) and parts['J_ORIN_12V']['mpn'].startswith('XT30PW-F'), '12 V plugs (D103 XT30): live side female, our inputs male, all right-angle')")
    s = sub(s, "'XT60PW-M':(35,80),'XT60PW-F':(30,500),", "'XT30PW-M30.G.Y':(15,500),'XT30PW-F20.G.Y':(15,500),")
    s = sub(s, "WAIVED = {'J_USBC_UPSTREAM_DATA':1.5}", "WAIVED = {'J_USBC_UPSTREAM_DATA':1.5, 'J_UMBILICAL_LOGIC':1.0}   # D103: XT30 at its 15 A drawing rating, owner choice (as pdn2's outlet)")
    s = sub(s, "ok([pin['J_UMBILICAL_LOGIC', k] for k in '12'] == ['+12V_LOGIC', G] and [pin['J_ORIN_12V', k] for k in '12'] == ['+12V_ORIN_OUT', G], 'XT60 polarity: pad 1 is +')",
            "ok([pin['J_UMBILICAL_LOGIC', k] for k in '12'] == ['+12V_LOGIC', G] and [pin['J_ORIN_12V', k] for k in '12'] == ['+12V_ORIN_OUT', G], 'XT30 polarity: pad 1 is +')")
    s = sub(s, "3.3 V with return through XT60'", "3.3 V with return through the 12 V XT30'")
    # hole check: the XT30 drawings (Amass XT30PW-M: contacts d1.9 at 5.00 pitch, pegs d1.0 11.00 apart 10.00 ahead;
    # XT30PW-F sheet V1.2: contacts d1.7, pegs d1.0 5.00 ahead)
    s = sub(s, "# drill shapes, from the makers' drawings (Amass XT60PW-M 2025V0 p.2; HRO shell slots; the XT60PW-F has no board drawing, slots as on the M)\n    DRILL = {'XT60PW-M':{'1':(3.0,3.0),'2':(3.0,3.0),'MP':(.8,1.9)}, 'XT60PW-F':{'1':(3.0,3.0),'2':(3.0,3.0),'MP':(.8,1.9)}}",
            "# drill shapes, from the makers' drawings (Amass XT30PW-M installation diagram; XT30PW-F sheet V1.2)\n    DRILL = {'XT30PW-M':{'1':(1.9,1.9),'2':(1.9,1.9),'MP':(1.0,1.0)}, 'XT30PW-F':{'1':(1.7,1.7),'2':(1.7,1.7),'MP':(1.0,1.0)}}\n    PEG = {'XT30PW-M':(5.5,-10.0), 'XT30PW-F':(5.5,-5.0)}")
    s = sub(s, "at != ((6.75, -6.0) if p.GetNumber() == 'MP' else (3.6, 0.0))", "at != (PEG[nm] if p.GetNumber() == 'MP' else (2.5, 0.0))")
    s = sub(s, "'XT60 holes have the shape, size and place of the maker\\'s drawing'", "'XT30 holes have the shape, size and place of the maker\\'s drawing'")
    # service classes: the two 12 V plugs by part, not by a name that held "XT60"
    s = sub(s, "RA = [r for r in bb if r.startswith('J_') and ('XT60' in r or 'USBC' in r)]", "XTP = ('J_UMBILICAL_LOGIC', 'J_ORIN_12V')   # the 12 V edge plugs (D103 XT30)\n    RA = [r for r in bb if r.startswith('J_') and (r in XTP or 'USBC' in r)]")
    s = sub(s, "xt = [r for r in RA if 'XT60' in r]; us = [r for r in RA if 'USBC' in r]; xg = abs(POS[xt[0]][0]-POS[xt[1]][0])-16.6",
            "xt = [r for r in RA if r in XTP]; us = [r for r in RA if 'USBC' in r]; xg = apart(bb[xt[0]], bb[xt[1]])   # body to body, from the courtyards (body outline + 0.25 mm)")
    s = sub(s, "ok(xg >= SV['xt60_body_gap_mm']-1e-3, 'D40: XT60 plugs have 8 mm or more between bodies', f'{xg:.1f} mm')",
            "ok(xg >= SV['xt_body_gap_mm']-1e-3, 'D40: the 12 V plugs have 8 mm or more between bodies', f'{xg:.1f} mm')")
    s = sub(s, "SV['xt60_body_gap_mm'] >= 8", "SV['xt_body_gap_mm'] >= 8")
    s = sub(s, "SV['support_mm'] == {'XT60':25,'USBC':30,'other':40}", "SV['support_mm'] == {'XT':25,'USBC':30,'other':40}")
    s = sub(s, "return SV['support_mm']['XT60' if 'XT60' in r else 'USBC' if 'USBC' in r else 'other']", "return SV['support_mm']['XT' if r in XTP else 'USBC' if 'USBC' in r else 'other']")
    # D102: the board-to-board link is J_LINK_PWR XT30(2+2) (1 VBAT_AUX, 2 return, 3/4 arm loop) plus J_LINK_SIG GH5
    # (1 AUX_EN, 2 GND, 3 SDA, 4 SCL, 5 +5V_LINK). The return check follows pin 2 of both plugs; AUX_EN is SIG pin 1.
    s = sub(s, """    return_pins = ('4','7','11','12','15')
    link_ground = [{r['pad']:r['net'] for r in rd('netlist.csv',d) if r['ref']=='J_LINK'} for d in BOARDS]
    ok(PN.get(('J_UMBILICAL_PDN','1')) == '+12V_LOGIC' and remote_gnd in ('GND', 'LOGIC_GND') and
       len(link_ground)==2 and all(link_ground[0].get(k)=='PWR_GND' and link_ground[1].get(k)==remote_gnd for k in return_pins),
       'D81: the computer board 12 V return reaches the motor-core star through J_LINK')""",
            """    return_pins = (('J_LINK_PWR','2'), ('J_LINK_SIG','2'))   # D102: XT30(2+2) pin 2 carries the return; the GH5 ground pin 2 is its signal reference
    link_ground = [{(r['ref'],r['pad']):r['net'] for r in rd('netlist.csv',d) if r['ref'] in ('J_LINK_PWR','J_LINK_SIG')} for d in BOARDS]
    ok(PN.get(('J_UMBILICAL_PDN','1')) == '+12V_LOGIC' and remote_gnd in ('GND', 'LOGIC_GND') and
       len(link_ground)==2 and all(link_ground[0].get(k)=='PWR_GND' and link_ground[1].get(k)==remote_gnd for k in return_pins),
       'D81: the computer board 12 V return reaches the motor-core star through J_LINK_PWR')""")
    s = sub(s, """    LK = [{r['pad']: r['net'] for r in rd('netlist.csv', d) if r['ref'] == 'J_LINK'} for d in BOARDS]
    ok(len(LK) == 2 and all(k.get('14') == 'AUX_EN' for k in LK) and not [n for n in nets if 'AUX_EN' in n], 'H8: link pin 14 is AUX_EN on both power boards and does not come here')""",
            """    LK = [{r['pad']: r['net'] for r in rd('netlist.csv', d) if r['ref'] == 'J_LINK_SIG'} for d in BOARDS]
    ok(len(LK) == 2 and all(k.get('1') == 'AUX_EN' for k in LK) and not [n for n in nets if 'AUX_EN' in n], 'H8: link signal pin 1 is AUX_EN on both power boards and does not come here')""")
    s = sub(s, "'J_UMBILICAL_*':'XT60PW-M','J_ORIN*':'XT60PW-F'", "'J_UMBILICAL_*':'XT30PW-M30.G.Y','J_ORIN_12V':'XT30PW-F20.G.Y'")
    s = sub(s, "SV['cable_room_mm'] == {'XT60':15,", "SV['cable_room_mm'] == {'XT':15,")
    return s

def test_verify(s):
    s = rename(s)
    s = sub(s, "x.update(mpn='XT60PW-M')", "x.update(mpn='XT30PW-M30.G.Y')")
    s = sub(s, "('D40: XT60 plugs too close', [mvp('J_ORIN_12V', x=32)], 'D40: XT60 plugs')", "('D40: 12 V plugs too close', [mvp('J_ORIN_12V', x=24)], 'D40: the 12 V plugs')")
    s = sub(s, """ ('XT60 tabs back to round holes', [('lib.pretty/XT60PW-M.kicad_mod', ('(drill oval 0.8 1.9)', '(drill 0.8)'))], 'XT60 holes'),
 ('XT60 slot turned sideways', [('lib.pretty/XT60PW-M.kicad_mod', ('(drill oval 0.8 1.9)', '(drill oval 1.9 0.8)'))], 'XT60 holes'),
 ('XT60 outlet tabs back to round holes', [('lib.pretty/XT60PW-F.kicad_mod', ('(drill oval 0.8 1.9)', '(drill 0.8)'))], 'XT60 holes'),
 ('XT60 tab moved 1 mm', [('lib.pretty/XT60PW-M.kicad_mod', ('(at 6.75 -6)', '(at 6.75 -5)'))], 'XT60 holes'),""",
            """ ('XT30 contact holes drilled as the XT60', [('lib.pretty/XT30PW-M.kicad_mod', ('(drill 1.9)', '(drill 3.0)'))], 'XT30 holes'),
 ('XT30 outlet peg hole too small', [('lib.pretty/XT30PW-F.kicad_mod', ('(at 5.5 -5) (size 1.6 1.6) (drill 1.0)', '(at 5.5 -5) (size 1.6 1.6) (drill 0.8)'))], 'XT30 holes'),
 ('XT30 peg moved 1 mm', [('lib.pretty/XT30PW-M.kicad_mod', ('(at 5.5 -10)', '(at 5.5 -9)'))], 'XT30 holes'),""")
    return s

def notes(s):
    s = rename(s)
    s = s.replace('"cable_room_mm": {"XT60"', '"cable_room_mm": {"XT"').replace('"cable_room_mm":{"XT60"', '"cable_room_mm":{"XT"')
    s = s.replace('"xt60_body_gap_mm"', '"xt_body_gap_mm"')
    s = s.replace('  "cable_room_mm": {\n   "XT60": 15,', '  "cable_room_mm": {\n   "XT": 15,').replace('   "XT60": 60,', '   "XT": 60,')
    s = s.replace('| XT60 plugs, body to body | 8 mm or more |', '| 12 V XT30 plugs, body to body | 8 mm or more |')
    s = s.replace("| Screw, from the plug's center | XT60 25,", "| Screw, from the plug's center | XT30 25,").replace('| Cable bend room past the plug | XT60 15,', '| Cable bend room past the plug | XT30 15,')
    s = s.replace('the motor-core star through the logic XT60.', 'the motor-core star through the logic XT30.').replace('- XT60 and 12 V copper: not under modules.', '- XT30 and 12 V copper: not under modules.').replace('"XT60": 25', '"XT": 25').replace('"XT60":25', '"XT":25')
    s = s.replace('North: one XT60 input (logic) and the computer output. Both are right-angle and hang past the edge: the input by 8.4 mm, the output by 7.6 mm.',
                  'North: one XT30 input (logic) and the computer output (D103). Both are right-angle at the edge: the input\'s mating face 0.5 mm past it, the output\'s 0.5 mm inside.')
    s = s.replace('Do not put the north edge (XT60)', 'Do not put the north edge (XT30)')
    return s

def power_check(s):
    return rename(s)

def models3d(s):
    if "elif name == 'XT30PW-M':" in s: return s
    return sub(s, "    elif name == 'XT30PW-F':\n", "    elif name == 'XT30PW-M':\n        connector(g, m, 5.2, 'nylon_y', 2, 2.0, pitch=5.0, male=True)            # height est. from XT30PW-M\n    elif name == 'XT30PW-F':\n")

def pdn2_parts(s):
    s = rename(s)
    return s.replace(' The reference keeps its XT60 name until the logic board\'s mating plug changes, because logic/verify.py checks it by name.', ' Named J_UMBILICAL_PDN since the logic board\'s plug became an XT30 too (D103).')

def main():
    edit('logic/test_verify.py', test_verify)
    for rel in ('logic/netlist.csv', 'logic/positions.csv', 'layout/logic/rules.py', 'layout/logic/route_cuts.py',
                'pdn2/netlist.csv', 'pdn2/switch_ratings.csv', 'pdn2/service.csv', 'pdn2/placement_notes.md', 'pdn2/verify.py',
                'layout/pdn2/positions.csv', 'layout/pdn2/post-spec.json', 'pdn/verify.py', 'tools/out/pdn2/positions.csv'):
        edit(rel, rename)
    edit('logic/parts.csv', logic_parts)
    edit('logic/switch_ratings.csv', logic_ratings)
    edit('logic/verify.py', verify)
    edit('logic/placement_notes.md', notes)
    edit('logic/power_check.py', power_check)
    edit('tools/models3d.py', models3d)
    edit('pdn2/parts.csv', pdn2_parts)
    # logic-board copies of the XT30 footprints: courtyard = body outline + 0.25 mm, as the logic XT60s had. The power
    # boards' 23.5 mm hand-space courtyard cannot fit beside the fixed H_LOGIC_HS_M3_6 hole; here the D40 hand space
    # is checked body to body by verify.py (8 mm).
    for n, src, cy in (('XT30PW-M', E/'usbpd/lib.pretty/XT30PW-M.kicad_mod', (-6.9, -13.3, 6.9, 2.15)),
                       ('XT30PW-F', E/'pdn2/lib.pretty/XT30PW-F.kicad_mod', (-6.9, -14.3, 6.9, 2.15))):
        t = src.read_text()
        t, k = re.subn(r'\(fp_rect \(start -11\.75 (-1[34]\.55)\) \(end 11\.75 2\.75\)(.*?)\(layer "F\.CrtYd"\)',
                       lambda m: f'(fp_rect (start {cy[0]} {cy[1]}) (end {cy[2]} {cy[3]}){m[2]}(layer "F.CrtYd")', t, flags=re.S)
        assert k == 1
        t = t.replace('Courtyard 23.5 mm wide: the D40 hand space between plugs, as the XT60PW-F.',
                      'Logic-board copy: courtyard = body outline + 0.25 mm, as the logic XT60 footprints were; the D40 hand space between plugs is checked body to body (8 mm, logic/verify.py), and the 23.5 mm hand-space courtyard of the power-board copies cannot fit beside the fixed H_LOGIC_HS_M3_6 hole.')
        for d in (E/'logic/lib.pretty', E/'tools/out/logic/lib.pretty', E/'layout/logic/passA/lib.pretty'):
            if d.exists(): (d / f'{n}.kicad_mod').write_text(t); print('footprint', d / f'{n}.kicad_mod')

if __name__ == '__main__':
    main()
