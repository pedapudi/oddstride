#!/usr/bin/env python3
"""Check the two power boards against each other. Run: python3 cross_check.py [board1_dir board2_dir]. Exit 1 on any fault."""
import csv,os,re,sys
H=os.path.dirname(os.path.abspath(__file__)); A,B=(sys.argv[1:3]+[H,os.path.join(H,'..','pdn2')])[:2] if len(sys.argv)>2 else (H,os.path.join(H,'..','pdn2'))
rd=lambda d,f:list(csv.DictReader(open(os.path.join(d,f))))
sys.path.insert(0,H); from hand_fit import listed as hand_listed, fitted   # parts the owner solders (HAND-FIT.md) count as fitted
bad=0
def flag(n,c,d=''):
    global bad; bad+=not c; print(('ok  ' if c else 'FAIL'),n,d)
PA,PB=({p['ref']:p for p in rd(d,'parts.csv')} for d in (A,B)); HAND_B=hand_listed(B); NA,NB=({(n['ref'],n['pad']):n['net'] for n in rd(d,'netlist.csv')} for d in (A,B))
# D102 link: XT30(2+2) J_LINK_PWR (keys P1-P4) and JST GH 5 J_LINK_SIG (keys S1-S5), the same parts on both boards.
link=lambda N:{**{'P'+p:n for (r,p),n in N.items() if r=='J_LINK_PWR' and p},**{'S'+p:n for (r,p),n in N.items() if r=='J_LINK_SIG' and p and p!='MP'}}
la,lb=link(NA),link(NB)
flag('both boards have the same two link plugs',all(PA.get(r,{}).get('lcsc')==PB.get(r,{}).get('lcsc')!=None and PA[r]['footprint']==PB[r]['footprint'] for r in ('J_LINK_PWR','J_LINK_SIG')) and sorted(la)==sorted(lb)==['P1','P2','P3','P4','S1','S2','S3','S4','S5'])
loop={'ESTOP_LOOP_A','ESTOP_LOOP_L'}
paired = {'P2': ('PWR_GND', 'GND'), 'S2': ('PWR_GND', 'GND'),
          'P3': ('ESTOP_LOOP_L', 'LINK_LOOP'), 'P4': ('ESTOP_LOOP_A', 'LINK_LOOP')}
mis = [(pin, name, lb.get(pin)) for pin, name in la.items()
       if (name, lb.get(pin)) != paired.get(pin, (name, name))]
flag('D81, D102: same net on the same pin, including the power return and the signal ground', not mis, str(mis))
flag('loop pins are two different nets on board 1 and one wire on board 2',{la.get('P3'),la.get('P4')}==loop and lb.get('P3')==lb.get('P4')=='LINK_LOOP')
flag('one battery and one return contact on the power plug',la.get('P1')=='VBAT_AUX' and la.get('P2')=='PWR_GND' and list(la.values()).count('VBAT_AUX')==1)
# Contact neighbours. XT30(2+2): the two power contacts side by side, the two signal contacts beside the minus
# contact (P2), one behind the other. GH 5: one row.
adj={'P1':{'P2'},'P2':{'P1','P3','P4'},'P3':{'P2','P4'},'P4':{'P2','P3'},**{f'S{k}':{f'S{k-1}',f'S{k+1}'}&{f'S{m}' for m in range(1,6)} for k in range(1,6)}}
flag('battery pins touch only battery or ground pins',all(la.get(b) in ('VBAT_AUX','PWR_GND') for a in adj if la.get(a)=='VBAT_AUX' for b in adj[a]))
flag('loop pins touch only loop or ground pins',all(la.get(b) in loop|{'PWR_GND'} for a in ('P3','P4') for b in adj[a]))
flag('D102: AUX_EN touches only ground (a short to 5 V or a pulled-up bus line would back-feed SYS_PWR_EN through D_AUX_OFF)',all(la.get(b)=='PWR_GND' for a in adj if la.get(a)=='AUX_EN' for b in adj[a]))
g=lambda N:{n for n in N.values() if n}
log={'LOGIC_GND','+12V_LOGIC','+12V_SUP'}
flag('motor board has no logic-side net; no link wire is a logic-side net',not(g(NA)&log) and not(set(la.values())|set(lb.values()))&log)
flag('no net is on both boards except through the link',not((g(NA)&g(NB))-set(la.values())),str((g(NA)&g(NB))-set(la.values())))
pads=lambda N,x:sorted(r for (r,p),v in N.items() if v==x)
flag('every link net on board 2 has its source protected: battery through the fuse clips (F_AUX fuse fitted by hand)',NA.get(('XF_AUX_2','2'))=='VBAT_AUX' and NA.get(('XF_AUX_1','1'))=='VBAT_PROT' and not [r for (r,p),v in NA.items() if v=='VBAT_AUX' and r.startswith('J_') and r!='J_LINK_PWR'])
flag('5 V leaves board 1 only through the resistors',not[r for (r,p),v in NA.items() if v=='+5V_PRI' and r.startswith('J_LINK')] and pads(NA,'+5V_LINK')==['J_LINK_SIG','R_LINK5_2','R_LINK5_4','R_PDN_PRI_SCL_PU','R_PDN_PRI_SDA_PU'])
flag('D91: AUX_EN reaches only the link receiver on the computer board',
     pads(NA, 'AUX_EN') == ['D_AUX_OFF', 'J_LINK_SIG', 'R_AUX_EN']
     and pads(NB, 'AUX_EN') == ['J_LINK_SIG', 'R_BUCK_EN']
     and NB.get(('R_BUCK_EN', '1')) == 'AUX_EN'
     and NB.get(('R_BUCK_EN', '2')) == 'BUCK_EN')

# The input ceramics bypass the battery directly. The polymer reservoir
# returns through two damping resistors in series.
ceramics = {ref for ref, part in PB.items()
            if re.fullmatch(r'C_BUCK_HF_\d+', ref) and fitted(part, HAND_B)}
input_caps = ceramics | {'C_BUCK_HOT'}
battery_loads = ({('J_LINK_PWR', '1')}
                 | {(ref, '1') for ref in input_caps}
                 | {('C_BUCK_IN', '1'), ('Q_BUCK_HS', '5'), ('D_RAW_CLAMP', '2'), ('D_BUCK_VIN', '2'),
                    ('R_VBAT_UV_T', '1')})  # D107 removed the brake shed (R_BRAKE_T)
flag('D81: battery input reaches the buck, input bypass, voltage sense and clamp',
     {pad for pad, net in NB.items() if net == 'VBAT_AUX'} == battery_loads
     and len(ceramics) >= 7  # D107: seven input ceramics; their ripple rating is checked in pdn2/verify.py
     and all(NB.get((ref, '2')) == 'GND' for ref in input_caps)
     and NB.get(('C_BUCK_IN', '2')) == NB.get(('R_BUCK_DAMP_1', '1')) == 'BUCK_DAMP_LOW'
     and NB.get(('R_BUCK_DAMP_1', '2')) == NB.get(('R_BUCK_DAMP_2', '1')) == 'BUCK_DAMP_A'
     and NB.get(('R_BUCK_DAMP_2', '2')) == 'GND'
     and all(ref in PB and fitted(PB[ref], HAND_B)
             for ref in ('C_BUCK_HOT', 'C_BUCK_IN', 'R_BUCK_DAMP_1', 'R_BUCK_DAMP_2'))
     and all(NB.get(('Q_BUCK_HS', pin)) == 'BUCK_SW' for pin in ('1', '2', '3'))
     and NB.get(('D_RAW_CLAMP', '1')) == NB.get(('D_RAW_CLAMP', '3')) == 'BUCK_RAW'
     and NB.get(('D_BUCK_VIN', '1')) == 'BUCK_VIN_BIAS'
     and NB.get(('R_VBAT_UV_T', '2')) == 'VBAT_UV_SENSE')

flag('D81: link data wires reach the B side of the grounded level shifter',
     PB.get('U_LINK_I2C', {}).get('mpn') == 'TCA9517DR'
     and {pin: net for (ref, pin), net in NB.items() if ref == 'U_LINK_I2C'} ==
     {'1': '+3V3_TELEM', '2': 'PDN_I2C_SCL', '3': 'PDN_I2C_SDA', '4': 'GND',
      '5': '+5V_LINK', '6': 'PDN_PRI_I2C_SDA', '7': 'PDN_PRI_I2C_SCL', '8': '+5V_LINK'})
print('RESULT','cross-board checks pass' if not bad else f'{bad} FAILED'); sys.exit(bool(bad))
