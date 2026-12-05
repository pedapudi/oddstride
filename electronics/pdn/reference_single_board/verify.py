#!/usr/bin/env python3
"""Recompute the power board from parts.csv. Run: python3 verify.py  (needs KiCad's pcbnew). Exit code 1 if any check fails.

Datasheet numbers sit next to each check. A check that depends on an unmeasured value says so in its name."""
import csv, math, os, re, sys, itertools
import pcbnew
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__))
rd=lambda f:list(csv.DictReader(open(f'{HERE}/{f}')))
parts=rd('parts.csv'); nets=rd('netlist.csv'); P={p['ref']:p for p in parts}
bad=0; opens=[]
def openitem(t): opens.append(t); print('OPEN '+t)
def ck(name,v,lo=None,hi=None):
    global bad
    ok=math.isfinite(v) and (lo is None or v>=lo) and (hi is None or v<=hi)
    bad+=not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {v:.4g}"+(f"  [{lo if lo is not None else ''} .. {hi if hi is not None else ''}]"))
def flag(name,cond,detail=''):
    global bad
    bad+=not cond; print(f"{'ok  ' if cond else 'FAIL'} {name} {detail}")
def val(ref):
    s=P[ref]['value'].replace('ohm','').replace(',','')
    m=re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?',s); x=float(m[1])
    return x*{'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'M':1e6,None:1}[m[2]]
R=val; C=val
TOL=0.01
def lohi(f,*rs):
    """range of f over +/-1% resistors"""
    v=[f(*[r*(1+s*TOL) for r,s in zip(rs,sg)]) for sg in itertools.product((-1,1),repeat=len(rs))]
    return min(v),max(v)
# ---------- 1 structure
ref_pads={}
for n in nets: ref_pads.setdefault(n['ref'],{})[n['pad']]=n['net']
for p in parts:
    lib,nm=p['footprint'].split(':'); d=f'{HERE}/lib.pretty' if lib=='board' else f'/usr/share/kicad/footprints/{lib}.pretty'
    f=pcbnew.FootprintLoad(d,nm)
    if not f: flag('footprint',False,p['ref']+' '+p['footprint']); continue
    real={q.GetNumber() for q in f.Pads()}   # '' = unplated holes or nothing else
    bad_un=[1 for q in f.Pads() if not q.GetNumber() and q.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH]
    if bad_un: flag('unnumbered pad that is not a hole',False,p['ref'])
    if ref_pads.get(p['ref'],{}).get(''): flag('hole row has a net',False,p['ref'])
    if real!=set(ref_pads.get(p['ref'],{})): flag('pads',False,f"{p['ref']} {real^set(ref_pads.get(p['ref'],{}))}")
dup=[k for k,v in Counter((n['ref'],n['pad']) for n in nets).items() if v>1]
flag('each pad listed exactly once',not dup,f'{len(parts)} parts, {len(nets)} pads {dup}')
flag('no netlist row for an unknown part',not(set(ref_pads)-set(P)))
flag('no duplicate refs',len(P)==len(parts))
cnt=Counter(n['net'] for n in nets if n['net'])
single=[k for k,v in cnt.items() if v==1 ]
flag('no single-pin nets',not single,str(single))
TRI={'U_ISO_12V'}
openitem('parts the design needs but the factory cannot fit today: '+', '.join(sorted(r for r in TRI if P[r]['populate']=='0')))
flag('every fitted part has an LCSC code',all(p['lcsc'] for p in parts if p['populate']=='1'))
flag('no orphan LCSC class',all(p['class'] in('Basic','Preferred','Extended','none') for p in parts))
# ---------- 2 isolation: no part may join the two sides except the named ones
LG='LOGIC_GND'; G='PWR_GND'
LS={LG,'+12V_LOGIC','+12V_USBC','USBC_EN','USBC_DVDT','USBC_ILM','FAN_EN','FAN1_ILM','FAN2_ILM','FAN1_12V','FAN2_12V','PDN_ISO_3V3_IN','PDN_ISO_I2C_SDA','PDN_ISO_I2C_SCL','FAN1_DRV','FAN2_DRV','FAN1_B','FAN2_B','ISO_TRIM_NODE'}|{n['net'] for n in nets if n['net'].startswith(('NOCTUA','PDN_PD'))}
ALLOW={'U_PDN_I2C_ISO','U_ISO_12V','C_PE_YCAP','H_HEATSINK_M3_1','H_HEATSINK_M3_2','H_HEATSINK_M3_3','H_HEATSINK_M3_4'}
cross=[]
for r,pd in ref_pads.items():
    s={x for x in pd.values() if x}
    if r in ALLOW: continue
    if s&LS and s-LS: cross.append((r,s-LS))
flag('isolation crossings only through named parts',not cross,str(cross[:4]))
# ---------- 3 ranges
VB_LO,VB_HI=30.0,58.8; V14LIM=57.5; MOT=60.0
SURGE=75.0   # energy estimate below
print('-- undervoltage, two modes')
Vz=1; 
def loopV(rbot,vu=2.5,isrc=0):   # battery voltage at which UVLO node = vu
    r1=R('R_LOOP_1')+R('R_LOOP_2'); rw=R('R_LOOP_WET'); rs=R('R_UV_SER'); i=vu/rbot+isrc
    L=vu+i*rs; return L+(i+L/rw)*r1
def par(a,b): return a*b/(a+b)
VR=(2.5*.995,2.5*1.005); OFFC=.009
for nm,rb in (('10S',R('R_UV_BOT')),('14S',par(R('R_UV_BOT'),R('R_UV_14S')))):
    def th(load,rbx,vr,k1):     # battery voltage where the UV node equals the reference
        r1=(R('R_LOOP_1')+R('R_LOOP_2'))*k1; rw=par(par(R('R_LOOP_WET')*(2-k1),R('R_ARM_PD')),load); i=vr/rbx; L=vr+i*R('R_UV_SER')*k1; return L+(i+L/rw)*r1
    f=[th(1.1e6,rb*a,r+o,k) for a in(.99,1.01) for r in VR for o in(-OFFC,OFFC) for k in(.99,1.01)]
    g=[th(R('R_DONE')*.99,rb*a,r+o,k) for a in(.99,1.01) for r in VR for o in(-OFFC,OFFC) for k in(.99,1.01)]
    if nm=='10S':
        f10=min(f); ck('10S cutoff while running, low end',min(f),26.0); ck('10S cutoff high end must allow 30 V to run',max(f),None,30.0); ck('10S must start by 33 V',max(g),None,33.0)
    else:
        ck('14S cutoff while running, low end (2.8 V/cell = 39.2)',min(f),39.2); ck('14S start level, low end, above a full 10S pair (42.0)',min(g),42.0)
L58=58.8*par(R('R_LOOP_WET'),R('R_UV_SER')+par(R('R_UV_BOT'),R('R_UV_14S')))/(R('R_LOOP_1')+R('R_LOOP_2')+par(R('R_LOOP_WET'),R('R_UV_SER')+par(R('R_UV_BOT'),R('R_UV_14S'))))
ck('LOOP node before clamp (15 V zener clamps)',L58,None,20); ck('loop resistor heat each at 58.8 V shorted (mW, 0603 limit 100)',(58.8/ (R('R_LOOP_1')+R('R_LOOP_2')))**2*R('R_LOOP_1')*1e3,None,100)
ck('contact wetting current at 30 V (mA)',30/(R('R_LOOP_1')+R('R_LOOP_2')+par(R('R_LOOP_WET'),34e3))*1e3,0.5)
print('-- midpoint window')
T=R('R_VW_T1')+R('R_VW_T2')+R('R_VW_T3')+R('R_VW_M')+R('R_VW_B'); k=R('R_MID_B')/(R('R_MID_T')+R('R_MID_B'))
lo=R('R_VW_B')/T/k; hi=(R('R_VW_B')+R('R_VW_M'))/T/k
print(f'   midpoint window {lo:.4f} .. {hi:.4f} of the total')
v10=f10
mids=['R_VW_T1','R_VW_T2','R_VW_T3','R_VW_M','R_VW_B','R_MID_T','R_MID_B']
tolof=lambda r:.001 if '0.1%' in P[r]['value'] else TOL
lows=[];highs=[]
for sg in itertools.product((-1,1),repeat=7):
    t1,t2_,t3,m,bb_,mt,mb=[R(r)*(1+x*tolof(r)) for r,x in zip(mids,sg)]; t=t1+t2_+t3; kk=mb/(mt+mb)
    lows.append((bb_/(t+m+bb_)*v10-.009)/kk); highs.append(((bb_+m)/(t+m+bb_)*v10+.009)/kk)
ck('weak lower pack at the 10S cutoff, worst corner (V; 2.5 V/cell = 12.5)',min(lows),12.5)
ck('weak upper pack at the 10S cutoff, worst corner (V)',v10-max(highs),12.5)
openitem('no maker cutoff voltage is published for FORGE; 2.5 V/cell is an assumption')
print('-- overvoltage')
ov=lambda a,b:2.5*(a+b)/b
l,h=lohi(ov,R('R_OV_TOP'),R('R_OV_BOT')); ck('over-voltage trip low end (above a full 14S 58.8)',l*(.995-.0036),58.8); ck('over-voltage trip high end (switch chip rated 80)',h*(1.005+.0036),None,80)
print('-- main switch')
Rs=R('R_SHUNT'); ri=R('R_HS_ISCP'); vmin=13.7e-6*(ri*.99+600); vmax=17.6e-6*(ri*1.01+600)
ck('short-circuit trip low end (A) above the 84 A burst',vmin/(Rs*1.01),84); ck('short-circuit trip high end (A; FET pulse 1200)',vmax/(Rs*.99),None,1200)
io=11.9*R('R_HS_SET')/(Rs*R('R_HS_IWRN')); ck('default overcurrent trip low end (A): must allow 60 A (D21)',io*.954/1.02,60); io2=11.9*R('R_HS_SET')/(Rs*par(R('R_HS_IWRN'),R('R_HS_IWRN2'))); ck('jumper-closed trip low end (A), 60 A x1.3',io2*.954/1.02,78); ck('jumper-closed trip high end (A) below the 100 A fuse',io2*1.03*1.02,None,100)
ck('shunt heat at 60 A (W; 6 W part, half is the target)',60**2*Rs,None,3); ck('fuse current allowed (100 A x 0.75) vs 60 A',75,60)
ck('boost capacitor, -20 %, vs all gate charge (nF; datasheet eq. 4: main 2x211 nC + precharge FET 195 nC)',C('C_HS_BST')*.8*1e9,2*211+195); ck('boost charge time (s; 8.1 V at 80 uA) inside the shortest re-arm wait',C('C_HS_BST')*1.2*8.1/80e-6,None,R('R_CW_T')*C('C_WIN')*.8*math.log(2)*.8)
openitem('60 A copper and via heat is not simulated; needs the layout')
print('-- precharge: see sim.py for the runs (spice)')
ck('wait before the window can re-open (s)',R('R_CW_T')*C('C_WIN')*.8*math.log(2)*.8,3)
NP=sum(x.startswith('R_PCH_') for x in P); Rpc=10/NP
tw_min=R('R_CW_DIS')*.99*C('C_WIN')*.7*math.log(2)*.97
ck('precharge tau at 4 mF x4 vs window min (s)',Rpc*1.1*4e-3*4,None,tw_min)
openitem('precharge resistor pulse power is above any published test of that part; bench test it')
openitem('FET heat figures use one FET carrying all the current and a modeled short; bench test it')
print('-- gates')
for nm,vgs in (('precharge P-FET gate at 75 V surge',75*47/197),): ck(nm+' (V, limit 20)',vgs,None,20)
ck('precharge P-FET gate at 30 V',30*47/197,6.0)
print('-- chopper')
tb=R('R_CB_T1')+R('R_CB_T2'); bb=R('R_CB_B'); ta=R('R_CR_T'); ba=R('R_CR_B')
def ratio(a,b,c,d): return (b/(a+b)) and (d/(c+d))/(b/(a+b))
rlo,rhi=1e9,0
TP=.001   # 0.1 % on the four named legs, 1 % on the small series part
flag('chopper legs are 0.1 %',all('0.1%' in P[x]['value'] for x in('R_CB_T1','R_CB_B','R_CR_T','R_CR_B')))
for s in itertools.product((-1,1),repeat=5):
    tt=R('R_CB_T1')*(1+s[0]*TP)+R('R_CB_T2')*(1+s[1]*TOL); bb1=bb*(1+s[2]*TP); t2=ta*(1+s[3]*TP); b2=ba*(1+s[4]*TP)
    x=(b2/(t2+b2))/(bb1/(tt+bb1)); rlo=min(rlo,x); rhi=max(rhi,x)
kr=ba/(ta+ba); OFF=lambda vb:.009/(vb*kr)   # LM393 9 mV over 0-70 C, at the real sense voltage
hys=14.3*(par(tb,bb)/(R('R_CHOP_HYS')))*(tb+bb)/bb
print(f'   chopper turn-on = battery x ({rlo:.4f} .. {rhi:.4f}); hysteresis {hys:.2f} V')
ck('lowest turn-on above battery at 30 V (V) beats hysteresis',30*(rlo-OFF(30)-1)-hys,0.0)
ck('highest turn-on for a 10S pair at 42 V',42*(rhi+OFF(42)),None,MOT-1)
ck(f'highest turn-on, 14S charge limit {V14LIM} V (motor limit {MOT})',V14LIM*(rhi+OFF(V14LIM)),None,MOT-0.4)
openitem(f'14S charged to 58.8 V: chopper may wait until {58.8*(rhi+OFF(58.8)):.2f} V, against the {MOT} V motor limit')
ck('brake current at 2.2 ohm and 58.8 V (A)',58.8/2.2,None,30)
ck('brake fuse 30 A x0.75 vs current at 42 V/2.2 ohm',30*.75-42/2.2,0)
Vz_=15.8; ck('chopper supply for the gate (V)',Vz_-.7,10,18)
print('-- 5 V, CAN and isolator')
f5=lambda t,b,v=1.225:v*(1+t/b); 
lo5=min(f5(R('R_B5_T')*a,R('R_B5_B')*b,v) for a in(.99,1.01) for b in(.99,1.01) for v in(1.2,1.25)); hi5=max(f5(R('R_B5_T')*a,R('R_B5_B')*b,v) for a in(.99,1.01) for b in(.99,1.01) for v in(1.2,1.25))
ck('5 V rail low',lo5,4.75); ck('5 V rail high',hi5,None,5.35)
import csv as _c
LP=list(_c.DictReader(open(f'{HERE}/../logic/parts.csv'))); NCAN=sum(x['mpn'].startswith('ISO1042') and x['populate']=='1' for x in LP)
ICAN=NCAN*.0734   # 73.4 mA each, all dominant, logic/CHANGES.md
ck('CAN chips on the logic board (both boards agree: 5)',NCAN,5,5)
ck('CAN 5 V at our connector (V; logic board asks 4.75)',lo5-ICAN*.135,4.75); ck('CAN 5 V at the far end, all dominant (V)',lo5-ICAN*(.135+.063+.064)-.05,4.5)
RL=R('R_CAN5_SET')/1e3; ilo=25230/(RL*1.01)**1.016; ihi=22980/(RL*.99)**.94
ck('CAN branch limit low end vs load x1.1 (mA)',ilo,ICAN*1.1*1e3); ck('CAN limit high end + 65 mA local vs LM5017 0.6 A (mA)',ihi+65,None,600)
ck('LM5017 on-time at 58.8 V (ns, min 100)',9e-11*R('R_RON')/58.8*1e9,100)
ck('LM5017 inductor peak at 0.6 A, 100 uH (A)',.6+(5.06*(1-5.06/58.8)/(100e-6*5.06/(9e-11*R('R_RON')))/2),None,1.3)
print('-- USB-C and the 12 V budget')
flag('the 24 V supply and its net are gone',not any('24V' in x['net'] or 'ISO24' in x['ref'] for x in nets))
for k in '12':
    pd=ref_pads[f'U_PDN_PD_{k}']; jc=ref_pads[f'J_PDN_USBC_PD_{k}']
    flag(f'USB-C port {k}: power-share pin tied low',pd['20']==LG)
    flag(f'USB-C port {k}: power, ground and shell reach logic ground only, never motor ground',pd['1']=='+12V_USBC' and pd['2']==LG and pd['17']==LG and G not in pd.values() and G not in jc.values() and jc['S1']==jc['A1']==pd['22'] and ref_pads[f'R_PD{k}_CS']=={'1':pd['22'],'2':LG})
ck('USB-C chip input (V; 4.8 to 36)',12*1.1,4.8,36)
import re as _re
LCH=open(f'{HERE}/../logic/CHANGES.md').read(); _m=[_re.search(p,LCH) for p in (r'12 V for logic, worst case \| ([\d.]+) A',r'12 V for the Jetson \| ([\d.]+) A')]
flag('logic board amps found in its own file',all(_m)); ILOG=sum(float(x[1]) for x in _m) if all(_m) else 99.0; print(f'   logic board maximum: {ILOG:.2f} A')
# --- D16: both fans at 3 A each, on their own limits, never behind the USB-C limit. Traced from the netlist, not from part names.
IBR,IOCP=25.0,26.0          # Murata MPQ0125V3NBC: 25 A rated, shuts off (latched) somewhere from 26 to 34 A
flag('the 12 V supply is the part these numbers belong to',P['U_ISO_12V']['mpn']=='MPQ0125V3NBC',P['U_ISO_12V']['mpn'])
def limiter(net):           # the electronic fuse whose output is this net: (ref, input net, min A, max A)
    for r,pd in ref_pads.items():
        if P[r]['mpn']=='TPS259470ARPWR' and pd['6']==net and net:
            rs=[q for q,d in ref_pads.items() if q!=r and d.get('1')==pd['9'] and d.get('2')==LG]
            i0=3334/R(rs[0]) if rs else 0
            return r,pd['5'],i0*.889/1.01,i0*1.088/.99   # datasheet rows 549 and 750 ohm: -11.1 % and +8.8 %, resistor 1 %
    return None,None,0,0
fans=[ref_pads[f'J_PDN_NOCTUA_FAN_{k}']['2'] for k in '12']; usb=[ref_pads[f'U_PDN_PD_{k}']['1'] for k in '12']
FL=[limiter(x) for x in fans]; UL=limiter(usb[0])
flag('D16: each fan has its own limit (one bad fan cannot stop the other)',fans[0]!=fans[1] and all(x[0] for x in FL) and FL[0][0]!=FL[1][0],str(fans))
flag('D16: USB-C and fans do not share a limit',not(set(fans)&set(usb)) and UL[0] not in {x[0] for x in FL} and usb[0]==usb[1],str((fans,usb)))
flag('D16: fan limits are fed straight from the 12 V supply, not from the USB-C branch',all(x[1]==ref_pads['U_ISO_12V']['8'] for x in FL),str([x[1] for x in FL]))
flag('USB-C has its own limit, fed straight from the 12 V supply',bool(UL[0]) and UL[1]==ref_pads['U_ISO_12V']['8'],str(UL))
en=lambda r: ref_pads[r]['1'] if r else None
flag('fan and USB-C limits have separate on/off pins',en(UL[0])not in [en(x[0]) for x in FL])
for k,x in enumerate(FL,1): ck(f'D16: fan {k} limit, lowest (A); needs 3 A',x[2],3.0); ck(f'fan {k} limit, highest (A); part rated 5.5',x[3],None,5.5)
ck('D16: two 3 A fans plus logic board maximum (A) fit the supply rating',ILOG+6.0,None,IBR)
ck('D16: logic maximum + two 3 A fans + USB-C limit, highest (A)',ILOG+6.0+UL[3],None,IBR)
ck('one faulty fan at its limit, all else at maximum (A); supply may shut off from 26',ILOG+max(x[3] for x in FL)+3+UL[3],None,IOCP)
openitem(f'BOTH fans faulty at once with all else at maximum: {ILOG+sum(x[3] for x in FL)+UL[3]:.1f} A, over the 26 A where the supply may shut off')
# --- D24: the ports may offer only what their branch can always deliver. A chip with no recorded programming offers its factory 60 W.
def offer(r):
    m=_re.search(r'program once: (.*), all others off',P[r]['value']); return max(float(a)*float(b) for a,b in _re.findall(r'(\d+)V ([\d.]+)A',m[1])) if m else 60.0
OFF=[offer(f'U_PDN_PD_{k}') for k in '12']; print('   USB-C offered per port (W):',[round(x,2) for x in OFF])
SURE=UL[2]*(11.76-UL[2]*.065)*.90    # lowest limit, lowest 12 V, hot eFuse, 90 % (datasheet p13 chart: about 94 %)
ck('D24: sum offered by both USB-C ports (W); owner limit 27',sum(OFF),None,27)
ck('D24: sum offered by both USB-C ports (W), against what the branch can always deliver',sum(OFF),None,SURE)
for k in '12':
    pd=ref_pads[f'U_PDN_PD_{k}']; jc=ref_pads[f'J_PDN_USBC_PD_{k}']; t=[d for q,d in ref_pads.items()]
    flag(f'USB-C port {k}: off as delivered (bridged jumper holds EN low until the chip is programmed)',bool(pd['13']) and ref_pads.get(f'JP_PD{k}_OFF')=={'1':pd['13'],'2':LG} and 'Bridged' in P[f'JP_PD{k}_OFF']['footprint'])
    flag(f'USB-C port {k}: chip can be programmed (two test pads, weak pull-downs)',all(any(d=={'1':pd[n]} for q,d in ref_pads.items() if q.startswith('TP_')) and any(d=={'1':pd[n],'2':LG} and R(q)>=47e3 for q,d in ref_pads.items() if q.startswith('R_')) for n in ('9','10')))
    flag(f'USB-C port {k}: old-charger wires are open, so no fast-charge request can raise the voltage',not any(jc[x] for x in('A6','B6','A7','B7')) and not pd['5'] and not pd['6'])
openitem('USB-C chips must be programmed once (MPS tool, password, 12 V). Unprogrammed chips offer 60 W. This file cannot see inside a chip: read every chip back, then cut its jumper')
ck('USB-C limit, highest (A); part rated 5.5',UL[3],None,5.5)
for r in sorted({x[0] for x in FL+[UL] if x[0]}):
    e=ref_pads[r]['1']; t=next((q for q,d in ref_pads.items() if d.get('2')==e and d.get('1')==ref_pads['U_ISO_12V']['8']),None); b=next((q for q,d in ref_pads.items() if d.get('1')==e and d.get('2')==LG and q.startswith('R_')),None)
    flag(f'{r} has an on/off divider',bool(t and b))
    if t and b: ck(f'{r} on/off pin at 12 V (V; 1.2 turns on, 6.5 max)',12*R(b)/(R(t)+R(b)),1.3,6); ck(f'{r} turns off below (V)',1.183*.97*(R(t)+R(b))/R(b),None,9)
COUT=[C(q) for q,d in ref_pads.items() if d.get('1')=='+12V_LOGIC' and d.get('2')==LG and q.startswith('C_') and C(q)>=200e-6]
ck('supply output capacitance, -20 % (uF; needs 470)',sum(COUT)*.8*1e6,470)
flag('supply turns on only when the master enable is high (Murata negative logic)',ref_pads.get('Q_ISO_ON')=={'1':'SYS_PWR_EN','2':G,'3':ref_pads['U_ISO_12V']['2']})
openitem(f'no hard limit covers the whole 12 V supply: only fans and USB-C are limited. The logic board ({ILOG:.2f} A by its own file, Jetson fuse 15 A) is not. A short there can shut the supply off until power is cycled')
openitem('Murata supply: seller stock is from an aggregator page, not the seller; its input needs 220 uF nominal and the fitted 220 uF is -20 %')
openitem('the supply turns off and stays off above 26-34 A; a logic-board short could trip it. Trip time is not published; bench test it')
openitem('about 19-21 W of heat at full load (93 to 94 % efficient). At 40 C and 48 V the datasheet allows about 236 W at 100 LFM and 300 W at 400 LFM with baseplate; no air or metal path is designed')
openitem('USB-C shedding and electronic-fuse heat are not simulated; bench test')
openitem('right-angle plug pads: XT60PW-F has no maker board layout; XT30 CAN hole order (H or L) is not verified; check the first parts')
ck('fan PWM base drive x minimum gain 25 (mA) vs 5 mA fan pull-up',((3.0-.9)/R('R_FAN_B_1')-.9/R('R_FAN_BPD_1'))*25*1e3,5)
ck('F_AUX at 28 V: everything in the budget at 93 %, plus 5 V supply (A)',(ILOG+6+UL[3])*12/.93/28+3/28,None,15)
openitem('a supply overload of 26 to 34 A would draw up to 15.7 A at 28 V through F_AUX (15 A); not prevented')
print('-- surge: energy of 1 uH cable at 131 A into the bus ceramics')
Cc=4*4.7e-6*.5; v0=58.8; e=.5*1e-6*131**2
vpk=math.sqrt(v0**2+2*e/Cc); ck('hot-plug / breaker peak, ceramics only, INA237 85 V and LM5069 100 V',vpk,None,85)
ck('LM5050 and FET rating against that peak (V)',100-vpk,10)
ck('LM5017 and Mornsun limits (100 and 80) against ceramics-only estimate',80-vpk,0)
print('-- power board against logic board')
LN=list(_c.DictReader(open(f'{HERE}/../logic/netlist.csv'))); a={x['pad']:x['net'] for x in LN if x['ref']=='J_CAN_BRIDGE_OUT'}; b={x['pad']:x['net'] for x in nets if x['ref']=='J_CAN_BRIDGE_IN'}
norm=lambda s:s.replace('_OUT','').replace('_PDN','')
flag('CAN cable pins 1-8 match on both boards',all(norm(a[str(i)])==norm(b[str(i)]) for i in range(1,9)),str([(i,a[str(i)],b[str(i)]) for i in range(1,9) if norm(a[str(i)])!=norm(b[str(i)])]))
flag('CAN cable pin 9 is 5 V and pin 10 is ground on both',a['9']=='+5V_CAN_ISO_BUS' and b['9']=='CAN_5V' and a['10']=='CAN_ISO_GND' and b['10']=='PWR_GND')
t={x['pad']:x['net'] for x in nets if x['ref']=='J_PDN_TELEM_QWIIC'}; tl={x['pad']:x['net'] for x in LN if x['ref']=='J_QWIIC_SUP_PDN'}
flag('telemetry plug order matches',(t['1'],t['2'],t['3'],t['4'])==('LOGIC_GND','PDN_ISO_3V3_IN','PDN_ISO_I2C_SDA','PDN_ISO_I2C_SCL') and (tl['1'],tl['2'][:8],tl['3'][-3:],tl['4'][-3:])==('LOGIC_GND','XIAO_SUP','SDA','SCL'))
i2={x['pad']:x['net'] for x in nets if x['ref']=='U_PDN_I2C_ISO'}
flag('isolator side A faces the logic board, side B the primary chips',i2['2']=='PDN_ISO_I2C_SDA' and i2['7']=='PDN_PRI_I2C_SDA')
flag('logic board has no second isolator on that link',not any('IS3020' in x['mpn'] or 'ISO15' in x['mpn'] for x in LP))
umb=[x for x in LN if x['ref']=='J_UMBILICAL_LOGIC_XT60' and x['pad']=='1'][0]['net']; flag('12 V plug pin 1 is +12 V on both',umb=='+12V_LOGIC' and [x['net'] for x in nets if x['ref']=='J_UMBILICAL_PDN_XT60' and x['pad']=='1']==['+12V_LOGIC'])
print('-- ratings file')
sw={r for r in P if r.startswith(('Q_','SW_','F_','J_ESTOP','J_MASTER','J_BAT','J_LIMB','J_BRAKE','J_UMBILICAL')) and r not in('J_BAT_QS8','J_BAT_MID')}
rows={x['ref']:x for x in rd('switch_ratings.csv')}
miss=[r for r in sw if r not in rows]; flag('every switch, fuse and main connector has a row',not miss,str(miss))
fail=[r for r,x in rows.items() if x['result']=='FAIL']; flag('no row fails its absolute limit',not fail,str(fail))
low=[(r,x['margin'],x['target']) for r,x in rows.items() if x['result']=='BELOW_TARGET']
for g in sorted({(r.rstrip('0123456789_'),m,t_) for r,m,t_ in low}): openitem(f'margin below D3 target: {g[0]} {g[1]}x, target {g[2]}x')
for r,x in rows.items():
    if float(x['i_cont_a'])<=0: flag('row has a current',False,r); continue
    mg=float(x['rating_a'])/float(x['i_cont_a']); want='FAIL' if float(x['v_max_v'])>float(x['rating_v']) or mg<1 else 'PASS' if mg>=float(x['target']) else 'BELOW_TARGET'
    if want!=x['result']: flag('rating recompute',False,r)
    if abs(mg-float(x['margin']))>.011: flag('margin arithmetic',False,r)
    if float(x['target'])!={'contact':2,'fet':1.5,'connector':2,'fuse':1,'signal':1.5}[x['kind']]: flag('target is the D3 target',False,r)
print(f'RESULT',('checks pass' if not bad else f'{bad} FAILED'),f'; {len(opens)} OPEN items not proven')
sys.exit(bool(bad))
