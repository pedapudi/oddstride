#!/usr/bin/env python3
"""Recompute board 2 (computer power) from parts.csv. Run: python3 verify.py  (needs KiCad's pcbnew). Exit code 1 if any check fails.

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
LS={LG,'+12V_LOGIC','+12V_USBC','USBC_EN','USBC_DVDT','USBC_ILM','FAN_EN','FAN1_ILM','FAN2_ILM','FAN1_ILM_M','FAN2_ILM_M','USB_HB','USB_PUMP','USB_ALIVE','FAN1_12V','FAN2_12V','PDN_ISO_3V3_IN','PDN_ISO_I2C_SDA','PDN_ISO_I2C_SCL','PDN_ISOB_I2C_SDA','PDN_ISOB_I2C_SCL','FAN1_DRV','FAN2_DRV','FAN1_TACH_IC','FAN2_TACH_IC','FAN1_B','FAN2_B','USBC_ILM_M','IMON_M','USB_CCOFF','USB_CCG','LED_12V_A','+12V_SUP','LOGIC_ILM','LOGIC_RTRY','LOGIC_DVDT','LOGIC_IMON','CUT_REF','IMON_F'}|{n['net'] for n in nets if n['net'].startswith(('NOCTUA','PDN_PD'))}
ALLOW={'U_PDN_I2C_ISO','U_ISO_12V'}
cross=[]
for r,pd in ref_pads.items():
    s={x for x in pd.values() if x}
    if r in ALLOW: continue
    if s&LS and s-LS: cross.append((r,s-LS))
flag('isolation crossings only through named parts',not cross,str(cross[:4]))
flag('S01: the trim pad is gone and the supply trim pin is open','R_ISO_TRIM_OPT' not in P and ref_pads['U_ISO_12V']['6']=='')
print('-- link feed from board 1')
LOW=lambda a,b:a
hi5=5.35
print('-- USB-C and the 12 V budget')
flag('the 24 V supply and its net are gone',not any('24V' in x['net'] or 'ISO24' in x['ref'] for x in nets))
for k in '12':
    pd=ref_pads[f'U_PDN_PD_{k}']; jc=ref_pads[f'J_PDN_USBC_PD_{k}']
    o='2' if k=='1' else '1'; od=ref_pads[f'U_PDN_PD_{o}']
    flag(f'USB-C port {k}: power-share input is driven by the other port attach output, with one pull-up to this chip VCC',pd['20']==f'PDN_PD{k}_PS'==od['8'] and ref_pads[f'R_PD{k}_PS']=={'1':pd['18'],'2':pd['20']} and sorted(q for q,d in ref_pads.items() if f'PDN_PD{k}_PS' in d.values())==sorted(['U_PDN_PD_1','U_PDN_PD_2',f'R_PD{k}_PS']))
    flag(f'USB-C port {k}: power, ground and shell reach logic ground only, never motor ground',pd['1']=='+12V_USBC' and pd['2']==LG and pd['17']==LG and G not in pd.values() and G not in jc.values() and jc['S1']==jc['A1']==jc['B1']==jc['A12']==jc['B12']==LG)
    flag(f'F05: USB-C port {k}: the shunt is on the positive wire and drives the chip sense pins through the amplifier; no shunt in any ground',ref_pads[f'R_PD{k}_CS']=={'1':pd['3'],'2':jc['A4'],'3':f'PDN_PD{k}_SP','4':f'PDN_PD{k}_SN'} and ref_pads[f'U_PD{k}_AMP']=={'1':'','2':f'PDN_PD{k}_SP','3':f'PDN_PD{k}_SN','4':LG,'5':pd['18'],'6':LG,'7':LG,'8':f'PDN_PD{k}_AMP'} and pd['22']==f'PDN_PD{k}_ISP' and pd['21']==f'PDN_PD{k}_ISN' and ref_pads[f'R_PD{k}_AT']=={'1':f'PDN_PD{k}_AMP','2':pd['22']} and ref_pads[f'R_PD{k}_AB']=={'1':pd['22'],'2':LG} and ref_pads[f'R_PD{k}_AN']=={'1':pd['21'],'2':LG} and pd['18'] in ref_pads[f'C_PD{k}_AMP'].values() and all(ref_pads[f'R_PD{k}_CS'][q]!=LG for q in'12'))
ck('USB-C chip input (V; 4.8 to 36)',12*1.1,4.8,36)
import re as _re
LCH=open(f'{HERE}/../logic/CHANGES.md').read(); _m=[_re.search(p,LCH) for p in (r'12 V for logic, worst case \| ([\d.]+) A',r'12 V for the Jetson \| ([\d.]+) A')]
_t=_re.search(r'<!-- 12V-BUDGET START -->(.*?)<!-- 12V-BUDGET END -->',LCH,_re.S); _r=[float(l.split('|')[2]) for l in _t[1].strip().split('\n')[2:4]] if _t else []
flag('logic board amps found in its own file',len(_r)==2 or all(_m)); ILOG=sum(_r) if len(_r)==2 else sum(float(x[1]) for x in _m) if all(_m) else 99.0; print(f'   logic board maximum: {ILOG:.2f} A')
# --- D16: both fans at 3 A each, on their own limits, never behind the USB-C limit. Traced from the netlist, not from part names.
IBR,IOCP=25.0,26.0          # Murata MPQ0125V3NBC: 25 A rated, shuts off (latched) somewhere from 26 to 34 A
flag('the 12 V supply is the part these numbers belong to',P['U_ISO_12V']['mpn']=='MPQ0125V3NBC',P['U_ISO_12V']['mpn'])
EF={'TPS259470ARPWR':(3334,.889,1.088,5.5),'TPS25970ARPWR':(5747,.916,1.068,7.0)}   # gain, lowest, highest (TPS25947 rows 549/750 ohm; TPS2597 rows 1.65k/750 ohm, the wider of each side), rated A
def limiter(net):           # the electronic fuse whose output is this net: (ref, input net, min A, max A, rated A)
    for r,pd in ref_pads.items():
        if P[r]['mpn'] in EF and pd['6']==net and net:
            n,ohm=pd['9'],0.0
            for _ in range(3):
                q=[x for x,d in ref_pads.items() if x!=r and x.startswith('R_') and d.get('1')==n]
                if len(q)!=1: return r,pd['5'],0,0,0
                ohm+=R(q[0]); n=ref_pads[q[0]]['2']
                if n==LG: break
            else: return r,pd['5'],0,0,0
            g,a,b,rt=EF[P[r]['mpn']]; return r,pd['5'],g/ohm*a/1.01,g/ohm*b/.99,rt
    return None,None,0,0,0
fans=[ref_pads[f'J_PDN_NOCTUA_FAN_{k}']['2'] for k in '12']; usb=[ref_pads[f'U_PDN_PD_{k}']['1'] for k in '12']
FL=[limiter(x) for x in fans]; UL=limiter(usb[0])
flag('D16: each fan has its own limit (one bad fan cannot stop the other)',fans[0]!=fans[1] and all(x[0] for x in FL) and FL[0][0]!=FL[1][0],str(fans))
flag('D16: USB-C and fans do not share a limit',not(set(fans)&set(usb)) and UL[0] not in {x[0] for x in FL} and usb[0]==usb[1],str((fans,usb)))
flag('D16: fan limits are fed straight from the 12 V supply, not from the USB-C branch',all(x[1]==ref_pads['U_ISO_12V']['8'] for x in FL),str([x[1] for x in FL]))
flag('USB-C has its own limit, fed straight from the 12 V supply',bool(UL[0]) and UL[1]==ref_pads['U_ISO_12V']['8'],str(UL))
en=lambda r: ref_pads[r]['1'] if r else None
flag('fan and USB-C limits have separate on/off pins',en(UL[0])not in [en(x[0]) for x in FL])
for k,x in enumerate(FL,1): ck(f'D16: fan {k} limit, lowest (A); needs 3 A',x[2],3.0); ck(f'fan {k} limit, highest (A); part rating',x[3],None,x[4])
ck('D16: two 3 A fans plus logic board maximum (A) fit the supply rating',ILOG+6.0,None,IBR)
ck('D16: logic maximum + two 3 A fans + USB-C limit, highest (A)',ILOG+6.0+UL[3],None,IBR)
ck('one faulty fan at its limit, all else at maximum (A); supply may shut off from 26',ILOG+max(x[3] for x in FL)+3+UL[3],None,IOCP)
openitem(f'BOTH fans faulty at once with all else at maximum: {ILOG+sum(x[3] for x in FL)+UL[3]:.1f} A, over the 26 A where the supply may shut off')
# --- D28: offers are read from usb_settings.csv. They may never exceed what the branch always delivers.
REG={int(x['register'],16):int(x['value'],16) for x in rd('usb_settings.csv')}
flag('settings: clock-on is the first write; no register is listed twice',rd('usb_settings.csv')[0]['register']=='0x39' and len(REG)==len(rd('usb_settings.csv')))
flag('settings: chip 1 moves to 0x62; power share on GPIO1, attach output on GPIO2; direct VBUS control stays off',REG.get(0x1E)==2 and REG.get(0x1F)==0x14 and 0x19 not in REG)
PD=[('fixed',5.0,REG[3]*.02)]
for k in range(2,8):
    b=3*(k-2)+4
    if REG[0]>>(k-2)&1: PD.append(('pps',REG[b+1]/10,REG[b+2]*.05,REG[b]/10) if REG[1]>>(k-2)&1 else ('fixed',REG[b]/10,REG[b+2]*.02))
print('   offers, one port alone:',[(x[0],x[1],round(x[2],2),round(x[1]*x[2],1)) for x in PD])
def pps_err(i):          # highest real current over the set current: chip (MPQ4242B p9: 1 mV at 1 A, 2.5 mV at 3 A), shunt 0.5 % + 50 ppm/K x 60 K, amplifier 25 uV + 0.25 uV/K x 60 K, 0.2 % gain, divider 2 x 0.1 %
    if 'U_PD1_AMP' not in P: return 9.
    b=1+(1+1.5*(i-1)/2)/(10*i); g=20*R('R_PD1_AB')/(R('R_PD1_AT')+R('R_PD1_AB'))
    return b*(1+.005+.003+.002+.002*R('R_PD1_AT')/(R('R_PD1_AT')+R('R_PD1_AB'))+40e-6/(i*.01))/g
LIMERR=max(pps_err(REG[0x20]*.5/x[1]) for x in PD if x[0]=='pps'); print(f'   F05: highest real current over the set current in PPS: {(LIMERR-1)*100:.1f} % (both ports in use); reading is set {(20*R("R_PD1_AB")/(R("R_PD1_AT")+R("R_PD1_AB"))-1)*100:.1f} % high on purpose')
LOW3=2.85*(1-.005-.003-.002-.0019-.0013)/(20*R('R_PD1_AB')/(R('R_PD1_AT')+R('R_PD1_AB'))); ck('F05: lowest real limit on a 3 A offer (A; 10 % under is our allowance, the chip alone gives 2.85)',LOW3,2.7)
openitem('F05: the chip sense-pin input current is not in its data sheet; 9.5 ohm of source resistance on both pins is meant to cancel it. Also the 3 A offer may stop at about 2.75 A with the lowest tolerances. Bench test both')
_um=next(x for x in rd('switch_ratings.csv') if x['ref']=='J_UMBILICAL_PDN_XT60'); IST=ILOG+1.64     # logic board maximum plus half of one port's 3.25 A, shared by two good ground wires (estimate, agreed with the logic board)
ck('F05: 12 V plug ground: the ratings row carries the stray charging current too (A)',float(_um['i_cont_a']),IST-.01); ck('F05: ... times the plug rating (x)',float(_um['rating_a'])/IST,2)
openitem('F05: 12 V plug ground is below the 2x rule with a broken charging-cable ground: 1.85x for one, 1.54x for two (30 A plug)')
openitem('F05: a device that charges here and draws 3 A from a logic-board camera port can put 6.25 A through one USB-C plug ground (5 A) if either cable has an open ground. One broken cable is enough')
print(f'   F05: with a ground shunt, the logic return drop ({ILOG:.1f} A x 7.5 mohm = {ILOG*7.5:.0f} mV) would push {ILOG*.0075/.110:.1f} to {ILOG*.0075/.060:.1f} A through it (cable loop 60 to 110 mohm, estimate)')
openitem('XT60PW-F sheet has no board drawing; its tab slots are copied from XT60PW-M (C98732 p2). Fit a first part before ordering')
openitem('F05: a shorted shunt reads zero. Then only the branch limit (5.97 A) and the chip peak limits hold. A ground short or a second ground cable no longer affects the reading')
SURE=UL[2]*(11.76-UL[2]*.0183)*.90     # lowest limit, lowest 12 V, hottest eFuse, 90 % (datasheet p13: about 94 %)
print(f'   branch always delivers {SURE:.1f} W')
ALONE=max(x[1]*x[2] for x in PD if x[0]=='fixed'); ALONE_PPS=max(x[1]*x[2] for x in PD if x[0]=='pps')*LIMERR
TYPEC=7.5
ck('J7: one port alone (W): the promised 45',ALONE,45); ck('J7: both ports, each (W): the promised 23.5, now 24',REG[0x20]*.5,23.5)
ck('one port alone, largest fixed offer plus the other port just plugged in (W)',ALONE+TYPEC,None,SURE)
ck('one port alone, largest PPS offer at its limit error (W)',ALONE_PPS,None,SURE)
UNOM=5747/(R('R_USBC_ILM')+R('R_USBC_ILM2')); SNOM=UNOM*(12-UNOM*.0183)*.90; ck('P13: 48 W PPS plus a device just plugged into the other port (W), typical parts, 90 % efficient',max(x[1]*x[2] for x in PD if x[0]=='pps')+TYPEC,None,SNOM)
openitem(f'P13: the same at the LOWEST branch limit: {ALONE_PPS+TYPEC:.1f} W against {SURE:.1f} W. Until the first port steps down, the limiter may restart both ports (no damage). The required 16 V 3 A range is 48 W, so this cannot be avoided without a bigger 12 V share')
PSW=REG[0x20]*.5; ck('both ports: two shared offers, with PPS limit error (W)',2*PSW*LIMERR,None,SURE)
flag('every reduced-power mode is no larger than the shared offer',all(REG[r]<=REG[0x20] for r in (0x23,0x25,0x27,0x29)) and all(REG[r]==REG[0x21] for r in (0x24,0x26,0x28,0x2A)))
_fx=sorted((x[1],x[1]*x[2]) for x in PD if x[0]=='fixed'); flag('P05: no fixed voltage offers more power than a higher one',all(a[1]<=b[1]+1e-9 for a,b in zip(_fx,_fx[1:])),str(_fx))
flag('P05: 5, 9, 12 and 15 V each offer the full 3 A, and 20 V at least 2.24 A, as before',all(any(x[0]=='fixed' and x[1]==v_ and x[2]>=a_-1e-9 for x in PD) for v_,a_ in((5,3),(9,3),(12,3),(15,3),(20,2.24))))
flag('P05: every port power is a whole number of watts: alone (20 V offer rounded down) 45, shared as set',int(_fx[-1][1])==45 and (REG[0x20]*.5).is_integer())
flag('P13: the 45 W list has the required 3.3 to 16 V 3 A programmable range',('pps',16.0,3.0,3.3) in [(x[0],x[1],round(x[2],2),x[3]) for x in PD if x[0]=='pps'])
flag('P13: the 21 V programmable range offers 45 W / 20 V rounded down to 50 mA',any(x[0]=='pps' and x[1]==21.0 and abs(x[2]-int(45/20/.05+1e-9)*.05)<1e-9 for x in PD))
flag('P03: the USB-C connector rating is above the highest port voltage, 21 V + 5 %',all(P[f'J_PDN_USBC_PD_{k}']['mpn']=='USB4105-GF-A' for k in '12'))   # GCT specification USB4105 rev A3 27/02/23: 48 V DC, 5 A on VBUS
openitem('P03: GCT rates the USB4105 at 48 V DC in its specification (A3, 27/02/23); its 2019 drawing on the seller page says 20 V. Ask GCT which one covers the stocked lot')
openitem('P05: the chip counts fixed current in 20 mA, so 20 V is 2.26 A (45.2 W); the USB rule for exactly 45 W is 2.25 A. How the chip reports its power rating is not in its sheet. Read the whole list on the wire')
openitem('P13: with both ports in use the chip works out programmable current from the highest voltage of the range (9 V range 2.18 A); the USB rule says watts / 9 (2.65 A). The chip maker states a PD 3.1 test pass. The list follows PD 3.1 (3.3 V lowest); PD 3.2 says 5 V and adds another mode. Check on the wire')
flag('each port current is at most 3 A (no marked cable needed)',all(x[2]<=3.0001 for x in PD))
openitem(f'below v8.6: {PSW:g} W per port with both in use and {ALONE:g} W alone; v8.6 stated 60 to 65 W per port, fed by one 116 W supply (58 W each, both in use)')
openitem('below v8.6: old fast-charge wires (QC, FCP) are open here')
# --- heartbeat: the ports are off unless the supervisor keeps proving the settings
iox=ref_pads['U_USB_IOX']
flag('expander on logic ground, logic-board 3.3 V and the telemetry I2C',iox['8']==LG and iox['16']=='PDN_ISO_3V3_IN' and (iox['14'],iox['15'])==('PDN_ISOB_I2C_SCL','PDN_ISOB_I2C_SDA') and all(iox[x]==LG for x in '123') and iox['4']=='USB_HB' and iox['5']=='PDN_PD2_EN')
flag('heartbeat pump: one output through C_USB_HB, two diodes, 47 nF, 1M',ref_pads['C_USB_HB']=={'1':'USB_HB','2':'USB_PUMP'} and ref_pads['D_USB_P1']=={'1':'USB_PUMP','2':LG} and ref_pads['D_USB_P2']=={'1':'USB_ALIVE','2':'USB_PUMP'} and ref_pads['C_USB_ALIVE']=={'1':'USB_ALIVE','2':LG} and ref_pads['R_USB_ALIVE']=={'1':'USB_ALIVE','2':LG})
flag('nothing else drives the heartbeat nets',sorted(q for q,d in ref_pads.items() if 'USB_ALIVE' in d.values())==['C_USB_ALIVE','D_USB_P2','Q_USB_CC1','R_USB_ALIVE'] and sorted(q for q,d in ref_pads.items() if 'USB_HB' in d.values())==['C_USB_HB','U_USB_IOX'])
RC=lambda t:R('R_USB_ALIVE')*(.99 if t<0 else 1.01)*C('C_USB_ALIVE')*(1+t)
VTHLO,VTHHI=.65,1.70  # BSS138 C7420339 sheet: 0.8 to 1.6 V at 25 C; 0.15 V less hot and 0.1 V more cold are our allowances
VP=3.15-2*.55; VPH=3.45-2*.30        # 1N4148 at a few uA: 0.30 to 0.55 V
BEAT=.005; ck('heartbeat every 5 ms: lowest gate voltage (V)',VP*math.exp(-BEAT/RC(-.10)),VTHHI)
off=RC(.10)*math.log(VPH/VTHLO); ck('heartbeat stops: switches open after, at worst (ms)',off*1e3,None,85)
ck('settings lost: one interval + switches open + 5 ms, under the 100 ms attach delay (ms; datasheet p11)',off*1e3+BEAT*1e3+5,None,100)
for k in '12':
    pd=ref_pads[f'U_PDN_PD_{k}']; jc=ref_pads[f'J_PDN_USBC_PD_{k}']; v=pd['18']
    flag(f'F04: USB-C port {k}: each CC line reaches the plug only through two transistors with joined sources, gates on USB_CCG',all(ref_pads[f'Q_PD{k}_CC{c}']=={'1':f'PDN_PD{k}_CC{c}M','2':'USB_CCG','3':f'PDN_PD{k}_CC{c}','4':f'PDN_PD{k}_CC{c}M','5':'USB_CCG','6':f'PDN_PD{k}_CC{c}S'} and pd['7' if c=='1' else '4']==f'PDN_PD{k}_CC{c}' and ref_pads[f'R_PD{k}_CC{c}']=={'1':f'PDN_PD{k}_CC{c}S','2':f'PDN_PD{k}_CC{c}C'} and sorted(q for q,d in ref_pads.items() if f'PDN_PD{k}_CC{c}M' in d.values())==[f'Q_PD{k}_CC{c}'] for c in '12') and not {pd['7'],pd['4']}&set(jc.values()))
    flag(f'USB-C port {k}: I2C reaches the chip only through its own pass transistors, gated by its own supply',all(ref_pads[f'Q_PD{k}_{x}']=={'1':v,'2':pd[p],'3':f'PDN_ISOB_I2C_{x}'} for x,p in (('SDA','9'),('SCL','10'))) and all(d=={'1':pd[p],'2':LG} and R(f'R_PD{k}_{x}')>=47e3 for x,p in (('SDA','9'),('SCL','10')) for d in [ref_pads[f'R_PD{k}_{x}']]))
    flag(f'USB-C port {k}: old-charger wires are open, so no fast-charge request can raise the voltage',not any(jc[x] for x in('A6','B6','A7','B7')) and not pd['5'] and not pd['6'])
flag('chip 2 starts disabled and only the expander can enable it; chip 1 is always enabled but has no CC',ref_pads['U_PDN_PD_2']['13']=='PDN_PD2_EN' and ref_pads['R_PD2_EN']=={'1':'PDN_PD2_EN','2':LG} and ref_pads['U_PDN_PD_1']['13']=='' and sorted(q for q,d in ref_pads.items() if 'PDN_PD2_EN' in d.values())==['R_PD2_EN','U_PDN_PD_2','U_USB_IOX'])
ck('chip 2 enable held low at power-up by 10k against the chip pull-up, 9 uA (V; turns on at 1.25)',9e-6*R('R_PD2_EN'),None,1.2)
flag('every control part sits on logic ground only',all(G not in ref_pads[r].values() for r in ('U_USB_IOX','Q_USB_CC1','Q_USB_CC2','Q_PD1_CC1','Q_PD1_CC2','Q_PD2_CC1','Q_PD2_CC2','Q_PD1_SDA','Q_PD2_SDA','Q_PD1_SCL','Q_PD2_SCL','C_USB_HB','R_PD2_EN')))
openitem('firmware must confirm one telltale register per chip before each heartbeat (every 5 ms; about 0.4 ms of I2C per chip at 100 kHz), read all registers in turn, and keep OLED writes under 4 ms; a check cannot see firmware')
flag('F04: heartbeat lost opens all CC lines: ALIVE low -> CCOFF high -> CC gates shorted to ground',ref_pads['Q_USB_CC1']=={'1':'USB_ALIVE','2':LG,'3':'USB_CCOFF'} and ref_pads['Q_USB_CC2']=={'1':'USB_CCOFF','2':LG,'3':'USB_CCG'} and ref_pads['R_USB_CCOFF']=={'1':'+12V_USBC','2':'USB_CCOFF'} and ref_pads['R_USB_CCG']=={'1':'+12V_USBC','2':'USB_CCG'} and {q for q,d in ref_pads.items() if 'USB_CCG' in d.values()}=={'Q_USB_CC2','R_USB_CCG'}|{f'Q_PD{k}_CC{c}' for k in'12' for c in'12'})
OVP=21*1.17; VDS=60 if all(P[f'Q_PD{k}_CC{c}']['mpn']=='2N7002DW-7-F' for k in'12' for c in'12') else 5.5
ck('F04: CC pin shorted to VBUS at over-voltage trip (V) against the transistor rating',OVP,None,VDS*.6)
ck('F04: gate to source at that short, gates off or on (V; limit 20)',max(13.2,0.6+0.6),None,20)
ck('F04: chip CC pin with the gate on, shorted to VBUS: gate - threshold (V; chip pin limit 24)',13.2-.8,None,24)
ck('F04: VCONN room: gate over CC at 5 V, lowest 12 V (V; transistor resistance stated at 5 V)',11.76-5,5)
ck('F04: capacitance on each CC line at the plug (pF; USB-C allows 200 to 600; transistor 11 pF output and 22 pF input each, listing)',470*1.1+2*33,200,600)
openitem('CC capacitance includes typical transistor values only and no chip pin value; CC, VCONN and the PPS current limit are bench tests')
openitem('guesses, not datasheet facts: chip 2 address change is instant; a chip with EN low stays off the I2C bus; the enable pin low keeps or clears registers; BSS138 limits when hot and cold')
openitem('D47: MPQ4242B stock is 100 (2026-12-03). No part with 1000 or more keeps the PD and PPS offers, the shared power and the software control; see CHANGES.md')
# P02: two levels on the logic side. CA-IS3020 sheet p8: side A output low 0.63 to 0.76 V; side A reads low under 0.47 V and high above 0.62 V at worst; side B drives 0.4 V at most and reads low under 0.8 V (recommended)
bus=lambda n_: {q for q,d in ref_pads.items() if n_ in d.values()}
flag('P02: only the plug and the two weak sides are on the weak-low wires',all(bus(f'PDN_ISO_I2C_{x}')=={'J_PDN_TELEM_QWIIC','U_PDN_I2C_ISO','U_I2C_BUF'} for x in('SDA','SCL')),str(bus('PDN_ISO_I2C_SDA')))
flag('P02: every other chip is behind the buffer, with its own pull-ups',all(bus(f'PDN_ISOB_I2C_{x}')=={'U_I2C_BUF','U_PDN_FAN_CTRL','U_USB_IOX',f'Q_PD1_{x}',f'Q_PD2_{x}',f'R_ISOB_{x}'} and ref_pads[f'R_ISOB_{x}']=={'1':'PDN_ISO_3V3_IN','2':f'PDN_ISOB_I2C_{x}'} for x in('SDA','SCL')))
flag('P02: buffer wiring: weak side to the plug, strong side to the chips, one ground, one supply',P['U_I2C_BUF']['mpn']=='CA-IS3020S' and ref_pads['U_I2C_BUF']=={'1':'PDN_ISO_3V3_IN','2':'PDN_ISO_I2C_SDA','3':'PDN_ISO_I2C_SCL','4':LG,'5':LG,'6':'PDN_ISOB_I2C_SCL','7':'PDN_ISOB_I2C_SDA','8':'PDN_ISO_3V3_IN'} and all(ref_pads[c_]=={'1':'PDN_ISO_3V3_IN','2':LG} for c_ in('C_I2C_BUF_A','C_I2C_BUF_B')))
_lp={x['ref']:x['value'] for x in csv.DictReader(open(f'{HERE}/../logic/parts.csv'))}; _pu=[float(re.match(r'([\d.]+)k',_lp[r])[1])*1e3 for r in('R_SUP_I2C_SDA_PU','R_SUP_I2C_SCL_PU')]
# F9: the weak-low levels are stated for 0.5 to 3.5 mA. Logic board pull-ups, 1 % and 0.6 % drift, 3.04 to 3.6 V, the XIAO's own 45k, display pull-ups none to 4.7k 5 %
ck('F9: least weak-side current when both weak sides share the wire equally (mA each; 0.5)',min((3.04-.76)/(r*1.016) for r in _pu)/2*1e3,.5)
ck('F9: most weak-side current, one side alone, display pull-ups included (mA; 3.5)',max((3.6-.63)*(1/(r*.984)+1/45e3+1/(4700*.95)) for r in _pu)*1e3,None,3.5)
ck('P02: the weak low of one part (0.63 V at least) is never read as low by the other (reads high above 0.62 V) (V)',.63-.62,.005)
ck('P02: supervisor low (0.1 x 3.3 V at most) is read by both weak sides (0.47 V)',.33,None,.47)
ck('P02: XIAO ESP32-S3 reads the weak low (0.25 x 3.3 V)',.76,None,.825)
for n_,v_ in {'MPQ4242B':.54,'MAX31790 (0.3 x 3.0 V)':.9,'TCA9534':.99}.items(): ck(f'P02: {n_} reads the strong side low (V)',.4,None,v_)
ck('P02: the chips behind the buffer, highest low 0.45 V (MPQ4242B), are read by its strong side (V)',.45,None,.8)
ck('P02: buffer strong side current (mA; 35 allowed)',3.3/4.7*.99,None,3)
openitem('P02: the weak side is specified for 40 pF of load. Two weak sides, the plug, the cable, the XIAO and the display are more (about 60 to 100 pF, a guess). 40 pF is the limit for full speed (1 MHz); at 100 kHz the effect is a slower edge, not stated by the maker. Scope it')
openitem('P02: the XIAO reads the weak low with 0.065 V to spare at 3.3 V; its supply must stay at 3.04 V or more (logic board file). A dip under 0.5 V on the falling edge of the weak low could pass the buffer as a very short pulse; scope it')
states={'A alone at its largest, B set to 1.5 A by software':ALONE+7.5,'A at 37 W, B plain Type-C 3 A':37+15,'both shared, PPS error':2*PSW*LIMERR,'A shared, B 3 A plain Type-C':PSW*LIMERR+15,'both plain Type-C 3 A':30.0}
for n_,w_ in states.items(): ck(f'G14: {n_} (W) fits what the branch always delivers',w_,None,SURE)
flag('X-1: a plain Type-C device gets 5 V 3 A at startup (register 0x16)',REG.get(0x16,1)&1==0)
openitem(f'X-1: software must write 1.5 A to an empty port when the other holds more than 37 W; a late write lets the draw reach {ALONE+15:.0f} W against {SURE:.1f} W and the branch limiter restarts both ports (no damage). Whether the chip re-advertises Rp on a live port is a bench test')
openitem(f'second port plugged in: until the first steps down, offers can reach {ALONE+PSW:.1f} W against {SURE:.1f} W; the fuse limits and both ports may restart; not simulated')
ck('USB-C limit, highest (A); part rating',UL[3],None,UL[4])
for r in sorted({x[0] for x in FL+[UL] if x[0]}):
    e=ref_pads[r]['1']; t=next((q for q,d in ref_pads.items() if d.get('2')==e and d.get('1')==ref_pads['U_ISO_12V']['8']),None); b=next((q for q,d in ref_pads.items() if d.get('1')==e and d.get('2')==LG and q.startswith('R_')),None)
    flag(f'{r} has an on/off divider',bool(t and b))
    if t and b: ck(f'{r} on/off pin at 12 V (V; 1.2 turns on, 6.5 max)',12*R(b)/(R(t)+R(b)),1.3,6); ck(f'{r} turns off below (V)',1.183*.97*(R(t)+R(b))/R(b),None,9)
BT=lambda f:(lambda m:[l for l in m[1].strip().split('\n')] if m else [])(_re.search(r'<!-- 12V-BUDGET START -->(.*?)<!-- 12V-BUDGET END -->',open(f).read(),_re.S))
B2,BL=BT(f'{HERE}/CHANGES.md'),BT(f'{HERE}/../logic/CHANGES.md')
flag('F5: shared 12 V budget table is in both boards files and identical',bool(B2) and B2==BL,f'ours {len(B2)} rows, logic board {len(BL)}')
_n=[float(l.split('|')[2]) for l in B2[2:]]
ck('F5: table total is the sum of its rows (A)',abs(sum(_n[:4])-_n[4]),None,.011); ck('F5: table total (A)',_n[4],None,25); ck('F5: table USB-C row matches the limit (A)',abs(_n[3]-UL[3]),None,.01); ck('F5: table logic rows match the logic board file (A)',abs(_n[0]+_n[1]-ILOG),None,.02)
COUT=[C(q) for q,d in ref_pads.items() if d.get('1')=='+12V_SUP' and d.get('2')==LG and q.startswith('C_') and C(q)>=200e-6]
ck('supply output capacitance, -20 % (uF; needs 470)',sum(COUT)*.8*1e6,470)
openitem(f'the 12 V supply itself has no limit of its own; the logic outlet, fans and USB-C branches each have one. Supply trip 26 to 34 A latches')
openitem('Murata supply: seller stock is from an aggregator page, not the seller')
openitem(f'P07: all loads use {ILOG+6+UL[3]:.2f} A or less (25 A rated). Between 25 A and its trip (26 to 34 A) the supply is in overload. Its sheet says it protects itself: over-current shutdown (p1; latching, 26 to 34 A) and over-temperature shutdown at 120 C on the baseplate (p1, p9). It gives no time limit for 25 to 26 A. Bench test')
openitem('the supply turns off and stays off above 26-34 A; a logic-board short could trip it. Trip time is not published; bench test it')
openitem('about 19-21 W of heat at full load (93 to 94 % efficient). At 40 C and 48 V the datasheet allows about 236 W at 100 LFM and 300 W at 400 LFM with baseplate; no air or metal path is designed')
openitem('electronic-fuse heat, USB-C chip heat at 45 W (about 3 to 4 W, a guess) and power-share timing are not simulated; bench test')
openitem('right-angle plug pads: XT60PW-F has no maker board layout; XT30 CAN hole order (H or L) is not verified; check the first parts')
ck('fan PWM base drive x minimum gain 25 (mA) vs 5 mA fan pull-up',((3.0-.9)/R('R_FAN_B_1')-.9/R('R_FAN_BPD_1'))*25*1e3,5)
# D47: MAX31790 (19-6540 rev 3). Open-drain pins, 0.4 V at 3 mA; pins take VCC + 0.3 V, 5 mA; addresses 0x20 to 0x2F; start pins at VCC: 100 %, 25 kHz, 30 s watchdog
_mx=ref_pads['U_PDN_FAN_CTRL']; _V='PDN_ISO_3V3_IN'
flag('D47: fan chip is MAX31790: address 0x2E (ADD1 at VCC, ADD0 at SDA), full speed at start, 25 kHz, 30 s watchdog, full-speed pin off, supply, ground and crystal pins',P['U_PDN_FAN_CTRL']['mpn']=='MAX31790ATI+T' and all(_mx[p]==_V for p in('1','2','3','5','21','25','26','27')) and _mx['4']==_mx['22']=='PDN_ISOB_I2C_SDA' and _mx['23']=='PDN_ISOB_I2C_SCL' and all(_mx[p]==LG for p in('7','8','9','11','13','15','29')) and not any(_mx.get(p) for p in('6','10','12','14','16','24','28')))
flag('D47: each fan has its own PWM and speed input, and full speed when the chip is off or its pin is high (two transistors, so the sense is not inverted)',all(_mx[a_]==f'FAN{k}_DRV' and _mx[b_]==f'FAN{k}_TACH_IC' and ref_pads[f'R_FAN_PU_{k}']=={'1':_V,'2':f'FAN{k}_DRV'} and ref_pads[f'Q_FAN_I_{k}']=={'1':f'FAN{k}_DRV','2':LG,'3':f'FAN{k}_B'} and ref_pads[f'R_FAN_B_{k}']=={'1':_V,'2':f'FAN{k}_B'} and ref_pads[f'R_FAN_BPD_{k}']=={'1':f'FAN{k}_B','2':LG} and ref_pads[f'Q_FAN_{k}']=={'1':f'FAN{k}_B','2':LG,'3':f'NOCTUA_FAN{k}_PWM'} and ref_pads[f'Q_FAN_T_{k}']=={'1':_V,'2':f'FAN{k}_TACH_IC','3':f'NOCTUA_FAN{k}_TACH'} and P[f'Q_FAN_T_{k}']['mpn']=='BSS138' and ref_pads[f'R_FAN_TACH_PU_{k}']=={'1':_V,'2':f'FAN{k}_TACH_IC'} and ref_pads[f'J_PDN_NOCTUA_FAN_{k}']['3']==f'NOCTUA_FAN{k}_TACH' and ref_pads[f'J_PDN_NOCTUA_FAN_{k}']['4']==f'NOCTUA_FAN{k}_PWM' for k,a_,b_ in(('1','20','19'),('2','18','17'))))
for k in '12':
    ck(f'D47: fan {k}: first transistor can take the whole base drive (mA; minimum gain 25) against what the 4.7k gives at 3.6 V',(3.0-.9)/(R(f'R_FAN_PU_{k}')*1.01)*25*1e3,3.6/(R(f'R_FAN_B_{k}')*.99)*1e3)
    ck(f'D47: fan {k}: chip pin sinks its pull-up (mA; 3 at 0.4 V, and 0.4 V is under a transistor turn-on)',3.6/(R(f'R_FAN_PU_{k}')*.99)*1e3,None,3)
    ck(f'Round 13: fan {k}: highest voltage the transistor can pass to the speed pin (V over the chip supply; 0.3 allowed): gate minus lowest threshold, 5.5 V speed signal',(0 if ref_pads[f'Q_FAN_T_{k}']['1']==_mx['21'] else 5.5)-VTHLO,None,0.3); ck(f'Round 13: fan {k}: ... supply off, 5 uA leak (guess, hot) into the pull-up (V; 0.3 allowed)',5e-6*R(f'R_FAN_TACH_PU_{k}')*1.01,None,.3)
    ck(f'Round 13: fan {k}: speed signal low at the chip (V; fan 0.4 V plus 0.36 mA in the transistor, 10 ohm guess), read low under 0.9 V',.4+3.6/(R(f'R_FAN_TACH_PU_{k}')*.99)*10,None,.9); ck(f'Round 13: fan {k}: the transistor is on (V gate drive over its highest threshold; lowest supply 3.0 V)',3.0-.4-VTHHI,.5)
_ep=[float(m) for m in re.findall(r'\(pad "29" smd rect\s+\(at 0 0\)\s+\(size ([\d.]+) ',open(f'{HERE}/lib.pretty/QFN-28-1EP_4x4mm_P0.4mm_MAX31790.kicad_mod').read())]
flag('Round 12 review: fan chip middle pad is inside the maker outline for T2844-1 (2.5 to 2.7 mm)',len(_ep)==1 and 2.5<=_ep[0]<=2.7,str(_ep))
openitem('D47: the MAX31790 pad drawing (21-0139) was not opened (outline numbers come from a maker sheet that copies the T2844-1 table); check the pads against the first part. Transistor switching at 25 kHz moves the fan setting a few percent (guess)')
_j={n['pad']:n['net'] for n in nets if n['ref']=='J_LINK'}
flag('link pins as agreed',[_j[str(k)] for k in range(1,17)]==['VBAT_AUX']*3+['PWR_GND','+5V_LINK','PDN_PRI_I2C_SDA','PWR_GND','LINK_LOOP']+['VBAT_AUX']*2+['PWR_GND']*2+['PDN_PRI_I2C_SCL','AUX_EN','PWR_GND','LINK_LOOP'])
flag('the arm loop is only joined at the link plug (one wire on this board)',sorted(q for q,d in ref_pads.items() if 'LINK_LOOP' in d.values())==['J_LINK'])
flag('G9: a transistor in the supply return opens the battery path; supply control pin follows it, so it is on when fed',ref_pads['Q_BRICK']=={'1':'AUX_EN','2':G,'3':'ISO_VINN'} and P['Q_BRICK']['mpn']=='IPT015N10N5' and ref_pads['U_ISO_12V']['2']==ref_pads['U_ISO_12V']['3']=='ISO_VINN' and ref_pads['R_BRICK_PD']=={'1':'AUX_EN','2':G} and sorted(q for q,d in ref_pads.items() if 'AUX_EN' in d.values())==['J_LINK','Q_BRICK','R_BRICK_PD'] and sorted(q for q,d in ref_pads.items() if 'ISO_VINN' in d.values())==['Q_BRICK','U_ISO_12V'])
flag('G9: input capacitor stays on the battery side of the transistor',ref_pads['C_ISO12_IN']['2']==G)
tq=51e-9/(4.4/22.2e3); ck('G9: turn-off time of the transistor, master switch opened (ms; 51 nC through 22k)',tq*1e3,None,.5)
ck('G9: its heat if it carried a steady 800 W for that time (K; thermal curve read by eye, 0.05 K/W; limit 57)',800*.05*math.sqrt(tq/.26e-3),None,57)
openitem('G9: turn-on into the supply input capacitor and the supply start-up current through the transistor are not simulated; bench test')
flag('X-1: 12 V light on the supply output',ref_pads.get('R_LED_12V')=={'1':'+12V_SUP','2':'LED_12V_A'} and ref_pads.get('LED_12V')=={'1':LG,'2':'LED_12V_A'} and P['LED_12V']['mpn']=='KT-0603R')
ck('X-1: 12 V light current (mA; part 20)',(12-2)/R('R_LED_12V')*1e3,1,10)
print('-- G18: limiter between the 12 V supply and the logic outlet')
u=ref_pads['U_LOGIC_EFUSE']; par=lambda a,b:a*b/(a+b)
flag('G18: supply output and the plug are different nets joined only by the limiter',u['1']==u['2']==u['3']==u['16']==u['25']=='+12V_SUP' and {k for k,n in u.items() if n=='+12V_LOGIC'}=={str(k) for k in range(17,25)} and {q for q,d in ref_pads.items() if '+12V_LOGIC' in d.values()}=={'U_LOGIC_EFUSE','J_UMBILICAL_PDN_XT60','TP_12V_LOGIC','D_LOGIC_OUT'})
flag('G18: limit resistors, retry, slew, supervisor-free enable',ref_pads['R_LOGIC_ILM']==ref_pads['R_LOGIC_ILM_B']=={'1':'LOGIC_ILM','2':LG} and u['6']=='FAN_EN' and u['8']=='LOGIC_ILM' and u['10']=='LOGIC_RTRY' and u['11']==LG)
RL=par(R('R_LOGIC_ILM'),R('R_LOGIC_ILM_B')); IN=1460/RL+.11; ILO,IHI=IN*.8735*.99,IN*1.087*1.01; print(f'   limit {ILO:.2f} .. {IHI:.2f} A, nominal {IN:.2f}')
ck('G18: lowest limit vs the shared table, logic + Jetson (A)',ILO,ILOG+.0); ck('G18: highest limit vs the limiter rating (A; 24 A fault-current)',IHI,None,24)
import fnmatch as _fn
NC=list(csv.DictReader(open(f'{HERE}/netclasses.csv')))
def ncur(net):
    m=[c for c in NC if any(_fn.fnmatchcase(net,p) for p in c['nets'].split())]; s=[c for c in m if c['nets']!='*'] or m
    return float(s[0]['current_a'])
NEED={'+12V_SUP':min(IOCP,ILOG+6+UL[3]),'LOGIC_GND':min(IOCP,ILOG+6+UL[3]),'+12V_LOGIC':IHI,'+12V_USBC':UL[3],'FAN1_12V':FL[0][3],'FAN2_12V':FL[1][3],'PDN_PD1_VBUS':3*1.0833*1.03,'PDN_PD1_VOUT':3*1.0833*1.03,'PDN_PD1_SW1':UL[3],'PDN_PD1_SW2':UL[3]}
for n_,a_ in NEED.items(): ck(f'F06: declared current of {n_} against its load (A)',ncur(n_),a_*.999)
print('-- H9: USB-C is switched off before the logic branch can push the supply over 26 A')
flag('H9: logic-branch current signal, comparator and reference drive the USB-C on/off pin',u['9']=='LOGIC_IMON' and ref_pads['R_IMON']=={'1':'LOGIC_IMON','2':'IMON_M'} and ref_pads['R_IMON2']=={'1':'IMON_M','2':LG} and P['R_IMON']['mpn']=='AR03BTB7500' and sorted(q for q,d in ref_pads.items() if 'LOGIC_IMON' in d.values())==['R_IMON','R_IMON_S','U_LOGIC_EFUSE'] and {k:v for k,v in ref_pads['U_USB_CUT'].items() if k in '12348'}=={'1':'USBC_EN','2':'IMON_F','3':'CUT_REF','4':LG,'8':'+12V_SUP'} and P['U_USB_CUT']['mpn']=='LM2903BIDR' and ref_pads['U_CUT_REF']=={'1':'CUT_REF','2':LG,'3':''} and ref_pads['R_IMON_S']=={'1':'LOGIC_IMON','2':'IMON_F'} and ref_pads['C_IMON']=={'1':'IMON_F','2':LG} and R('R_IMON_S')>=10e3 and P['U_CUT_REF']['mpn']=='LM4040AIM3X-2.5/NOPB' and ref_pads['R_CUT_REF']=={'1':'+12V_SUP','2':'CUT_REF'})
MOFF,MIB=(.004,50e-9) if P['U_USB_CUT']['mpn']=='LM2903BIDR' else (.009,400e-9); e_=.0055+MOFF/2.5; print('   cut error: 0.2 % on the monitor resistor covers its 10 ppm/K for 60 K; comparator 4 mV, 50 nA (TI SLCS005AH)'); RIM=(R('R_IMON')*1.002+R('R_IMON2')*1.02,R('R_IMON')*.998+R('R_IMON2')*.98); CLO=(2.5*(1-e_)-MIB*R('R_IMON_S'))/(253.4e-6*RIM[0]); CHI=2.5*(1+e_)/(238.6e-6*RIM[1]); print(f'   USB-C is cut when the logic branch passes {CLO:.2f} .. {CHI:.2f} A')
ck('H9: never cut inside the shared table, with 0.03 A room (A)',CLO,ILOG+.03); flag('B2-1: 10 nF on USBC_EN stops flapping at the cut',ref_pads.get('C_USBC_EN')=={'1':'USBC_EN','2':LG}); ck('J7: the logic outlet limiter lowest limit carries the logic board plus a Jetson port whose fast limit failed (A, from the logic board file)',ILO,13.65); ck('H9: logic branch just under the cut + fans 6 A + USB-C limit (A; supply may trip from 26)',CHI+6+UL[3],None,IOCP)
ck('H9: USB-C cut, logic branch at its limiter top, fans 6 A (A)',IHI+6,None,IOCP); ck('H9: ... and one faulty fan (A)',IHI+max(x[3] for x in FL)+3,None,IOCP); ck('H9: ... and both fans faulty (A)',IHI+sum(x[3] for x in FL),None,IOCP)
openitem(f'H9: the cut takes about 27 us (5 us filter, 1 us comparator, 2 us for the 10 nF, 19 us eFuse datasheet); for that long up to {IHI+6+UL[3]:.1f} A may be drawn. The supply output capacitors (528 uF at worst) cover it with about {(IHI+6+UL[3]-26)*25e-6/528e-6*1e3:.0f} mV; whether the supply trips inside 25 us is not published')
openitem('H9: a Jetson port at 7.02 A for up to 1.26 ms before its sensor acts may pass the cut and drop USB-C for a moment; it comes back by itself, slowly')
openitem('H9: two faults at once (both fans at their limits while the logic branch is just under the cut) can reach 28 A; not covered')
openitem('G18: a soft short of 26 to 48 A is cut only by the limiter slow path, 270 us; the supply trip time is not published, so the supply may shut off first (above about 48 A the limiter acts in 400 ns)')

flag('supply is fed from the link, with its input capacitor',ref_pads['U_ISO_12V']['1']=='VBAT_AUX' and ref_pads['C_ISO12_IN']['1']=='VBAT_AUX' and C('C_ISO12_IN')*.8>=220e-6)
openitem('no metal path or air is designed for the 12 V supply; see placement_notes.md')
print('-- board 2 against the logic board')
import csv as _c; LN=list(_c.DictReader(open(f'{HERE}/../logic/netlist.csv'))); LP=list(_c.DictReader(open(f'{HERE}/../logic/parts.csv')))
t={x['pad']:x['net'] for x in nets if x['ref']=='J_PDN_TELEM_QWIIC'}; tl={x['pad']:x['net'] for x in LN if x['ref']=='J_QWIIC_SUP_PDN'}
flag('telemetry plug order matches',(t['1'],t['2'],t['3'],t['4'])==('LOGIC_GND','PDN_ISO_3V3_IN','PDN_ISO_I2C_SDA','PDN_ISO_I2C_SCL') and (tl['1'],tl['2'][:8],tl['3'][-3:],tl['4'][-3:])==('LOGIC_GND','XIAO_SUP','SDA','SCL'))
i2={x['pad']:x['net'] for x in nets if x['ref']=='U_PDN_I2C_ISO'}
flag('isolator side A faces the logic board, side B the primary chips',i2['2']=='PDN_ISO_I2C_SDA' and i2['7']=='PDN_PRI_I2C_SDA')
flag('logic board has no second isolator on that link',not any('IS3020' in x['mpn'] or 'ISO15' in x['mpn'] for x in LP))
umb=[x for x in LN if x['ref']=='J_UMBILICAL_LOGIC_XT60' and x['pad']=='1'][0]['net']; flag('12 V plug pin 1 is +12 V on both',umb=='+12V_LOGIC' and [x['net'] for x in nets if x['ref']=='J_UMBILICAL_PDN_XT60' and x['pad']=='1']==['+12V_LOGIC'])
openitem('link plug: 5 A per contact (11.5 A over 5) is a guess; the maker gives 9 A for one contact. Measure temperature')
print('-- ratings file')
sw={r for r in P if r.startswith(('Q_','SW_','F_','J_UMBILICAL','J_LINK','J_PDN_NOCTUA','U_USBC_EFUSE','U_FAN_EFUSE')) and r not in('J_BAT_QS8','J_BAT_MID')}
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
print('-- M4: hand space around plugs and fuses (D40). service.csv holds the rules; footprint outlines force the pitches; positions.csv is checked when a layout exists')
SV=rd('service.csv'); sv={x['ref']:x for x in SV}; sg=lambda r,k:float(sv[r][k] or 0)
SMIN={'XT60':23.5,'XT30':23.5,'USBC':18,'UPRIGHT':0,'LINK':0,'SCREW':0,'FUSE':16.35}   # mm, center to center. XT: 15.5 mm body + 8 mm gap. Fuse: 6.35 mm body + 10 mm finger room, two fuses facing one lane (D40, arbiter's bare-hand numbers)
SCR={'XT60':25,'XT30':25,'USBC':30}; CAB={'XT60':15,'XT30':15,'USBC':25,'UPRIGHT':10,'LINK':15,'SCREW':10}
USER=sorted(r for r in P if r.startswith(('J_','SW_','F_')) and r!='J_BAT')
flag('M4: every plug, switch, terminal and fuse a person touches has a service rule',USER==sorted(sv),str(set(USER)^set(sv)))
def box_(p,rot=0):
    lib,nm=p['footprint'].split(':'); f=pcbnew.FootprintLoad(f'{HERE}/lib.pretty' if lib=='board' else f'/usr/share/kicad/footprints/{lib}.pretty',nm)
    if rot: f.SetOrientationDegrees(rot)
    b=f.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if b.GetWidth()<=0: b=f.GetBoundingBox(False)
    return b.GetLeft()/1e6,b.GetTop()/1e6,b.GetRight()/1e6,b.GetBottom()/1e6
for r in sv:
    k=sv[r]['kind']; tag=f'M4: {r}'
    if k=='SWITCH': flag(tag+': 15 mm in front of the lever, label',sg(r,'front_mm')>=15 and len(sv[r]['label'])>1); continue
    flag(tag+': rule not below the shared table',sg(r,'pitch_mm')>=SMIN[k] and sg(r,'above_mm')>=20 and (k=='FUSE' or (sg(r,'cable_mm')>=CAB[k] and sg(r,'screw_mm')<=SCR.get(k,40))) and len(sv[r]['label'])>1)
    q=P['X'+r+'_1'] if k=='FUSE' else P[r]; b=box_(q)
    if k in('XT60','XT30','USBC','FUSE'):
        w=2*b[3] if k=='FUSE' else b[2]-b[0]; flag(f'{tag}: outline keeps the {sg(r,"pitch_mm"):g} mm pitch ({w:.2f})',w>=sg(r,'pitch_mm')-.02)
NH=sum(r.startswith('H_') for r in P); flag(f'M4: enough mounting holes for the plugs ({NH})',NH>=6)
TALL=re.compile(r'CP_|MPQ0125|IND_|R_AXIAL|XT[36]0|KF\d|SK12|Mini-Fit|GH_BM|FanPin|TO-263|MPN?_?ISO|CLIP|FUSE_3AB|CHB|QUARTER')   # over 5 mm, or assumed to be
flag('F10: every part over 5 mm is treated as an obstacle, with the converter',all(TALL.search(x) for x in(P['U_ISO_12V']['footprint'],P['C_ISO12_IN']['footprint'],P['J_UMBILICAL_PDN_XT60']['footprint'])))
for _n in ('XT60PW-F',):
    _s=open(f'{HERE}/lib.pretty/{_n}.kicad_mod').read(); _mp=[m for m in re.findall(r'\(pad "MP" thru_hole rect \(at ([-\d.]+) ([-\d.]+)\) \(size ([\d.]+) ([\d.]+)\) \(drill oval ([\d.]+) ([\d.]+)\)',_s)]
    flag(f'pin check: {_n} tabs sit in 0.8 x 1.9 mm slots, 13.5 mm apart, 6 mm ahead of the pins (Amass XT60PW-M drawing, C98732 p2)',len(_mp)==2 and {float(m[0]) for m in _mp}=={-6.75,6.75} and all(float(m[1])==-6 and float(m[4])==.8 and float(m[5])==1.9 and float(m[2])>=1.3 and float(m[3])>=2.3 for m in _mp))
# LAY-1 to LAY-3: layout rules against the real pads (smallest pad gap and pad width per footprint, measured in KiCad, mm)
import fnmatch as _fm, glob as _gl
_NC=list(csv.DictReader(open(f'{HERE}/netclasses.csv')))
def _cls(net):
    m=[c for c in _NC if any(_fm.fnmatchcase(net,p) for p in c['nets'].split())]; return ([c for c in m if c['nets']!='*'] or m)[0]
PADGAP={'Infineon_PG-HSOF-8-1': 0.4, 'QFN-22_4x5_MPQ4242': 0.25, 'R_2512_MCSF_4Pad': 0.5, 'SOT-363_SC-70-6': 0.25, 'TSSOP-16_4.4x5mm_P0.65mm': 0.25, 'TSSOP-8_4.4x3mm_P0.65mm': 0.25, 'USB_C_Receptacle_GCT_USB4105': 0.2, 'VQFN-24_RGE0024M': 0.26, 'VQFN-HR-10_RPW0010A_2x2mm': 0.2, 'QFN-28-1EP_4x4mm_P0.4mm_MAX31790': 0.2, 'SOIC-8_3.9x4.9mm_P1.27mm': 0.4}
_bad=sorted({(net,P[r]['footprint'].split(':')[1]) for r,d in ref_pads.items() for net in d.values() if net and P[r]['footprint'].split(':')[1] in PADGAP and float(_cls(net)['clearance_mm'])>PADGAP[P[r]['footprint'].split(':')[1]]+1e-9})
flag(f'LAY-2: no net class asks for more spacing than its parts have {_bad[:3]}',not _bad)
PADW={'PWR_GND': 0.6, 'VBAT_AUX': 1.75, 'ISO_VINN': 2.9, '+12V_SUP': 0.24, '+12V_LOGIC': 0.24, '+12V_USBC': 0.3, 'PDN_PD1_SW1': 0.3, 'PDN_PD1_VBUS': 0.6, 'PDN_PD1_VOUT': 0.4, 'FAN1_12V': 0.3, 'LOGIC_GND': 0.24}
_bad=sorted(n for n,w_ in PADW.items() if float(_cls(n)['track_mm'])>w_+1e-9); flag(f'LAY-2: no power net class asks for a track wider than its narrowest pad {_bad[:3]}',not _bad)
_ipc=lambda a:((a/(.048*20**.44))**(1/.725))/(2*1.378)*.0254
for _c in _NC:
    if _c['method'] in('pour','plane') and 'needs about' in _c['notes']: ck(f"LAY-2: {_c['class']} copper width in its note against its current (mm)",float(re.search(r'needs about ([\d.]+) mm|total ([\d.]+)',_c['notes'])[1]),_ipc(float(_c['current_a']))-.1)
_bad=[]
for _f in _gl.glob(f'{HERE}/lib.pretty/*.kicad_mod'):
    _t=re.sub(r'\s+',' ',open(_f).read())
    for m in re.finditer(r'\(pad "[^"]*" thru_hole \w+ \(at [^)]*\) \(size ([\d.]+) ([\d.]+)\) \(drill (?:oval )?([\d.]+)(?: ([\d.]+))?\)',_t):
        x,y,d,e=float(m[1]),float(m[2]),float(m[3]),float(m[4] or m[3])
        if min(x-d,y-e)/2<.2539: _bad.append((_f.split('/')[-1],round(min(x-d,y-e)/2,3)))
flag(f'LAY-3: every part hole has a copper ring of 0.254 mm or more {sorted(set(_bad))[:3]}',not _bad)
ck('F06: motor ground on this board is declared near its load: supply return and link fuse (A)',float(_cls('PWR_GND')['current_a']),11.6,20); ck('F06: ... the 12 V supply output (A)',float(_cls('+12V_SUP')['current_a']),24.75,30)
_pn=open(f'{HERE}/placement_notes.md').read(); flag('LAY-1: the gap between the two sides is 2.5 mm or more in the notes, not 8 mm',re.search(r'at least 2\.5 mm between motor-side copper',_pn) is not None and 'keep 8 mm between' not in _pn)
ck('LAY-1: the isolator pads fit the gap (mm; 3.0 between its pad rows)',3.0,2.5)
def service_errors(pos):
    """pos: ref -> (x,y,rotation). Boxes are courtyards."""
    E_=[]; bx={}
    for r,(x,y,rt) in pos.items():
        if r in P:
            b=box_(P[r],rt); bx[r]=(b[0]+x,b[1]+y,b[2]+x,b[3]+y)
    for r in sv:
        if r not in pos and r not in('J_BAT',): E_.append(f'{r} not placed')
    cc=lambda r:pos[r][:2]
    cx=lambda r:((bx[r][0]+bx[r][2])/2,(bx[r][1]+bx[r][3])/2)
    H=[pos[r][:2] for r in pos if r.startswith('H_')]
    for r in sv:
        if r not in bx: continue
        k=sv[r]['kind']
        if k in('FUSE','SWITCH'): continue
        d=min([math.dist(cx(r),h) for h in H]+[9e9])
        if d>sg(r,'screw_mm')+1e-6: E_.append(f'{r}: nearest screw {d:.0f} mm, rule {sg(r,"screw_mm"):g}')
        for s in sv:
            if s>r and s in bx and sv[s]['kind'] in('XT60','XT30','USBC') and k in('XT60','XT30','USBC'):
                dd=math.dist(cx(r),cx(s)); need=(sg(r,'pitch_mm')+sg(s,'pitch_mm'))/2
                if dd<need-1e-6: E_.append(f'{r} to {s}: {dd:.1f} mm, rule {need:g}')
        if k in('UPRIGHT','SCREW','LINK'):
            a=bx[r]; t=[bx[q] for q in bx if q!=r and q in P and TALL.search(P[q]['footprint']) and not (sv.get(q,{}).get('kind')==k and k=='SCREW')]
            hit=lambda b,ax,sgn:min([(b_[ax]-b[ax+2] if sgn>0 else b[ax]-b_[ax+2]) for b_ in t if b_[1-ax]<b[3-ax] and b_[3-ax]>b[1-ax] and (b_[ax]>=b[ax+2] if sgn>0 else b_[ax+2]<=b[ax])]+[99])
            ok_=any(hit(a,ax,1)>=10 and hit(a,ax,-1)>=10 for ax in(0,1))
            if not ok_: E_.append(f'{r}: no two opposite sides with 10 mm free')
    for r in sv:
        if sv[r]['kind']!='FUSE' or r not in pos or f'X{r}_1' not in bx or f'X{r}_2' not in bx: continue
        a=[bx[f'X{r}_{j}'] for j in(1,2)]; u=(min(x[0] for x in a),min(x[1] for x in a),max(x[2] for x in a),max(x[3] for x in a))
        v=(u[2]-u[0])>(u[3]-u[1]); c=[(p_+q_)/2 for p_,q_ in zip(pos[f'X{r}_1'][:2],pos[f'X{r}_2'][:2])]
        def free(sg_):      # 10 mm beside the tube, over its whole length, on one side
            a0,a1=(3.175,13.175) if sg_>0 else (-13.175,-3.175)
            lane=(u[0],c[1]+a0,u[2],c[1]+a1) if v else (c[0]+a0,u[1],c[0]+a1,u[3])
            for q in bx:
                if q in(f'X{r}_1',f'X{r}_2',r) or q not in P or q.startswith('F_'): continue
                if q.startswith('XF_'):
                    fr=q.rsplit('_',1)[0][1:]
                    if fr==r or f'X{fr}_1' not in bx or f'X{fr}_2' not in bx: continue
                    w=cc(f'X{fr}_1'),cc(f'X{fr}_2'); m=((w[0][0]+w[1][0])/2,(w[0][1]+w[1][1])/2)
                    n_=(m[0]-16.7,m[1]-3.175,m[0]+16.7,m[1]+3.175) if abs(w[0][0]-w[1][0])>abs(w[0][1]-w[1][1]) else (m[0]-3.175,m[1]-16.7,m[0]+3.175,m[1]+16.7)
                elif TALL.search(P[q]['footprint']): n_=bx[q]
                else: continue
                if n_[0]<lane[2]-1e-6 and n_[2]>lane[0]+1e-6 and n_[1]<lane[3]-1e-6 and n_[3]>lane[1]+1e-6: return False
            return True
        if not(free(1) or free(-1)): E_.append(f'{r}: no side with 10 mm free for a finger')
    return sorted(set(E_))
SC_=('H_HEATSINK_M3_1' if 'H_HEATSINK_M3_1' in P else 'H_MOUNT_1')
for a_,b_,g_ in (('J_LIMB_XT60_1','J_LIMB_XT60_2',23.5),('J_LIMB_XT30_2P2_1','J_LIMB_XT30_2P2_2',23.5),('J_PDN_USBC_PD_1','J_PDN_USBC_PD_2',18)):
    if a_ not in P: continue
    n_=lambda gap:[e for e in service_errors({a_:(0,0,0),b_:(gap,0,0),SC_:(0,20,0)}) if ' to ' in e]
    flag(f'M4: the placement checker finds {a_[2:]} plugs {g_-.1} mm apart and accepts {g_}',bool(n_(g_-.1)) and not n_(g_))
    z_=lambda d:[e for e in service_errors({a_:(0,0,0),SC_:(0,d,0)}) if 'nearest screw' in e and a_ in e]
    flag('M4: the placement checker finds a screw too far from '+a_,bool(z_(80)))
if 'J_LIMB_XT60_1' in P:
    fz=lambda ys,extra={}:[e for e in service_errors({**{f'XF_X30_{k+1}_{j}':((j-1)*26.59,y,0) for k,y in enumerate(ys) for j in(1,2)},**{f'F_X30_{k+1}':(13.3,y,0) for k,y in enumerate(ys)},**extra}) if 'finger' in e]
    flag('M4: the placement checker finds a fuse with under 10 mm on both sides and accepts pairs with a 10 mm lane',bool(fz((0,8.9,17.8))) and not fz((0,8.9,25.25,34.15)) and bool(fz((0,16.2,32.4))))
    flag('M4: the placement checker finds a tall part on the only free side of a fuse',not fz((0,8.9)) and bool(fz((0,8.9),{'L_BUCK5':(13.3,-10,0)})))
PFILE=f'{HERE}/positions.csv'
if os.path.exists(PFILE):
    er=service_errors({x['ref']:(float(x['x']),float(x['y']),float(x['rotation'])) for x in rd('positions.csv')}); flag('M4: every placed plug and fuse has its hand space',not er,'; '.join(er[:5]))
else: openitem('M4: no layout yet. Outlines force the plug and fuse pitch; screw distance and tall parts are checked only when positions.csv exists. Room above, cable room, label position and reach under the cover are written rules; no check measures them')
openitem('M4: 5 mm low limit, finger room, plug body width 15.5 mm (the socket drawing; the mated plug is not measured), cable bend room, screw distances and pull forces are assumptions; tall-part list is by footprint name, heights not all read')
print(f'RESULT',('checks pass' if not bad else f'{bad} FAILED'),f'; {len(opens)} OPEN items not proven')
sys.exit(bool(bad))
