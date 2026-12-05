#!/usr/bin/env python3
"""Check the two power boards against each other. Run: python3 cross_check.py [board1_dir board2_dir]. Exit 1 on any fault."""
import csv,os,re,sys
H=os.path.dirname(os.path.abspath(__file__)); A,B=(sys.argv[1:3]+[H,os.path.join(H,'..','pdn2')])[:2] if len(sys.argv)>2 else (H,os.path.join(H,'..','pdn2'))
rd=lambda d,f:list(csv.DictReader(open(os.path.join(d,f))))
bad=0
def flag(n,c,d=''):
    global bad; bad+=not c; print(('ok  ' if c else 'FAIL'),n,d)
PA,PB=({p['ref']:p for p in rd(d,'parts.csv')} for d in (A,B)); NA,NB=({(n['ref'],n['pad']):n['net'] for n in rd(d,'netlist.csv')} for d in (A,B))
la={p:n for (r,p),n in NA.items() if r=='J_LINK' and p}; lb={p:n for (r,p),n in NB.items() if r=='J_LINK' and p}
flag('both boards have the same 16-pin link plug',PA.get('J_LINK',{}).get('lcsc')==PB.get('J_LINK',{}).get('lcsc')!=None and PA['J_LINK']['footprint']==PB['J_LINK']['footprint'] and sorted(la)==sorted(lb)==sorted(map(str,range(1,17))))
loop={'ESTOP_LOOP_A','ESTOP_LOOP_L'}
ground_pins = {'4', '7', '11', '12', '15'}
paired = {**{pin: ('PWR_GND', 'GND') for pin in ground_pins},
          '8': ('ESTOP_LOOP_L', 'LINK_LOOP'), '16': ('ESTOP_LOOP_A', 'LINK_LOOP')}
mis = [(pin, name, lb.get(pin)) for pin, name in la.items()
       if (name, lb.get(pin)) != paired.get(pin, (name, name))]
flag('D81: same net on the same pin, including the five power ground contacts', not mis, str(mis))
flag('loop pins are two different nets on board 1 and one wire on board 2',{la.get('16'),la.get('8')}==loop and lb.get('16')==lb.get('8')=='LINK_LOOP')
n=lambda d,x:sum(v==x for v in d.values())
flag('five battery and five ground contacts',n(la,'VBAT_AUX')==n(la,'PWR_GND')==5)
# grid: pins 1..8 in one row, 9..16 in the other; nothing but ground may touch a battery pin
adj=lambda a:[b for b in range(1,17) if b!=a and max(abs((a-1)%8-(b-1)%8),abs((a-1)//8-(b-1)//8))==1]
t=[(a,b) for a in range(1,17) for b in adj(a) if la.get(str(a))=='VBAT_AUX' and la.get(str(b)) not in ('VBAT_AUX','PWR_GND')]
flag('battery pins touch only battery or ground pins',not t,str(t))
flag('loop pins touch only loop or ground pins',not [(a,b) for a in (8,16) for b in adj(a) if la.get(str(b)) not in loop|{'PWR_GND'}])
g=lambda N:{n for n in N.values() if n}
log={'LOGIC_GND','+12V_LOGIC','+12V_SUP'}
flag('motor board has no logic-side net; no link wire is a logic-side net',not(g(NA)&log) and not(set(la.values())|set(lb.values()))&log)
flag('no net is on both boards except through the link',not((g(NA)&g(NB))-set(la.values())),str((g(NA)&g(NB))-set(la.values())))
pads=lambda N,x:sorted(r for (r,p),v in N.items() if v==x)
flag('every link net on board 2 has its source protected: battery through the fuse clips (F_AUX fuse fitted by hand)',NA.get(('XF_AUX_2','2'))=='VBAT_AUX' and NA.get(('XF_AUX_1','1'))=='VBAT_PROT' and not [r for (r,p),v in NA.items() if v=='VBAT_AUX' and r.startswith('J_') and r!='J_LINK'])
flag('5 V leaves board 1 only through the resistors',not[r for (r,p),v in NA.items() if v=='+5V_PRI' and r=='J_LINK'] and pads(NA,'+5V_LINK')==['J_LINK','R_LINK5_2','R_LINK5_4','R_PDN_PRI_SCL_PU','R_PDN_PRI_SDA_PU'])
flag('D85: AUX_EN reaches only the link receiver on the computer board',
     pads(NA, 'AUX_EN') == ['D_AUX_OFF', 'J_LINK', 'Q_PCOFF', 'R_AUX_EN']
     and pads(NB, 'AUX_EN') == ['J_LINK', 'R_BUCK_EN']
     and NB.get(('R_BUCK_EN', '1')) == 'AUX_EN'
     and NB.get(('R_BUCK_EN', '2')) == 'BUCK_EN')

# The input ceramics bypass the battery directly. The polymer reservoir
# returns through two damping resistors in series.
ceramics = {ref for ref, part in PB.items()
            if re.fullmatch(r'C_BUCK_HF_\d+', ref) and part['populate'] == '1'}
input_caps = ceramics | {'C_BUCK_HOT'}
battery_loads = ({('J_LINK', pin) for pin in ('1', '2', '3', '9', '10')}
                 | {(ref, '1') for ref in input_caps}
                 | {('C_BUCK_IN', '1'), ('Q_BUCK_HS', '5'), ('D_RAW_CLAMP', '2'), ('D_BUCK_VIN', '2'),
                    ('R_VBAT_UV_T', '1'), ('R_BRAKE_T', '1')})
flag('D81: battery input reaches the buck, input bypass, voltage sense and clamp',
     {pad for pad, net in NB.items() if net == 'VBAT_AUX'} == battery_loads
     and len(ceramics) >= 15
     and all(NB.get((ref, '2')) == 'GND' for ref in input_caps)
     and NB.get(('C_BUCK_IN', '2')) == NB.get(('R_BUCK_DAMP_1', '1')) == 'BUCK_DAMP_LOW'
     and NB.get(('R_BUCK_DAMP_1', '2')) == NB.get(('R_BUCK_DAMP_2', '1')) == 'BUCK_DAMP_A'
     and NB.get(('R_BUCK_DAMP_2', '2')) == 'GND'
     and all(PB.get(ref, {}).get('populate') == '1'
             for ref in ('C_BUCK_HOT', 'C_BUCK_IN', 'R_BUCK_DAMP_1', 'R_BUCK_DAMP_2'))
     and all(NB.get(('Q_BUCK_HS', pin)) == 'BUCK_SW' for pin in ('1', '2', '3'))
     and NB.get(('D_RAW_CLAMP', '1')) == NB.get(('D_RAW_CLAMP', '3')) == 'BUCK_RAW'
     and NB.get(('D_BUCK_VIN', '1')) == 'BUCK_VIN_BIAS'
     and NB.get(('R_VBAT_UV_T', '2')) == 'VBAT_UV_SENSE'
     and NB.get(('R_BRAKE_T', '2')) == 'BRAKE_SENSE')

flag('D81: link data wires reach the B side of the grounded level shifter',
     PB.get('U_LINK_I2C', {}).get('mpn') == 'TCA9517DR'
     and {pin: net for (ref, pin), net in NB.items() if ref == 'U_LINK_I2C'} ==
     {'1': '+3V3_TELEM', '2': 'PDN_I2C_SCL', '3': 'PDN_I2C_SDA', '4': 'GND',
      '5': '+5V_LINK', '6': 'PDN_PRI_I2C_SDA', '7': 'PDN_PRI_I2C_SCL', '8': '+5V_LINK'})
print('RESULT','cross-board checks pass' if not bad else f'{bad} FAILED'); sys.exit(bool(bad))
