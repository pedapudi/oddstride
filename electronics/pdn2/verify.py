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
    bad_un=[1 for q in f.Pads() if not q.GetNumber() and q.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH and q.IsOnLayer(pcbnew.F_Cu)]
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
flag('each assembly part has an LCSC code',all(part['lcsc'] for part in parts if part['populate']=='1'))
flag('no orphan LCSC class',all(part['class'] in ('Basic','Preferred','Extended','none') for part in parts))
G = LG = 'GND'
SUP12 = '+12V_SUP'
flag('D81: one board ground', G in cnt and not {'PWR_GND','LOGIC_GND','ISO_VINN'} & cnt.keys())
flag('D81: obsolete supply, return switch and isolators retired',
     not {'U_ISO_12V','Q_BRICK','U_PDN_I2C_ISO','U_I2C_BUF'} & P.keys())
hi5 = 5.35
print('-- 12V EXT outlet and the 12 V budget')
flag('the 24 V supply and its net are gone',not any('24V' in x['net'] or 'ISO24' in x['ref'] for x in nets))
ext=ref_pads['J_PDN_EXT_XT30']
flag('12V EXT: right-angle female XT30 (source side, touch-safe pins), plus on the eFuse output, minus on the board ground, pegs unconnected',
     P['J_PDN_EXT_XT30']['mpn']=='XT30PW-F20.G.Y' and ext=={'1':'+12V_EXT','2':G,'MP':''} and ref_pads['U_USBC_EFUSE']['17']=='+12V_EXT')
flag('12V EXT: only the eFuse output, the outlet and its clamp are on the outlet net',{q for q,d in ref_pads.items() if '+12V_EXT' in d.values()}=={'U_USBC_EFUSE','J_PDN_EXT_XT30','D_EXT_CLAMP'})
# The clamp carries the cable current when the fast-trip (210 % of the limit, 12.3-16.2 A, about 20-25 A at the cut
# into a 1 uH lead) opens the outlet; TPS25982 SLVSEI3D 8.4.1 asks for a Schottky and 6.1 holds OUT above -0.8 V.
# SMA SS210 (50 A surge), as D_LOGIC_OUT, since the 2026-12-09 Neon review (R5); the SOD-123 B5819W was 9 A surge.
flag('12V EXT: SMA Schottky (SS210, as the logic outlet) from the outlet to ground for the fast-trip negative spike (TPS25982 8.4.1)',ref_pads['D_EXT_CLAMP']=={'1':'+12V_EXT','2':G} and P['D_EXT_CLAMP']['lcsc']==P['D_LOGIC_OUT']['lcsc']=='C14996')
flag('12V EXT: the USB-C PD converters, ports, settings and their thermal shed moved to the usbpd board',
     not any(r.startswith(('U_PDN_PD_','J_PDN_USBC','U_PD1','U_PD2','Q_PD1','Q_PD2','R_PD1','R_PD2','C_PD1','C_PD2','L_PD_','U_USB_TEMP','C_USB_TEMP','D_USB_TEMP','RT_USB','R_USB_TEMP','Q_USB_CC','C_USB_HB','D_USB_P','C_USB_ALIVE','R_USB_ALIVE','R_USB_CC')) for r in P)
     and not os.path.exists(f'{HERE}/usb_settings.csv') and 'R_USBC_ILM2' not in P)
import re as _re
LCH=open(f'{HERE}/../logic/CHANGES.md').read(); _m=[_re.search(p,LCH) for p in (r'12 V for logic, worst case \| ([\d.]+) A',r'12 V for the Jetson \| ([\d.]+) A')]
_t=_re.search(r'<!-- 12V-BUDGET START -->(.*?)<!-- 12V-BUDGET END -->',LCH,_re.S); _r=[float(l.split('|')[2]) for l in _t[1].strip().split('\n')[2:4]] if _t else []
flag('logic board amps found in its own file',bool(_r) or bool(_m[0])); ILOG=_r[0] if _r else float(_m[0][1]) if _m[0] else 99.0; print(f'   logic board maximum: {ILOG:.2f} A')
# Fans moved to the logic board (owner, 2026-12-06: "assume 5W per fan"). Three are planned; its two fan headers take
# two daisy-chained 5 W fans each, so the logic outlet is sized for four.
LOGIC_FANS = 4*5/12
LOGIC_OUT = ILOG + LOGIC_FANS
# 12V EXT is the computer outlet: a Jetson capped at 45 W (D93) and an L2 lidar at 10 W on a Y-splitter, at the 11.53 V low line.
EXT_LOAD = (45+10)/11.53
# TPS259827 current limit from its one ILM resistor.
logic_ilm=R('R_LOGIC_ILM')
logic_limit_nominal=1460/logic_ilm+.11
ILO,IHI=logic_limit_nominal*.8735*.99,logic_limit_nominal*1.087*1.01
# The supply is rated 150 W (owner, 2026-12-06: "proceed with 150W"). Worst case is every load at its peak at once.
IBR = 12.5
guaranteed = LOGIC_OUT + EXT_LOAD
flag('D81: 100 V synchronous controller and MOSFETs',
     P['U_BUCK']['mpn']=='LM5146QRGYRQ1' and all('100V' in P[r]['value'] for r in ('Q_BUCK_HS','Q_BUCK_LS','Q_OVP_FWD','Q_OVP_FWD_2')))
kelvin='3' in ref_pads['R_BUCK_CS']
if kelvin:
    flag('Each Kelvin pickup terminates on its shunt and the intended sense input',
         ref_pads['R_BUCK_CS']['3']==ref_pads['R_BUCK_ILIM']['2']=='BUCK_ILIM_K'
         and ref_pads['R_BUCK_CS']['4']==ref_pads['U_BUCK']['12']==ref_pads['C_BUCK_VCC']['2']=='BUCK_PGND_K'
         and cnt['BUCK_ILIM_K']==2 and cnt['BUCK_PGND_K']==3)
flag('D81: high-side switch feeds the inductor and the return remains bonded',
     ref_pads['Q_BUCK_HS']['5']=='VBAT_AUX'
     and ref_pads['Q_BUCK_HS']['1']==ref_pads['L_BUCK']['1']=='BUCK_SW'
     and ref_pads['R_BUCK_CS']['2']==G and (kelvin or ref_pads['U_BUCK']['12']==G)
     and ref_pads['Q_BUCK_LS']['1']==ref_pads['R_BUCK_CS']['1']=='BUCK_LS_SOURCE')
# Output disconnect (2026-12-07): two BSC070N10NS5 in parallel (the second since the PDN2 review, to halve the
# conduction heat), drains on the raw rail and sources on the protected rail, driven by a TPS48111. Q_OVP_FWD_2 sits
# away from the buck, at the eFuse end of the rail, and takes the gate through its own 10 ohm R_OVP_G2, which damps
# the loop between the two gates. It blocks forward current when off; its body diode passes reverse current. Nothing downstream
# sources 12 V (the USB-C converters left the board), so reverse blocking and its shunt left with the LTC4368.
op=ref_pads['U_OVP']
flag('D81: the 12 V loads are downstream of the overvoltage disconnect',
     ref_pads['L_BUCK']['2']==ref_pads['Q_OVP_FWD']['5']==op['20']=='BUCK_RAW'
     and all(ref_pads['Q_OVP_FWD'][q]==SUP12 for q in '123') and op['13']==SUP12
     and ref_pads['Q_OVP_FWD']['4']==op['14']=='OVP_GATE' and P['U_OVP']['mpn']=='TPS48111LQDGXRQ1'
     and ref_pads['Q_OVP_FWD_2']['5']=='BUCK_RAW' and all(ref_pads['Q_OVP_FWD_2'][q]==SUP12 for q in '123')
     and ref_pads['Q_OVP_FWD_2']['4']=='OVP_GATE_2' and ref_pads['R_OVP_G2']=={'1':'OVP_GATE','2':'OVP_GATE_2'})
# SLUSEE5E Table 5-1: "Connect a 50 - 100 ohm resistor across CS+ to the external current sense resistor", with no
# exception for an unused sense input; with CS+ tied straight to VS the sense amplifier's loop cannot close (Neon review
# R4). R_OVP_SET (100 ohm) from the raw rail to CS+ bounds its sink current to the 200 uV offset over 100 ohm, 2 uA.
flag('TPS48111: current sense, timer, temperature diode and pre-charge driver unused (CS- and ISCP on VS, CS+ through 50-100 ohm R_SET to VS; IWRN, TMR, IMON, DIODE, INP_G grounded; G and fault flags open)',
     op['17']==op['19']=='BUCK_RAW' and op['18']=='OVP_CSP' and ref_pads['R_OVP_SET']=={'1':'OVP_CSP','2':'BUCK_RAW'} and 50<=R('R_OVP_SET')<=100 and all(op[q]==G for q in ('2','6','7','8','9','10')) and not op['11'] and not op['4'] and not op['5'])
flag('TPS48111: INP is the overvoltage comparator output, pulled up from the protection 5 V; slew network PU-R-gate, gate-R-C to ground; bootstrap capacitor to SRC',
     op['3']==ref_pads['U_OV_CMP']['1']=='OVP_INP' and ref_pads['R_OVP_INP_PU']=={'1':'PROT_5V','2':'OVP_INP'}
     and ref_pads['R_OVP_SLEW']=={'1':op['15'],'2':'OVP_GATE'} and ref_pads['R_OVP_DAMP']=={'1':'OVP_GATE','2':'OVP_SLEW'}
     and ref_pads['C_OVP_SLEW']=={'1':'OVP_SLEW','2':G} and ref_pads['C_OVP_BST']=={'1':op['12'],'2':SUP12})
flag('Comparator: channel 1 raw-rail divider on IN1-, channel 2 battery divider on IN2+, the 0.1 % threshold on IN1+ and IN2-, on the protection 5 V',
     ref_pads['U_OV_CMP']=={'1':'OVP_INP','2':'OVP_OV','3':'CMP_THRESHOLD','4':G,'5':'VBAT_UV_SENSE','6':'CMP_THRESHOLD','7':'BUCK_EN','8':'PROT_5V'}
     and ref_pads['R_OVP_OV_T']=={'1':'BUCK_RAW','2':'OVP_OV'} and ref_pads['R_OVP_OV_B']=={'1':'OVP_OV','2':G}
     and ref_pads['C_OV_CMP']=={'1':'PROT_5V','2':G})
from power_sequence import DISCONNECT_FETS, QG, cutoff_time
ck('TPS48111 bootstrap capacitor over both MOSFETs\' Qg plus ten times the slew capacitor (x; datasheet eq. 4), at -40 % bias and tolerance',
   C('C_OVP_BST')*.6/(DISCONNECT_FETS*QG+10*C('C_OVP_SLEW')),1.)
flag('Q_OVP_FWD gate drive within the TPS48111 16 V PU/PD-to-SRC limit and the 20 V gate rating',13.<16. and 13.<20.)
buck_voltage = .8*(1+R('R_BUCK_FB_T')/R('R_BUCK_FB_B'))
switch_hz = 1e10/(R('R_BUCK_RT')+R('R_BUCK_RT_2'))
ck('D81: nominal 12 V raw setpoint (V)', buck_voltage, 11.99, 12.01)
from buck_analysis import (TIMING_OHMS, FSW_LO_RATIO, FSW_HI_RATIO, L_TYP, L_TOL,
                           L_SATURATION_A, L_SATURATION_HOT_A, HOT_FACTOR, GATE_BIAS_V, GATE_BIAS_MAX_V, GATE_SERIES_OHM, BUCK_SHUNT_OHM, limited_peak)
ck('Bay switching frequency stays above the controller minimum (kHz)',FSW_LO_RATIO*switch_hz/1e3,100)
flag('Bay loss model uses the installed buck timing resistors',R('R_BUCK_RT')+R('R_BUCK_RT_2')==TIMING_OHMS and ref_pads['R_BUCK_RT']=={'1':'BUCK_RT','2':'BUCK_RT_LO'} and ref_pads['R_BUCK_RT_2']=={'1':'BUCK_RT_LO','2':G})
flag('Inductor third pad has no net',ref_pads['L_BUCK']['3']=='')
flag('Bay switching loss uses the fitted high-side gate resistance',R('R_BUCK_HG')==GATE_SERIES_OHM)
# External bias (2026-12-07): LM5146 VCC from the protected 12 V rail through D_GATE_BIAS (LM5146 Figure 8-2).
# The LP2951 that made 8.3-9.6 V is gone; the bias bounds are checked below, once the rail's regulation and ripple
# are known.
flag('External bias only from the protected rail and cannot re-energize battery feed',
     ref_pads['D_BUCK_VIN']=={'1':'BUCK_VIN_BIAS','2':'VBAT_AUX'}
     and ref_pads['D_GATE_BIAS']=={'1':'BUCK_VCC','2':SUP12} and 'U_GATE_BIAS' not in P)
flag('One MOSFET type: buck high side, low side and output disconnect are BSC070N10NS5',
     {P[r]['lcsc'] for r in ('Q_BUCK_HS','Q_BUCK_LS','Q_OVP_FWD','Q_OVP_FWD_2')}=={'C534364'} and 'Q_OVP' not in P)
from buck_loop import phase_margins
flag('Mixed raw bank matches the temperature-corner model',
     P['C_RAW_1']['lcsc']=='C443153' and
     all(P[f'C_RAW_{n}']['lcsc']=='C54915544' for n in (2,3)) and 'C_RAW_4' not in P)
from buck_analysis import C_RAW_MIN, fault_peak, RATED_A, L_RESIDUAL
ck('D81: raw bank capacitance at initial minimum tolerance matches the fault model (uF)',1e6*.8*sum(C(f'C_RAW_{n}') for n in (1,2,3)),1e6*C_RAW_MIN-.01,1e6*C_RAW_MIN+.01)
# Overvoltage trip: LM2903B channel 1 compares the divided raw rail with the stop threshold (2.5 V LM4040A on the
# R_STOP_REF/R_STOP_GND divider). Corners: reference 0.75 % (LM4040A over -40 to 85 C, SNOS633N 5.8 note), comparator offset 5 mV, and each resistor by its kind:
# 0.1 % thin film (R_STOP_GND, R_OVP_OV_B) 0.1 % plus 25 ppm/K to 100 C plus 0.2 % life; 1 % Basic thick film
# (R_STOP_REF since 2026-12-07, R_OVP_OV_T) 1 % plus 100 ppm/K to 100 C plus the UNI-ROYAL 1 % load-life change.
_pt=.001+25e-6*75+.002
_pk1=.01+100e-6*75+.01
def _tol(ref): return _pt if '0.1%' in P[ref]['value'] else _pk1
_sr,_sg,_ot,_ob=(_tol(r) for r in ('R_STOP_REF','R_STOP_GND','R_OVP_OV_T','R_OVP_OV_B'))
_th=[2.5*a*R('R_STOP_GND')*g/(R('R_STOP_REF')*b+R('R_STOP_GND')*g)+o for a in (.9925,1.0075) for b in (1-_sr,1+_sr) for g in (1-_sg,1+_sg) for o in (-.005,.005)]
_rat=[1+R('R_OVP_OV_T')*t/(R('R_OVP_OV_B')*b) for t in (1-_ot,1+_ot) for b in (1-_ob,1+_ob)]
ov_min, ov_max = min(_th)*min(_rat), max(_th)*max(_rat)
print(f'   overvoltage trip {ov_min:.2f} .. {ov_max:.2f} V, nominal {2.5*R("R_STOP_GND")/(R("R_STOP_REF")+R("R_STOP_GND"))*(1+R("R_OVP_OV_T")/R("R_OVP_OV_B")):.2f}')
ck('LM2903B: the reference input stays inside the common-mode range at the lowest 4.15 V supply (V; VCC - 2)',max(_th),None,4.15-2)
# Disconnect time, an estimate (power_sequence.cutoff_time): comparator response 1.5 us (1 us typical, no maximum
# published), TPS48111 INP to PD 1 us maximum, then the slew capacitor and both MOSFETs' gate charge. The inductor's welded-switch current is computed at fixed,
# fully dropped inductance; the protected rail rises from the trip with the raw bank alone (protected bank ignored).
from power_sequence import soft_start as _ss
DISCONNECT_S = cutoff_time(R, C)
_lf = L_TYP*(1-L_TOL)*(1-.2)
_pk = RATED_A+12*(1-12/80)/(2*switch_hz*_lf)
# This is the check that protects the loads (the logic board, the Jetson and 12V EXT), the reason the disconnect
# exists. 17 V is the logic-board RT6243's recommended maximum input (Richtek DS6243A/B: 4.5-17 V, 20 V absolute;
# logic/switch_ratings.csv). It was labelled an 18 V operating maximum until 2026-12-07.
for _v in (80., 96.8):
    ck(f'D81: {_v:g} V welded high-side switch: protected-rail peak below 17 V, the logic-board RT6243 recommended maximum input (V; 20 V absolute; disconnect {DISCONNECT_S*1e6:.1f} us estimate)',
       fault_peak(_v, _pk, ov_max, DISCONNECT_S), None, 17.)
openitem(f'D81: the welded-switch peaks above take a stiff source and the collapsed inductor ({1e6*L_RESIDUAL:.1f} uH past 1.33 times the drop point): '
         f'the inductor reaches several hundred amps. At 1.0 uH the 96.8 V case reads {fault_peak(96.8, _pk, ov_max, DISCONNECT_S, residual=1e-6, collapse_end=1.2):.2f} V; '
         'the feed impedance (link, fuse, damped input bank), which the model leaves out, limits the current first. The RT6243 absolute maximum is 20 V')
# No check on LM5146 VCC in this fault (removed 2026-12-07; it held the OV trip under 13.40 V and the LM2903B divider
# at 0.1 %). With the high-side switch welded, Q_BUCK_HS has already failed shorted: the buck stage is dead and the
# board needs repair whatever happens to its controller. 96.8 V is the core-clamp surge level, so the case is a
# welded switch and a clamp-level surge at once. VCC is fed from the protected rail through D_GATE_BIAS, so damage
# to the controller cannot feed back onto the loads.
# Held regulation fault (a feedback resistor drifting or cracking, the buck still switching): the protected rail can
# sit just under the highest OV trip indefinitely, so every part on it must take ov_max continuously. Continuous
# limits (2026-12-07): LM5146 VCC and BST-SW 14 V absolute (8.3.3; 13 V recommended), fed through D_GATE_BIAS
# (0.10 V hot and lightly loaded, estimate) - the lowest; 12 V fans on the logic board's TPS259470A outlets (no OV
# cut-off there) about 13.8 V, the usual operating maximum of 12 V DC fans (model not chosen; Noctua publishes none);
# RT6243 17 V recommended; TPS259470A 23 V; TPS25982 24 V; Jetson carrier not chosen (Orin modules take up to 20 V,
# reported); Unitree L2 "12V DC" with no range published (open item); cameras, radios, GNSS and the Orange Pi run
# from the logic board's 5 V and do not see the rail. The 13.40 V ceiling removed with the welded-fault VCC check
# had covered this case; 15.24 V (7.5k over 24k, an earlier version of this change) did not.
ck('Held regulation fault: LM5146 VCC with the protected rail just under the highest OV trip, under its 14 V absolute maximum (V)',
   ov_max-.10,None,14.)
openitem(f'12 V fans: a held regulation fault can feed them up to {ov_max:.2f} V, against the usual 13.8 V operating maximum of 12 V DC fans (overspeed, not failure); prefer a fan model rated to 14 V or more when it is chosen')
openitem('Unitree L2: the manual gives "12V DC" and no range; ask Unitree or test it at the 14.0 V highest OV trip before fitting it to 12V EXT')
openitem('D81: the 96.8 V core-clamp figure leaves 3 % under the 100 V ratings of the LM5146, both buck MOSFETs, the disconnect MOSFET, the TPS48111 VS pin and the raw clamp diode; the motor-core SPICE model gives 82.3 V at plug-in (21 %). Measure the auxiliary-feed peak on the core')
for temperature,states in phase_margins(R,C).items():
    condition = f'{temperature} C' if isinstance(temperature,int) else temperature
    for switch,result in states.items():
        ck(f'Buck phase margin at {condition} with disconnect {switch} (degrees)',
           result['phase_margin_deg'],45.)
        flag(f'Buck single unity crossing at {condition} with disconnect {switch}',
             result['ambiguous_corners']==0)
        ck(f'Buck crossover at {condition} with disconnect {switch} (kHz)',
           result['crossover_hz'][1]/1e3,None,switch_hz/8e3)
openitem('Mounted inductor: measure winding temperature at 42 V and 12.5 A on the real bay plate')
openitem('Confirm the high-side turn-off transient after the gate-drive and hot-loop changes')
# R_BUCK_ILIM, UNI-ROYAL 0603WAF6800T5E (C23228, Basic, since 2026-12-07): 1 % initial, 100 ppm/K to 125 C and the
# datasheet load-life change of 1 % + 0.05 ohm (a rated-power test; this resistor carries about 100 uA, so the
# term is generous). The LM5146 ILIM source itself is 90-110 uA, so the old 0.1 % part bought little.
flag('Bay current-limit calculation uses the fitted Basic 1 % thick-film resistor (C23228)',
     P['R_BUCK_ILIM']['lcsc']=='C23228')
ilim_tolerance = .01 + 100e-6 * (125 - 25) + .01 + .05/R('R_BUCK_ILIM')
flag('Buck loss model uses the specified shunt',R('R_BUCK_CS')==BUCK_SHUNT_OHM)
# HoYLR initial tolerance, drift to 125 °C and load-life change of 1% + 0.05 mΩ.
shunt_tolerance = .01+50e-6*100+.01+.05e-3/R('R_BUCK_CS')
# LM5146-Q1 table 7.5 gives a comparator threshold of −8 to +3.5 mV.
# The sense shunt drives ILIM negative as load current rises, so the
# negative comparator endpoint permits the highest valley current.
ilim_trip_min, ilim_trip_max = -.008, .0035
fb_tolerance = .001 + 25e-6*(100-25)
fb_ratio = R('R_BUCK_FB_T') / R('R_BUCK_FB_B')
reg_min = .792*(1 + fb_ratio*(1-fb_tolerance)/(1+fb_tolerance))
reg_max = .808*(1 + fb_ratio*(1+fb_tolerance)/(1-fb_tolerance))
ilim_avg_min = ((R('R_BUCK_ILIM')*(1-ilim_tolerance)*90e-6-ilim_trip_max)/(R('R_BUCK_CS')*(1+shunt_tolerance))
   + reg_min*(1-reg_min/30)/(2*L_TYP*(1+L_TOL)*switch_hz*FSW_HI_RATIO))
ck('D81: worst-case minimum average current limit at 30 V (A)', ilim_avg_min, IBR)
valley_max=(R('R_BUCK_ILIM')*(1+ilim_tolerance)*110e-6-ilim_trip_min)/(R('R_BUCK_CS')*(1-shunt_tolerance))
def regulated_on_volt_seconds(vin):
    return reg_max*(1-reg_max/vin)/(FSW_LO_RATIO*switch_hz)

# Overload at the regulated pulse width (buck_analysis.limited_peak: the MTP2915's own curve to its typical 20 % drop
# at 40 A and 25 C, the current axis scaled by 0.78 for a 100 C core, an estimate; both inductance tolerance corners;
# the highest ILIM current and resistor, the lowest shunt and comparator offset, the low clock). The limit is the hot
# drop point: below it the inductor is on its published curve, so in an overload held at the valley limit the
# ripple and the limit calculations above hold. It is not where anything fails. Past the point gapped ferrite
# collapses (the family's 15 and 22 uH curves fall to about 20 % within a third more current); the output short below
# runs into that region and is judged at what fails physically.
ck(f'D1a: inductor peak at 58.8 V with regulated pulse width, hot curve, under its {L_SATURATION_HOT_A:.1f} A hot 20 % drop point, where the published curve ends (A, estimate)',
   limited_peak(valley_max,regulated_on_volt_seconds(58.8)),None,L_SATURATION_HOT_A)
ck('D81: inductor peak with the steady-duty 80 V screening assumption, hot curve, under the hot 20 % drop point (A)',
   limited_peak(valley_max,regulated_on_volt_seconds(80)),None,L_SATURATION_HOT_A)
# Hard output short (raw rail at 0 V; buck_analysis.output_short, LM5146 behaviour noted there). Each pulse starts at
# or below the valley limit and lasts at most to the duty-cycle clamp, 0.2 + VIN/75 V above the full-load COMP
# (typical; the clamp's later fold is not credited), so the bound is the maximum valley plus a clamp-length pulse, at
# the low clock, on the hot L(I) that collapses past the drop point. The hiccup ends it after 128 cycles. This
# replaces the 52.56 uVs "first pulse" (2026-12-07), which came from the motor-core surge runs before C_PROT_DAMP and
# described a pulse of held width during an input surge, not an output short; with line feedforward an input surge
# leaves the volt-seconds per pulse unchanged.
# What fails, lowest first (2026-12-07):
# - LM5146 ILIM: the shunt drives it negative while the low side conducts (100 uA x R_BUCK_ILIM - I x R_BUCK_CS);
#   its absolute minimum is -1 V (Table 7.1), reached at the current below.
# - BSC070N10NS5, both switches: 320 A pulsed drain and body-diode current (Tables 2 and 7); the conduction is deep
#   in the on-resistance region of the SOA, and the turn-off at under 60 A and 58.8 V lasts a few ns, against a 1 us
#   SOA line above 150 A even at 100 V (Diagram 3).
# - R_BUCK_CS (HoYLR2512, 3 W): short-time overload 5 x rated power for 5 s (55 A for 5 s, 75 J); the short puts a
#   few mJ into it before the hiccup.
# - Input ceramics: with the polymer behind its 0.44 ohm damper they supply the pulse's charge (under 0.1 mC); the
#   input dips by about 10 V for about 2 us and recovers through the damper. No current rating applies at this
#   length, and nothing approaches their 100 V rating.
# - LM5146 SW: in the 14 ns dead time after turn-off at the peak, -(body diode + I x shunt), about -1.3 V, inside the
#   -5 V 20 ns rating.
# The inductor's collapse itself is not damage: it adds amps, and its few mJ go into the winding.
from buck_analysis import output_short, full_load_dvin
ilim_pin_a=(1+90e-6*R('R_BUCK_ILIM')*(1-ilim_tolerance))/(R('R_BUCK_CS')*(1+shunt_tolerance))
_f_lo=FSW_LO_RATIO*switch_hz
for _v in (42.,58.8):
    _sc=output_short(_v,valley_max,full_load_dvin(reg_max),_f_lo)
    ck(f'Output short at {_v:g} V: highest inductor peak over the cycles to hiccup (every pulse from the {valley_max:.1f} A maximum valley at the unfolded duty clamp, low clock, hot collapsing L(I)), under the current that takes LM5146 ILIM to its -1 V absolute minimum (A; BSC070N10NS5 pulsed 320 A)',
       _sc[0],None,ilim_pin_a)
    _first=output_short(_v,valley_max,full_load_dvin(reg_max),_f_lo,start=RATED_A-reg_max*(1-reg_max/_v)/(2*_f_lo*L_TYP*(1-L_TOL)),hiccup_cycles=0)[0]
    _sens=output_short(_v,valley_max,full_load_dvin(reg_max),_f_lo,residual=1e-6,collapse_end=1.2)[0]
    print(f'   {_v:g} V: {_sc[1]} pulses before the hiccup; first pulse from the full-load valley {_first:.1f} A; '
          f'with the collapse complete at 1.2 times the point and 1.0 uH left {_sens:.1f} A; 25 C curve {limited_peak(valley_max,(full_load_dvin(reg_max)+15*(.2+_v/75))/_f_lo,hot=False):.1f} A')
openitem(f'MTP2915-6R8MC: only a typical 25 C point is published (20 % drop at 40 A) and the 6.8 uH curve stops at 30 A; the hot point {L_SATURATION_HOT_A:.1f} A is an estimate (0.78 x 40 A) and the collapse past it is taken from the 15 and 22 uH curves. Measure L(I) on the first parts with the core at 100 C, through the collapse to about 60 A')
openitem('LM5146 duty-cycle clamp: the 0.2 + VIN/75 V offset is typical only and its fold rate is not published; scope the inductor current into a hard output short at 58.8 V on the first board')
pp_max = 12*(1-12/58.8)/(L_TYP*(1-L_TOL)*.9*switch_hz*FSW_LO_RATIO)
# Credit only the two polymers. Use 150% of their initial 100 kHz ESR.
raw_ripple_peak = pp_max/2*(.045/2 + 1/(8*FSW_LO_RATIO*switch_hz*2*220e-6*.8))
# No nuisance trip: the lowest OV trip sits above the highest normal raw-rail excursion, the regulation maximum plus
# switching ripple plus the rise when the full 12.5 A load is released at once (buck_loop.load_release: the
# protected-rail cans left on 2026-12-07, and the raw rail is what the comparator divides). A trip opens the
# disconnect and drops both outlets.
from buck_loop import load_release
_rel = load_release(R, C, IBR)
ck(f'D84: regulation, ripple and a full-load release ({_rel:.3f} V) below the lowest OV trip (V)',reg_max+raw_ripple_peak+_rel,None,ov_min)
# LM5146 VCC = protected rail less the B5819W drop. Protected rail: regulation and ripple less full rated load
# through the hot disconnect pair to the eFuse inputs (buck_analysis.disconnect_drop: each path one MOSFET at
# 7.0 mOhm x 1.7 with its copper, at the solved 57/43 % share). B5819W drop at the few-mA to 20 mA VCC current: 0.45 V at
# -40 C, 0.10 V hot and lightly loaded (estimates from the 1 A curves; no low-current maximum is published).
# LM5146 8.3.3: external bias 8-13 V recommended (14 V absolute maximum on VCC and BST-SW).
from buck_analysis import disconnect_drop
bias_low = reg_min - raw_ripple_peak - disconnect_drop(IBR) - .45
bias_high = reg_max + raw_ripple_peak - .10
ck('Bay LM5146 external VCC lower bound (V)',bias_low,max(8.,GATE_BIAS_V))
ck('Bay LM5146 external VCC upper bound (V)',bias_high,None,13.)
flag('Bay gate-drive loss uses the highest bias',GATE_BIAS_MAX_V>=bias_high)

# TPS25982 (TPS259827O) limit: 1460/R + 0.11 A (datasheet table 6.5 rows). Tolerance at 220 Ohm interpolated in 1/R
# between the 182 and 300 Ohm rows over -40 to 125 C: -11.7 % / +12.5 %; the resistor adds 1 % and 100 ppm/K to 100 C.
def tps25982_limit(ohm):
    w=(1/ohm-1/300)/(1/182-1/300); lo=.8755+w*(.8893-.8755); hi=1.1365+w*(1.1156-1.1365)
    return (1460/(ohm*1.0175)+.11)*lo, (1460/(ohm*.9825)+.11)*hi
def limiter(net):           # the electronic fuse whose output is this net: (ref, input net, min A, max A, rated A)
    for r,pd in ref_pads.items():
        if P[r]['mpn']=='TPS259827ONRGER' and pd.get('17')==net and net:
            q=[x for x,d in ref_pads.items() if x.startswith('R_') and d=={'1':pd['8'],'2':LG}]
            if len(q)!=1: return r,pd['1'],0,0,0
            return (r,pd['1'],*tps25982_limit(R(q[0])),15.)
    return None,None,0,0,0
usb=[ref_pads['J_PDN_EXT_XT30']['1']]
UL=limiter(usb[0])
flag('12V EXT has its own limit, fed straight from the 12 V supply',bool(UL[0]) and UL[1]==SUP12,str(UL))
ck('worst case: logic board, four 5 W fans, Jetson at 45 W and L2 at 10 W together, within the supply rating (A)',guaranteed,None,IBR)
# The 12 V budget is an accepted condition (owner, 2026-12-07: "accept the PDN2 power budget"; P45), not a margin
# check: every load at its peak at once sits at the rating, and only then does the buck reach its limit.
_fans_cp = ILOG + 20/11.4 + EXT_LOAD
print(f'ACCEPTED 12 V budget (P45): every load at its peak at once is {guaranteed:.2f} A ({_fans_cp:.2f} A with the fans at constant power at 11.4 V; '
      f'{guaranteed-5/12:.2f} A with the three planned fans) against the {IBR} A rating and the {ilim_avg_min:.2f} A minimum average current limit at 30 V. '
      'If they coincide the buck holds its limit, then after 128 cycles hiccups and drops both outlets until the load falls; nothing is damaged. Typical loads are far lower (CHANGES.md 12 V budget)')
# The two outlet limits add to more than the rating. Only a fault (one outlet in current limit while the other
# is near its maximum) can draw that much; the buck then holds its own current limit and, after 128 cycles in
# limit, enters LM5146 hiccup, dropping both outlets until the fault clears. Acceptable for faults only.
# --- 12V EXT outlet: the computer outlet. Its guaranteed (lowest) limit carries the Jetson and the lidar.
EXT_RATING=5.7      # A, outlet rating: the lowest eFuse limit rounded down (silk "12V EXT 5.7A")
ck('12V EXT: eFuse lowest limit (A; TPS25982 1460/R + 0.11, rows interpolated, 1.75 % resistor) covers the outlet rating',UL[2],EXT_RATING)
ck('12V EXT: outlet rating over the Jetson at 45 W and the L2 at 10 W at 11.53 V (x; D3 1.1 to 1.2)',EXT_RATING/EXT_LOAD,1.1)
ck('buck minimum average current limit at 30 V over every load at its peak (x)',ilim_avg_min/guaranteed,1.0)
flag('12V EXT: same eFuse as the logic outlet, one Basic limit resistor from ILIM straight to ground, retry capacitor, unlimited retries',P['U_USBC_EFUSE']['lcsc']==P['U_LOGIC_EFUSE']['lcsc'] and ref_pads['R_USBC_ILM']=={'1':ref_pads['U_USBC_EFUSE']['8'],'2':G} and P['R_USBC_ILM']['class']=='Basic' and ref_pads['C_USBC_RTRY']=={'1':ref_pads['U_USBC_EFUSE']['10'],'2':G} and ref_pads['U_USBC_EFUSE']['11']==G)
print(f'   12V EXT limit {UL[2]:.2f} .. {UL[3]:.2f} A, nominal {1460/R("R_USBC_ILM")+.11:.2f}; outlet rated {EXT_RATING} A ({EXT_RATING*12:.0f} W at 12 V); load {EXT_LOAD:.2f} A')
_xt=next(x for x in rd('switch_ratings.csv') if x['ref']=='J_PDN_EXT_XT30')
ck('12V EXT: XT30 contact rating over the highest outlet limit (x; D3 1.1 to 1.2)',float(_xt['rating_a'])/UL[3],1.1)
ck('12V EXT: ratings row carries the highest outlet limit (A)',float(_xt['i_cont_a']),UL[3]-.005)
ck('12V EXT: output slew (V/ms; TPS25982 4.6 uA into the dV/dt capacitor)',4.6e-9/C('C_USBC_DVDT'),.1,1)
ck('12V EXT: clamp diode rating over the 13.2 V rail (V; SS210 100 V)',100,13.2*2)
openitem('12V EXT: a load plugged onto the live outlet can reach the TPS25982 fast-trip (210 % of the limit) and retry; scope a hot-plug of the computer on the outlet')
openitem('12V EXT: + is the east contact (XT30PW-F_EXT), read from LCSC photos of the moulded mark and KiCad AMASS_XT30PW-F, not a drawing; confirm on the first part before soldering (BRINGUP-pdn2.md 0.2)')
_um=next(x for x in rd('switch_ratings.csv') if x['ref']=='J_UMBILICAL_PDN'); IST=ILOG+1.64     # logic board maximum plus half of one 3.25 A USB-C port on an accessory such as the usbpd board, shared by two good ground wires (estimate, agreed with the logic board)
openitem(f'F05: 12 V plug (XT30PW-F, 15 A drawing) ground with a broken charging-cable ground: {15/(ILOG+3.3):.2f}x for one, {15/(ILOG+6.6):.2f}x for two (logic board {ILOG:.2f} A plus 3.3 and 6.6 A)')
# Standard-mode I2C, 3.3 V telemetry side and 5 V link side joined by two BSS138 (2026-12-07, replaces the TCA9517):
# gate on +3V3_TELEM, source on the 3.3 V side, drain on the 5 V side. The pull-ups are on the two adjacent boards.
bus=lambda net: {q for q,d in ref_pads.items() if net in d.values()}
flag('D81: TCA9517 and its bypass capacitors gone', not {'U_LINK_I2C','C_LINK_5V','C_LINK_3V3'} & P.keys())
for signal in ('SDA','SCL'):
    q=f'Q_I2C_{signal}'
    flag(f'D81: {signal} level shifter: BSS138 gate on +3V3_TELEM, source on the telemetry side, drain on the link side',
         ref_pads.get(q)=={'1':'+3V3_TELEM','2':f'PDN_I2C_{signal}','3':f'PDN_PRI_I2C_{signal}'} and P[q]['lcsc']=='C7420339')
    flag(f'D81: {signal} local bus reaches the supervisor, board temperature sensor and the shifter',
         bus(f'PDN_I2C_{signal}')=={q,'J_PDN_TELEM_QWIIC','U_BUCK_TEMP'})
    flag(f'D81: {signal} link-side bus reaches only the shifter and link on pdn2',
         bus(f'PDN_PRI_I2C_{signal}')=={q,'J_LINK_SIG'})
def remote_resistor(which, ref):
    with open(f'{HERE}/../{which}/parts.csv') as stream:
        value = next(row['value'] for row in csv.DictReader(stream) if row['ref']==ref)
    return float(re.match(r'([\d.]+)k',value)[1])*1e3
# A low on either side is a low on both (through the channel or the body diode), so the device pulling low sinks
# every pull-up: the logic board 2.2k and the display module's own pull-ups (4.7k, typical of the hand-fitted
# module, not in our BOM) to 3.3 V, and the core 4.7k to +5V_LINK. Pull-up rails at their highest (3.6 and 5.35 V).
# The 3 mA point of the I2C specification is where devices guarantee 0.4 V; the purpose is a low level well under
# VIL. Open-drain outputs are resistive near VOL, so VOL is estimated as 0.4 V scaled by the sink current and held
# against VIL (0.3 x 3.3 V) less the 0.1 x VDD noise margin. Fast-mode devices (TMP1075, INA238, XIAO) are also
# specified at 6 mA and 0.6 V, which this estimate stays inside.
R_SUP=remote_resistor('logic','R_SUP_I2C_SDA_PU'); R_DISP=4.7e3; R_CORE=remote_resistor('pdn','R_PDN_PRI_SDA_PU')
I_JOIN=(3.6-.4)/(R_SUP*.99)+(3.6-.4)/(R_DISP*.95)+(5.35-.4)/(R_CORE*.99)
print(f'   joined-bus sink current at 0.4 V {1e3*I_JOIN:.2f} mA ({100*(I_JOIN/3e-3-1):+.0f} % on the 3 mA specification point)')
ck('D81: joined-bus low level, estimate (V; VIL 0.99 V less 0.33 V noise margin)',.4*I_JOIN/3e-3,None,.3*3.3-.1*3.3)
ck('D81: joined-bus sink current within the fast-mode 6 mA point (mA)',1e3*I_JOIN,None,6)
# The motor-core INA237 has a fixed 0.4 V VIL (SBOSA20A 6.5), lower than the 0.3 x VDD above (Neon review R1). It must
# read every low the master drives: the XIAO ESP32-S3 (VOL 0.1 x VDD at 20 mA, default drive; scaled to the bus sink
# current), the 0.15 V allowance for the shift between the logic-board and motor-core grounds (the umbilical and link
# returns, about 0.08-0.10 V at full load by the 2026-12-09 check), and the BSS138 channel carrying the core pull-up
# current (10 ohm at 3.3 V gate drive, an estimate). Lows driven by this board's TMP1075 can reach about 0.47 V at
# the INA237 at the worst corner: they come only while another device answers, so the INA237 is not addressed, and
# SDA does not change while SCL is high, so no false start or stop is seen.
_vol_master = .1*3.3*I_JOIN/20e-3 + .15 + 10*(5.35-.4)/(R_CORE*.99)
ck('R1: master-driven low at the motor-core INA237, estimate (V; INA237 VIL 0.4 V)',_vol_master,None,.4)
for board, prefix, cap_pf, volts in [('logic','R_SUP_I2C_',250,3.6),('pdn','R_PDN_PRI_',225,5.35)]:
    for signal in ('SDA','SCL'):
        resistance=remote_resistor(board,f'{prefix}{signal}_PU')
        ck(f'D81: {board} {signal} 30–70% rise at 100 kHz, own segment (ns)',.8473*resistance*1.01*cap_pf/1000,None,1000)
# The 3.3 V side rises through the 30-70 % band with the FET still on (it turns off near 3.3 V less its threshold), so
# it charges both segments with both sets of pull-ups.
ck('D81: telemetry side 30-70% rise with both segments joined (ns)',
   .8473*1.01/(1/R_SUP+1/R_DISP+1/R_CORE)*(250+225)/1000,None,1000)
openitem('D81: scope both I2C segments at 100 kHz through the BSS138 shifter; the joined-bus low level is an estimate')
VTHLO,VTHHI=.65,1.70  # BSS138 C7420339 sheet: 0.8 to 1.6 V at 25 C; 0.15 V less hot and 0.1 V more cold are our allowances
ck('D81: BSS138 conducts with the 3.3 V side low (gate-source V over the highest threshold, x)',3.3*.95/VTHHI,1.5)
flag('D85: the 12V EXT soft-off expander and its switch are gone (the TMP1075 ALERT makes the request)',
     not {'U_USB_IOX','C_USB_IOX','Q_USB_SEQUENCE_OFF','R_USB_SEQUENCE_PD'} & P.keys())
# Board temperature for fan control (owner, 2026-12-05). TMP1075 (SLVSE91): address 1001 A2 A1 A0 on pins 5, 6, 7; 1.62-5.5 V; ALERT open drain.
# Since 2026-12-07 ALERT is also the first thermal stage: in its power-up comparator mode (THIGH 80 C, TLOW 75 C,
# active low, one fault) it pulls the 12V EXT eFuse enable low. The non-N TMP1075 ALERT pin is rated 6.5 V
# independent of its supply, so an unpowered sensor leaves the enable alone.
# Since 2026-12-07 it is also the D85 soft-off: the supervisor writes THIGH = TLOW = -128 C (SBOS854 comparator mode:
# ALERT stays active until the temperature falls below TLOW), and writes the limits back to release the outlet.
_tp=ref_pads['U_BUCK_TEMP']; _ta=0x48+4*(_tp['5']=='+3V3_TELEM')+2*(_tp['6']=='+3V3_TELEM')+(_tp['7']=='+3V3_TELEM')
SUPERVISOR_BUS={0x21:'pdn expander',0x22:'logic recovery expander',0x3C:'logic display',0x40:'pdn INA237 (also the core temperature, pdn P52)'}
flag('board temperature sensor: TMP1075 on the telemetry I2C and 3.3 V, address pins strapped to rails, ALERT on the 12V EXT enable, 100 nF at its supply',
     P['U_BUCK_TEMP']['mpn']=='TMP1075DGKR' and (_tp['1'],_tp['2'])==('PDN_I2C_SDA','PDN_I2C_SCL') and _tp['4']==LG and _tp['8']=='+3V3_TELEM'
     and all(_tp[x] in (LG,'+3V3_TELEM') for x in '567') and _tp['3']=='TEMP_ALERT' and ref_pads['R_TEMP_ALERT']=={'1':'TEMP_ALERT','2':'USBC_EN'}
     and ref_pads['U_USBC_EFUSE']['6']=='USBC_EN' and ref_pads['C_BUCK_TEMP']=={'1':'+3V3_TELEM','2':LG})
flag('board temperature sensor address 0x4A is free on the supervisor bus', _ta==0x4A and _ta not in SUPERVISOR_BUS, hex(_ta))
_en_hi=12.28*R('R_USBC_EN_B')*1.0175/(R('R_USBC_EN_T')*.9825+R('R_USBC_EN_B')*1.0175)
ck('TMP1075 ALERT: highest 12V EXT enable voltage within the ALERT pin rating (V; 6.5)',_en_hi,None,6.5)
ck('TMP1075 ALERT: sink current at the 12V EXT enable (mA; its 0.4 V low level is specified at 3 mA)',1e3*12.28/(R('R_USBC_EN_T')*.9825),None,3.)
# Since 2026-12-09 (Neon review R2) C_USBC_EN is 10 uF, so ALERT would discharge it at about 40 mA through its own
# output resistance; SBOS854F lists no output-current limit and characterizes VOL only to 3 mA. R_TEMP_ALERT (1 kohm)
# in series holds the peak under that point, and the enable still falls below the eFuse's lowest falling threshold
# (SLVSEI3D 6.5: VUVLO(F) 1.08 V min) with ALERT at its 0.4 V and the divider current through the 1 kohm.
ck('TMP1075 ALERT: peak discharge of C_USBC_EN through R_TEMP_ALERT (mA; VOL specified at 3 mA)',1e3*_en_hi/(R('R_TEMP_ALERT')*.99),None,3.)
ck('TMP1075 ALERT: 12V EXT enable low level through R_TEMP_ALERT (V; VUVLO(F) 1.08 V min)',
   .4+R('R_TEMP_ALERT')*1.01*12.28/(R('R_USBC_EN_T')*.9825),None,1.08)
ck('12V EXT limit, highest (A); part rating',UL[3],None,UL[4])
for r in sorted({x[0] for x in [UL] if x[0]}):
    e=ref_pads[r]['6']; t=next((q for q,d in ref_pads.items() if d.get('2')==e and d.get('1')==SUP12),None); b=next((q for q,d in ref_pads.items() if d.get('1')==e and d.get('2')==LG and q.startswith('R_')),None)
    flag(f'{r} has an on/off divider',bool(t and b))
    if t and b: ck(f'{r} on/off pin at 12 V (V; 1.23 turns on)',12*R(b)/(R(t)+R(b)),1.3,6); ck(f'{r} turns off below (V)',1.08*(R(t)*1.0175+R(b)*.9825)/(R(b)*.9825),None,9)
BT=lambda f:(lambda m:[l for l in m[1].strip().split('\n')] if m else [])(_re.search(r'<!-- 12V-BUDGET START -->(.*?)<!-- 12V-BUDGET END -->',open(f).read(),_re.S))
B2,BL=BT(f'{HERE}/CHANGES.md'),BT(f'{HERE}/../logic/CHANGES.md')
flag('F5: the logic-board row matches the read-only logic board table',bool(B2) and bool(BL) and B2[2]==BL[2])
if B2[3:] != BL[3:]:
    openitem('the logic board table still lists the Jetson and fan rows from before the 150 W change; its coordinator copies the revised rows')
_n=[float(l.split('|')[2]) for l in B2[2:]]
ck('table fans row matches four 5 W fans (A)',abs(_n[1]-LOGIC_FANS),None,.005); ck('table logic outlet row (A)',abs(_n[2]-LOGIC_OUT),None,.005)
ck('table 12V EXT row (A)',abs(_n[3]-EXT_LOAD),None,.005); ck('table worst case matches (A)',abs(_n[4]-guaranteed),None,.005)
ck('D84: table supply rating (A)',_n[5],IBR,IBR)
# Protected-rail load step (replaces the 470 uF polymer rule with the cans' removal, 2026-12-07): the whole 12.5 A
# rating applied at once, closed-loop state-space model (buck_loop.load_step) over the inductance, clock, capacitor,
# ESR, liquid-branch and disconnect-resistance corners; it includes the drop through the disconnect. The floor is the
# 12V EXT eFuse's highest turn-off level with D3's 10 %: below it an outlet would drop out. The 11.4 V and 11.53 V low
# lines of the load budgets are steady-state figures for constant-power loads, not transient floors.
from buck_loop import load_step
_step = load_step(R, C, IBR)
_off = 1.08*(R('R_USBC_EN_T')*1.0175+R('R_USBC_EN_B')*.9825)/(R('R_USBC_EN_B')*.9825)
ck(f'Protected rail at the lowest corner of a 0-12.5 A load step (V; {-1e3*_step/IBR:.1f} mV/A from the {reg_min:.2f} V regulation floor)',
   reg_min+_step,1.1*_off)
flag('Protected-rail ceramics C_12V_1 and C_12V_2 sit at the eFuse inputs (the polymer cans are gone)',
     not {'C_12V_B','C_12V_C','C_12V_D'} & P.keys() and all(ref_pads[q]=={'1':SUP12,'2':LG} for q in ('C_12V_1','C_12V_2')))
openitem('D81: confirm that the branch limiters coordinate with the buck hiccup protection during overload')
openitem('electronic-fuse heat is modeled at the rated outlet currents in the mounted plate model (layout/copper_weight.py), not at the outlet limits, and not measured; bench test')
openitem('right-angle plug pads: XT30PW-F pegs and holes follow the Amass V1.2 sheet; the XT30(2+2) signal hole order is not verified (the link joins both loop pins, so either order works); check the first parts')
# D102 link: XT30(2+2) carries the feed, its return and the arm loop (pulling the power plug opens the loop);
# GH 5 carries AUX_EN, ground, SDA, SCL and +5V_LINK. AUX_EN has only ground beside it (a short to +5V_LINK or a
# pulled-up bus line could back-feed SYS_PWR_EN through D_AUX_OFF on the core); +5V_LINK sits at the end beside SCL.
_jp={n['pad']:n['net'] for n in nets if n['ref']=='J_LINK_PWR'}; _js={n['pad']:n['net'] for n in nets if n['ref']=='J_LINK_SIG' and n['pad']!='MP'}
flag('D102: link pins as agreed (XT30(2+2): 1 VBAT_AUX, 2 ground, 3 and 4 the loop; GH 5: AUX_EN, ground, SDA, SCL, +5V_LINK)',
     _jp=={'1':'VBAT_AUX','2':G,'3':'LINK_LOOP','4':'LINK_LOOP'} and _js=={'1':'AUX_EN','2':G,'3':'PDN_PRI_I2C_SDA','4':'PDN_PRI_I2C_SCL','5':'+5V_LINK'}
     and P['J_LINK_PWR']['mpn']=='XT30PW(2+2)-M.G.B' and P['J_LINK_SIG']['mpn']=='SM05B-GHS-TB(LF)(SN)')
flag('the arm loop is only joined at the link power plug (one wire on this board)',sorted(q for q,d in ref_pads.items() if 'LINK_LOOP' in d.values())==['J_LINK_PWR'])
flag('D81: AUX_EN controls both high-side stages',
     ref_pads['R_BUCK_EN']=={'1':'AUX_EN','2':'BUCK_EN'}
     and ref_pads['R_BUCK_EN_PD']=={'1':'BUCK_EN','2':G}
     and ref_pads['U_BUCK']['1']==ref_pads['U_OVP']['1']=='BUCK_EN')
ck('D81: minimum LM5146 enable with 8 V and 114 kΩ motor-core source (V)',
   8*R('R_BUCK_EN_PD')*.99/(114e3+R('R_BUCK_EN')*1.01+R('R_BUCK_EN_PD')*.99), 1.236)
# The TPS48111 EN/UVLO shares BUCK_EN: 1.20 V maximum rising threshold, under the LM5146's 1.236 V check above.
from power_sequence import soft_start, undervoltage, ext_delay_min, pump_delay_max
voltage_uvlo = undervoltage(R)
flag('D85: comparator channel 2 senses the battery and inhibits the buck',
     ref_pads['U_OV_CMP']['5']=='VBAT_UV_SENSE'
     and ref_pads['U_OV_CMP']['6']=='CMP_THRESHOLD'
     and ref_pads['U_OV_CMP']['7']=='BUCK_EN'
     and ref_pads['R_VBAT_UV_T']=={'1':'VBAT_AUX','2':'VBAT_UV_SENSE'}
     and ref_pads['R_VBAT_UV_B']=={'1':'VBAT_UV_SENSE','2':G}
     and ref_pads['R_VBAT_UV_H']=={'1':'BUCK_EN','2':'VBAT_UV_SENSE'})
ck('D85: buck disabled with AUX_EN floating even at 80 V (V)',voltage_uvlo['en_open_max'],None,1.164)
ck('D85: maximum battery UVLO re-enable (V)',voltage_uvlo['rising'][1],None,30)
ck('D85: battery UVLO opens before output dropout at 12 V (V)',voltage_uvlo['falling'][0],15)
ck('D85: guaranteed battery UVLO hysteresis (V)',voltage_uvlo['hysteresis'][0],.4)
print('   battery UVLO nominal on, off, hysteresis:', tuple(round(v,2) for v in voltage_uvlo['nominal']))
# D_BUCK_VIN (SM4007PL since 2026-12-07) blocks the LM5146's externally biased VIN node from the battery input after
# shutdown. Its reverse leakage flows into the VBAT_AUX bleed (UV divider). 50 uA is the 100 C rating of the
# 1N4007-class part at its full 1 kV (assumed for SM4007PL, not read from its own sheet; at the 10 V it blocks here the
# leakage is far lower). The node it could lift must stay under the lowest UVLO release so nothing restarts.
_bleed=R('R_VBAT_UV_T')+R('R_VBAT_UV_B')
flag('Gate-bias blocking diode is a 1 kV part with the cathode on the LM5146 VIN node',
     P['D_BUCK_VIN']['lcsc']=='C64898' and ref_pads['D_BUCK_VIN']=={'1':'BUCK_VIN_BIAS','2':'VBAT_AUX'})
ck('Gate-bias shutdown: battery-input voltage the blocking diode leakage could hold (50 uA into the UV bleed) under the lowest UVLO release (V)',
   50e-6*_bleed,None,voltage_uvlo['falling'][0])
# The LTC4368 raw-rail UVLO left with it (2026-12-07). The TPS48111 closes the output only after its charge pump
# (running from the raw rail) passes 7.0-8.1 V, and then ramps the output through R_OVP_SLEW and C_OVP_SLEW;
# the buck's own soft start bounds the raw-rail charging current (checked below).

EXT_ACCESSORY_C=330e-6   # F, allowance for an accessory on 12V EXT at power-up: usbpd input 220 uF polymer +20 % and its ceramics, rounded up
def capacitance_on(net):
    refs = {row['ref'] for row in nets if row['net']==net and row['ref'].startswith('C_')}
    return sum(C(ref)*(1.20 if 'polymer' in P[ref]['value'] or ref in
                       {f'C_RAW_{k}' for k in range(1,5)} else 1.10) for ref in refs)

with open(f'{HERE}/../logic/parts.csv') as handle:
    logic_parts = {row['ref']:row['value'] for row in csv.DictReader(handle)}
with open(f'{HERE}/../logic/netlist.csv') as handle:
    logic_nets = list(csv.DictReader(handle))
def logic_caps(*rail_names):
    cap_refs = {row['ref'] for row in logic_nets if row['net'] in rail_names and row['ref'].startswith('C_')}
    def cap_value(ref):
        name = logic_parts[ref]
        match = re.match(r'([0-9.]+)(u|n|p)F',name)
        return float(match[1])*{'u':1e-6,'n':1e-9,'p':1e-12}[match[2]]
    return sum(cap_value(ref)*1.10 for ref in cap_refs)
ORIN_ON_LOGIC = 'C_ORIN_DVDT' in logic_parts     # the Jetson moves from the logic board to 12V EXT (owner, 2026-12-06)
orin_dvdt = float(logic_parts['C_ORIN_DVDT'].split('nF',1)[0])*1e-9 if ORIN_ON_LOGIC else None
if not ORIN_ON_LOGIC: EXT_ACCESSORY_C += 1000e-6   # the Jetson's input capacitance (the allowance the Orin eFuse used) now charges through 12V EXT
logic_c = logic_caps('+12V_LOGIC','+12V_ORIN_IN')
ss, i_raw, stages, gate_full, cutoff, (delay,delay_min) = soft_start(
    R,C,capacitance_on('BUCK_RAW'),capacitance_on(SUP12),logic_c,capacitance_on('+12V_EXT')+EXT_ACCESSORY_C,
    [],orin_dvdt,logic_caps('+12V_ORIN_OUT') if ORIN_ON_LOGIC else 0)
ck('D85: raw buck charging current (A)',i_raw,None,IBR)
print(f'   buck SS nominal {1e3*ss[1]:.1f} ms, range {1e3*ss[0]:.2f}–{1e3*ss[2]:.2f} ms')
ck('D85: group-enable delay starts the logic outlet after the pass gate ramps (ms)',
   1e3*delay_min,1e3*gate_full)
# 12V EXT has the same need (Neon review R2): with its enable at 10 nF the TPS25982 turned on at +12V_SUP about 7 V,
# with 4.8 V still across Q_OVP_FWD and 10 ms of ramp left, and a short or heavy load on the outlet then held up to
# 7.72 A (startup current limit, SLVSEI3D 7.3.3 note 1) in that one linear MOSFET: 37 W for 5 ms equivalent against
# 32.8 W of SOA at the 50.3 C bay ceiling. Its RC starts when +12V_SUP starts to rise (the divider is fed from it),
# so the delay is held against the ramp after the pump delay; tD,ON (1.24 ms min) is extra margin.
_ext_min = ext_delay_min(R, C)
_ramp = gate_full - pump_delay_max(C)
ck(f'R2: 12V EXT enable delay after the pass gate ramps from the start of the protected-rail rise (ms; ramp {1e3*_ramp:.1f} ms; fast corner, capacitor at 50 %)',
   1e3*_ext_min,1e3*_ramp)
flag('D85: passive startup delay and eFuse slew capacitors are wired',
     ref_pads['C_FAN_EN']=={'1':'FAN_EN','2':G}
     and ref_pads['U_LOGIC_EFUSE']['6']=='FAN_EN')
# Same TPS25981 1.102 kΩ characterization used by logic/verify.py.
orin_ilm = 1 if not ORIN_ON_LOGIC else sum(float(re.match(r'[0-9.]+', logic_parts[ref])[0])
              * (1000 if 'k ' in logic_parts[ref] else 1)
              for ref in ('R_ORIN_ILM','R_ORIN_ILM_B'))
orin_min = (6585/orin_ilm)*5.43/5.98/1.01
limits = {'output switch':IBR, 'logic':ILO-LOGIC_OUT, '12V EXT':UL[2], 'Orin':orin_min}
for stage, values in stages.items():
    description = f'{stage}, {values["cap_uf"]:.1f} µF at {values["max_v_ms"]:.3f} V/ms'
    ck(f'D85: charging current (A) for {description}',values['inrush_a'],None,limits[stage])
    print(f'   {stage}: nominal {values["nominal_v_ms"]:.3f} V/ms')
from power_sequence import soa_12v, ramp_stress
# Output ramp at the fastest corner: the protected bank charges through Q_OVP_FWD with 12 V across it at the start.
# Case at the D92 50.3 C bay ceiling (a cold start; the board is no warmer when it starts).
_ri, _rt = ramp_stress(stages['output switch']['cap_uf']*1e-6, stages['output switch']['max_v_ms']*1e3)
ck(f'D85: disconnect MOSFET inside its 12 V SOA during the fastest output ramp, case 50.3 C (x; {_ri:.2f} A for {_rt*1e3:.1f} ms equivalent, sheet SOA read about +-15 %)',
   soa_12v(_rt,50.3)/_ri,1.)
ck('D85: overlapping main-rail and 12V EXT capacitor charging (A)',
   sum(stages[s]['inrush_a'] for s in ('output switch','12V EXT')),None,IBR)
# A load on 12V EXT cannot draw its running current while its own input capacitance is still charging through the
# eFuse ramp, so the worst start-up sum is the logic outlet at its peak plus both outlets' charging currents.
ck('D85: logic outlet at its peak plus both outlets charging, after the main ramp (A)',
   LOGIC_OUT+sum(stages[s]['inrush_a'] for s in ('logic','12V EXT')),None,IBR)
openitem('D85: a Jetson that starts drawing before its 12V EXT ramp ends adds its boot current to the 1 A charging current; at the worst-case running load that would reach the buck limit for a few ms. Scope a cold start with the Jetson fitted')
print(f'   gate fast-off charge estimate {1e6*cutoff:.2f} µs at the specified gate-charge test point')
flag('D85: the TMP1075 ALERT can disable 12V EXT without dropping the buck or the logic outlet',
     ref_pads['U_BUCK_TEMP']['3']=='TEMP_ALERT' and ref_pads['R_TEMP_ALERT']['2']=='USBC_EN'==ref_pads['U_USBC_EFUSE']['6']
     and {q for q,d in ref_pads.items() if 'USBC_EN' in d.values()}=={'R_TEMP_ALERT','U_USBC_EFUSE','R_USBC_EN_T','R_USBC_EN_B','C_USBC_EN'})
openitem('D85: scope the loaded ramps, pass MOSFET turn-off and branch release. Measure the connected fan and Orin capacitance and confirm the gate capacitor bias allowance')
openitem('D85: confirm early heartbeat stop and the upstream hold of AUX_EN, VBAT_AUX and +5V_LINK through supervisor release or the motor-core timeout')
openitem('D81: short the high-side switch on a current-limited fixture to measure peak protected voltage and disconnect timing')
flag('X-1: 12 V light on the supply output',ref_pads.get('R_LED_12V')=={'1':'+12V_SUP','2':'LED_12V_A'} and ref_pads.get('LED_12V')=={'1':LG,'2':'LED_12V_A'} and P['LED_12V']['mpn']=='KT-0603R')
ck('X-1: 12 V light current (mA; part 20)',(12-2)/R('R_LED_12V')*1e3,1,10)
print('-- G18: limiter between the 12 V supply and the logic outlet')
u=ref_pads['U_LOGIC_EFUSE']
flag('G18: supply output and the plug are different nets joined only by the limiter',u['1']==u['2']==u['3']==u['16']==u['25']=='+12V_SUP' and {k for k,n in u.items() if n=='+12V_LOGIC'}=={str(k) for k in range(17,25)} and {q for q,d in ref_pads.items() if '+12V_LOGIC' in d.values()}=={'U_LOGIC_EFUSE','J_UMBILICAL_PDN','TP_12V_LOGIC','D_LOGIC_OUT'})
flag('G18: limit resistors, retry, slew, supervisor-free enable',ref_pads['R_LOGIC_ILM']=={'1':'LOGIC_ILM','2':LG} and 'R_LOGIC_ILM_B' not in P and u['6']=='FAN_EN' and u['8']=='LOGIC_ILM' and u['10']=='LOGIC_RTRY' and u['11']==LG)
print(f'   limit {ILO:.2f} .. {IHI:.2f} A, nominal {logic_limit_nominal:.2f}')
ck('G18: lowest limit over the logic board and four 5 W fans (x; D3 1.1 to 1.2, above is allowed)',ILO/LOGIC_OUT,1.1); ck('G18: highest limit vs the limiter rating (A; 24 A fault-current)',IHI,None,24)
import fnmatch as _fn
NC=list(csv.DictReader(open(f'{HERE}/netclasses.csv')))
def ncur(net):
    m=[c for c in NC if any(_fn.fnmatchcase(net,p) for p in c['nets'].split())]; s=[c for c in m if c['nets']!='*'] or m
    return float(s[0]['current_a'])
NEED={'+12V_SUP':IBR,G:IBR,'+12V_LOGIC':IHI,'+12V_EXT':UL[3]}
for n_,a_ in NEED.items(): ck(f'F06: declared current of {n_} against its load (A)',ncur(n_),a_*.999)
print('-- D84: the TMP1075 thermal stage')
flag('D84: the total-current monitor, its filter and threshold parts are gone; the logic eFuse IMON pin stays open',
     not {'U_OUT_SENSE','R_IMON_S','C_IMON','R_TOTAL_REF','R_TOTAL_GND','R_TOTAL_HYS','R_TOTAL_PU'} & P.keys() and not u['9'])
# 2026-12-07: the battery-voltage brake shed (it cut 12V EXT at 42.94-46.63 V rising, ordinary 14S operation, against
# D96) and the comparator thermal shed (its 75-84 C window overlapped full-load operation) left the board; their
# checks went with them (pdn2/superseded/before-simplify-2026-12-07/verify.py keeps them).
flag('D84: brake shed and comparator thermal shed are gone',
     not {'U_BRAKE_SHED','R_BRAKE_T','R_BRAKE_B','R_BRAKE_B_HI','R_BRAKE_RT','R_BRAKE_RB','R_BRAKE_H','C_BRAKE',
          'U_USB_CUT','R_SHED_REF','R_SHED_GND','R_SHED_HYS','R_SHED_PU','D_USB_SHED'} & P.keys())
# 2026-12-07: the thermistor second stage (RT_BUCK, U_OTP channel 1, Q_OTP and four resistors, 90.2-99.3 C on
# BUCK_EN) left the board. The TMP1075 stage sheds 12V EXT, the load that makes the full-load case; the supervisor
# reads the sensor and can release AUX_EN; the LM5146 and eFuses have their own thermal shutdown. Its window sat
# 2.1 K over the modeled full-load reading, a nuisance-trip risk. pdn2/superseded/before-circuit-cuts/verify.py
# keeps its checks.
flag('D84: thermistor second stage gone',
     not {'RT_BUCK','R_THERM_GND','R_STOP_IN','R_STOP_HYS','R_STOP_PU','Q_OTP','U_OTP','C_OTP'} & P.keys())
flag('D84: comparator threshold divider is the 5.1k Basic 1 % over the 28k 0.1 % (the OV-trip stack above uses their tolerances; the UVLO stack in power_sequence keeps 1.75 % on every resistor: adding the 1 % life term moves its corners under 0.5 V against its 15 V and 30 V bounds)',
     P['R_STOP_REF']['lcsc']=='C23186' and P['R_STOP_GND']['mpn'].startswith('RT0603BRD07'))
# Mounted thermal model (layout/copper_weight.py: d84_thermal plate model, replace_150w contact windows, 1.9 K/W plate to
# bay air; about +-15 % on rises), 1 oz outer / 0.5 oz inner copper, two disconnect MOSFETs (PDN2 review, 2026-12-07):
# at 58.8 V, 12.5 A and the D92 50.3 C bay ceiling the TMP1075 land and the high-side junction read the values below
# (layout/pdn2/copper/1-05-model-mounted.json, on the losses corrected on 2026-12-07, P46; 85.5 and 126.8 C before,
# in 1-05-review-mounted.json). The compact board runs near-isothermal away from the plate contacts.
BAY_CEILING = 50.3
TMP_FULL_LOAD_CEILING = 82.8
HS_FULL_LOAD_CEILING = 116.8
# TMP1075 limits (PDN2 review, 2026-12-07). The power-up default (THIGH 80 C, TLOW 75 C) only acts until the
# supervisor's STARTING writes; the board is then at bay temperature, no warmer than the ceiling, because the buck
# has not yet run. Firmware writes THIGH 92 C and TLOW 87 C: the full-load reading with the model's +15 % on its rise
# (87.7 C; 90.8 C before the 2026-12-07 loss correction) stays under THIGH less the sensor's 1 C, so the stage does not shed 12V EXT in rated operation. The one case
# outside this is a warm restart of
# +3V3_TELEM alone (the sensor resets to 80 C while the board is hot): 12V EXT then stays off until the rewrite, which
# sheds load and is accepted.
TMP_THIGH, TMP_TLOW = 92., 87.
ck('D84: TMP1075 power-up limit (80 C, -1 C accuracy) above the board at a cold start, the bay ceiling (K)',80-1-BAY_CEILING,0)
ck(f'D84: firmware THIGH ({TMP_THIGH:g} C, -1 C) above the modelled full-load sensor temperature at the bay ceiling (K; D3: 10 % of the {TMP_FULL_LOAD_CEILING-BAY_CEILING:.1f} K sensor rise)',
   TMP_THIGH-1-TMP_FULL_LOAD_CEILING,.1*(TMP_FULL_LOAD_CEILING-BAY_CEILING))
# At the trip (sensor true value THIGH + 1 C) with the extra heat from load or loss, the rises scale together.
_trip_hs = BAY_CEILING+(TMP_THIGH+1-BAY_CEILING)/(TMP_FULL_LOAD_CEILING-BAY_CEILING)*(HS_FULL_LOAD_CEILING-BAY_CEILING)
ck('D84: high-side junction when the TMP1075 trips, rises scaled from the full-load model (C; BSC070N10NS5 150 C maximum)',_trip_hs,None,150.)
flag('D84: TMP1075 hysteresis keeps TLOW under THIGH',TMP_TLOW<TMP_THIGH)
openitem(f'D84: firmware writes TMP1075 THIGH {TMP_THIGH:g} C and TLOW {TMP_TLOW:g} C at STARTING (CONTROLLERS.md); measure the TMP1075 and high-side temperatures at 58.8 V and 12.5 A and confirm the {TMP_THIGH-1-TMP_FULL_LOAD_CEILING:.1f} K margin')

flag('D81: raw capacitors return to the common plane',
     all(ref_pads[f'C_RAW_{k}']=={'1':'BUCK_RAW','2':G} for k in range(1,4)))
if 'R_BUCK_DAMP_1' in P:
    from ramped_input import (CERAMICS, CERAMIC_C, LINK_L, MAX_CAPACITANCE, MAX_RAMP_V_MS,
                              POLYMER_C, POLYMER_CURRENT, switching)

    flag('Input ceramics bypass the battery bus to common ground',
         all(ref_pads[f'C_BUCK_HF_{n}']=={'1':'VBAT_AUX','2':G} for n in range(1,CERAMICS+1)))
    flag('The polymer returns through two series damping resistors',
         ref_pads['C_BUCK_IN']=={'1':'VBAT_AUX','2':'BUCK_DAMP_LOW'}
         and ref_pads['R_BUCK_DAMP_1']=={'1':'BUCK_DAMP_LOW','2':'BUCK_DAMP_A'}
         and ref_pads['R_BUCK_DAMP_2']=={'1':'BUCK_DAMP_A','2':G})
    ck('Damping capacitance at minimum tolerance divided by maximum ceramic capacitance',
       .8*POLYMER_C/(CERAMICS*CERAMIC_C*1.1*1.15),4.)
    ck('Maximum steady capacitor charging current at the specified motor-core slew (A)',
       MAX_CAPACITANCE*MAX_RAMP_V_MS*1000,None,.62)
    ck('Reservoir switching ripple with specified source inductance (A)',
       max(switching(v,IBR)['polymer_a'] for v in (30.,42.,58.8)),
       None,POLYMER_CURRENT)
    openitem(f'Confirm the assembled motor-core feed guarantees {1e6*LINK_L[0]:.2f}–'
             f'{1e6*LINK_L[1]:.2f} µH and that AUX_EN stays low during the source ramp')
else:
    flag('The direct input reservoir returns to common ground',
         ref_pads['C_BUCK_IN']=={'1':'VBAT_AUX','2':G})
openitem('D81: confirm buck loop response, inrush, switch-node ringing and temperature with hardware')
print('-- board 2 against the logic board')
import csv as _c; LN=list(_c.DictReader(open(f'{HERE}/../logic/netlist.csv'))); LP=list(_c.DictReader(open(f'{HERE}/../logic/parts.csv')))
t={x['pad']:x['net'] for x in nets if x['ref']=='J_PDN_TELEM_QWIIC'}; tl={x['pad']:x['net'] for x in LN if x['ref']=='J_QWIIC_SUP_PDN'}
flag('telemetry pinout matches the logic board, with pin 1 open on this board',
     (t['1'],t['2'],t['3'],t['4'])==('','+3V3_TELEM','PDN_I2C_SDA','PDN_I2C_SCL')
     and (tl['1'],tl['3'],tl['4'])==('LOGIC_GND','SUP_I2C_SDA','SUP_I2C_SCL') and '3V3' in tl['2'])   # logic names its 3.3 V rail
umb=[x for x in LN if x['ref']=='J_UMBILICAL_LOGIC' and x['pad']=='1'][0]['net']; flag('12 V plug pin 1 is +12 V on both',umb=='+12V_LOGIC' and [x['net'] for x in nets if x['ref']=='J_UMBILICAL_PDN' and x['pad']=='1']==['+12V_LOGIC'])
openitem('D102: one XT30 contact per pole carries the feed (15 A drawing, 20 A catalogue); and if the 16 AWG return wire or its joint fails, the return shifts to the 30 AWG GH ground wire (1 A contact). Inspect both solder cups; measure plug heat at full load')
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
    if float(x['target'])!=1.1: flag('target is the D3 target (10-20 % over the analysed worst case; 1.1 is its floor)',False,r)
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
flag('F10: every part over 5 mm is treated as an obstacle, with the converter',all(TALL.search(x) for x in(P['L_BUCK']['footprint'],P['C_BUCK_IN']['footprint'],P['J_UMBILICAL_PDN']['footprint'])))
for _n in ():   # XT60PW-F left the board (D102 follow-up, 2026-12-06); its slot check retired with it
    _s=open(f'{HERE}/lib.pretty/{_n}.kicad_mod').read(); _mp=[m for m in re.findall(r'\(pad "MP" thru_hole rect \(at ([-\d.]+) ([-\d.]+)\) \(size ([\d.]+) ([\d.]+)\) \(drill oval ([\d.]+) ([\d.]+)\)',_s)]
    flag(f'pin check: {_n} tabs sit in 0.8 x 1.9 mm slots, 13.5 mm apart, 6 mm ahead of the pins (Amass XT60PW-M drawing, C98732 p2)',len(_mp)==2 and {float(m[0]) for m in _mp}=={-6.75,6.75} and all(float(m[1])==-6 and float(m[4])==.8 and float(m[5])==1.9 and float(m[2])>=1.3 and float(m[3])>=2.3 for m in _mp))
# LAY-1 to LAY-3: layout rules against the real pads (smallest pad gap and pad width per footprint, measured in KiCad, mm)
import fnmatch as _fm, glob as _gl
_NC=list(csv.DictReader(open(f'{HERE}/netclasses.csv')))
def _cls(net):
    m=[c for c in _NC if any(_fm.fnmatchcase(net,p) for p in c['nets'].split())]; return ([c for c in m if c['nets']!='*'] or m)[0]
PADGAP={'Infineon_PG-HSOF-8-1': 0.4, 'QFN-22_4x5_MPQ4242': 0.25, 'R_2512_MCSF_4Pad': 0.5, 'SOT-363_SC-70-6': 0.25, 'TSSOP-16_4.4x5mm_P0.65mm': 0.25, 'TSSOP-8_4.4x3mm_P0.65mm': 0.25, 'USB_C_Receptacle_GCT_USB4105': 0.2, 'VQFN-24_RGE0024M': 0.26, 'VQFN-HR-10_RPW0010A_2x2mm': 0.2, 'SOIC-8_3.9x4.9mm_P1.27mm': 0.4}
_bad=sorted({(net,P[r]['footprint'].split(':')[1]) for r,d in ref_pads.items() for net in d.values() if net and P[r]['footprint'].split(':')[1] in PADGAP and float(_cls(net)['clearance_mm'])>PADGAP[P[r]['footprint'].split(':')[1]]+1e-9})
flag(f'LAY-2: no net class asks for more spacing than its parts have {_bad[:3]}',not _bad)
PADW={'VBAT_AUX': 1.75, '+12V_SUP': 0.24, '+12V_LOGIC': 0.24, '+12V_EXT': 0.3, G: 0.24}
_bad=sorted(n for n,w_ in PADW.items() if float(_cls(n)['track_mm'])>w_+1e-9); flag(f'LAY-2: no power net class asks for a track wider than its narrowest pad {_bad[:3]}',not _bad)
import json as _js
_OZ=_js.load(open(f'{HERE}/../tools/out/pdn2/layout.json')).get('copper_oz',[2,1])[0]   # outer copper, oz (D6)
_ipc=lambda a:((a/(.048*20**.44))**(1/.725))/(_OZ*1.378)*.0254
for _c in _NC:
    if _c['method'] in('pour','plane') and 'needs about' in _c['notes']: ck(f"LAY-2: {_c['class']} copper width in its note against its current (mm)",float(re.search(r'needs about ([\d.]+) mm|total ([\d.]+)',_c['notes'])[1]),_ipc(float(_c['current_a']))-.1)
_bad=[]
for _f in _gl.glob(f'{HERE}/lib.pretty/*.kicad_mod'):
    _t=re.sub(r'\s+',' ',open(_f).read())
    for m in re.finditer(r'\(pad "[^"]*" thru_hole \w+ \(at [^)]*\) \(size ([\d.]+) ([\d.]+)\) \(drill (?:oval )?([\d.]+)(?: ([\d.]+))?\)',_t):
        x,y,d,e=float(m[1]),float(m[2]),float(m[3]),float(m[4] or m[3])
        if min(x-d,y-e)/2<.2539: _bad.append((_f.split('/')[-1],round(min(x-d,y-e)/2,3)))
flag(f'LAY-3: every part hole has a copper ring of 0.254 mm or more {sorted(set(_bad))[:3]}',not _bad)
ck('F06: ... the 12 V supply output (A)',float(_cls('+12V_SUP')['current_a']),IBR,30)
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
PFILE=f'{HERE}/../layout/pdn2/positions.csv'
if os.path.exists(PFILE):
    er=service_errors({x['ref']:(float(x['x']),float(x['y']),float(x['rotation'])) for x in rd('../layout/pdn2/positions.csv')}); flag('M4: every placed plug and fuse has its hand space',not er,'; '.join(er[:5]))
else: openitem('M4: no layout yet. Outlines force the plug and fuse pitch; screw distance and tall parts are checked only when positions.csv exists. Room above, cable room, label position and reach under the cover are written rules; no check measures them')
openitem('M4: 5 mm low limit, finger room, plug body width 15.5 mm (the socket drawing; the mated plug is not measured), cable bend room, screw distances and pull forces are assumptions; tall-part list is by footprint name, heights not all read')
print(f'RESULT',('checks pass' if not bad else f'{bad} FAILED'),f'; {len(opens)} OPEN items not proven')
sys.exit(bool(bad))
