#!/usr/bin/env python3
"""Check the two power boards against each other. Run: python3 cross_check.py [board1_dir board2_dir]. Exit 1 on any fault."""
import csv,os,sys
H=os.path.dirname(os.path.abspath(__file__)); A,B=(sys.argv[1:3]+[H,os.path.join(H,'..','pdn2')])[:2] if len(sys.argv)>2 else (H,os.path.join(H,'..','pdn2'))
rd=lambda d,f:list(csv.DictReader(open(os.path.join(d,f))))
bad=0
def flag(n,c,d=''):
    global bad; bad+=not c; print(('ok  ' if c else 'FAIL'),n,d)
PA,PB=({p['ref']:p for p in rd(d,'parts.csv')} for d in (A,B)); NA,NB=({(n['ref'],n['pad']):n['net'] for n in rd(d,'netlist.csv')} for d in (A,B))
la={p:n for (r,p),n in NA.items() if r=='J_LINK' and p}; lb={p:n for (r,p),n in NB.items() if r=='J_LINK' and p}
flag('both boards have the same 16-pin link plug',PA.get('J_LINK',{}).get('lcsc')==PB.get('J_LINK',{}).get('lcsc')!=None and PA['J_LINK']['footprint']==PB['J_LINK']['footprint'] and sorted(la)==sorted(lb)==sorted(map(str,range(1,17))))
loop={'ESTOP_LOOP_A','ESTOP_LOOP_L'}
mis=[(k,la[k],lb.get(k)) for k in la if not (la[k]==lb.get(k) or (la[k] in loop and lb.get(k)=='LINK_LOOP'))]
flag('same net on the same pin (straight cable)',not mis,str(mis))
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
flag('AUX_EN: on board 1 only the soft-start parts and the link, on board 2 only the supply transistor and its pull-down',pads(NA,'AUX_EN')==['D_AUX_OFF','J_LINK','Q_PCOFF','R_AUX_EN'] and pads(NB,'AUX_EN')==['J_LINK','Q_BRICK','R_BRICK_PD'])
flag('board 2 cannot feed 5 V or battery back: its battery net only meets the supply and its input capacitor',pads(NB,'VBAT_AUX')==['C_ISO12_IN','J_LINK','J_LINK','J_LINK','J_LINK','J_LINK','U_ISO_12V'])
bn=('U_PDN_I2C_ISO','7'); flag('data wires reach the isolator primary side',NB.get(bn)=='PDN_PRI_I2C_SDA' and NB.get(('U_PDN_I2C_ISO','6'))=='PDN_PRI_I2C_SCL')
print('RESULT','cross-board checks pass' if not bad else f'{bad} FAILED'); sys.exit(bool(bad))
