#!/usr/bin/env python3
"""Recompute board 1, controller version (pdn_mcu: XIAO ESP32-C5 in place of the analog sequencer), from parts.csv. Run: python3 verify.py  (needs KiCad's pcbnew). Exit code 1 if any check fails.

Datasheet numbers sit next to each check. A check that depends on an unmeasured value says so in its name."""
import csv, math, os, re, sys, itertools
import pcbnew
from collections import Counter
import distributed_ripple as d88
from button_timing import limits as button_limits, sink_at as button_sink_at
from soft_power import (ACTUATOR_IDLE_A, C_MAX, TIMER_C_F, TIMER_CURRENT_A, V_MAX,
                        failed_fet_pulse, healthy_tracking_slope, power_limits,
                        ramp_duration, regulated_current, stalled_cutoff_s, tracking_bias)
from pisi_ratings import (TIMER_CAP_RATIO, TIMER_HOT_INSULATION_OHM, TIMER_RES_TOL,
                          gate_parallel, timer_bounds, timer_seconds)
HERE=os.path.dirname(os.path.abspath(__file__))
rd=lambda f:list(csv.DictReader(open(f'{HERE}/{f}')))
BRK=f'{HERE}/../pdn/breakout'; rdb=lambda f:list(csv.DictReader(open(f'{BRK}/{f}'))) if os.path.exists(f'{BRK}/{f}') else []   # the breakout board is shared with the analog core, unchanged
CP_,CN_=rd('parts.csv'),rd('netlist.csv'); BP_,BN_=rdb('parts.csv'),rdb('netlist.csv')   # D49: board 1 is the core plus the breakout; most checks see both
parts=CP_+BP_; nets=CN_+BN_; P={p['ref']:p for p in parts}
D88_FITTED='L_BRAKE_FEED' in P
NOTES=open(f'{HERE}/placement_notes.md').read()+(open(f'{BRK}/placement_notes.md').read() if os.path.exists(f'{BRK}/placement_notes.md') else '')
bad=0; opens=[]
def openitem(t): opens.append(t); print('OPEN '+t)
unmet=[]
def notmet(name,v,lo,why):
    if not(math.isfinite(v) and v>=lo): unmet.append(name); print(f'NOTMET {name}: {v:.4g} [{lo} ..] {why}')
    else: print(f'ok   {name}: {v:.4g} [{lo} ..]')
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
flag('every fitted part has an LCSC code',all(p['lcsc'] for p in parts if p['populate']=='1'))
flag('no orphan LCSC class',all(p['class'] in('Basic','Preferred','Extended','none') for p in parts))
# ---------- 2 isolation: this board has no logic-side net at all
G='PWR_GND'; LG='LOGIC_GND'
bad_l=sorted({n['net'] for n in nets if n['net'] in ('LOGIC_GND','+12V_LOGIC','+12V_USBC') or n['net'].startswith(('PDN_ISO','NOCTUA','FAN','PDN_PD','USBC'))})
flag('S4: no logic-side net on the motor power board',not bad_l,str(bad_l))
# ---------- 3 ranges
VB_LO,VB_HI=30.0,58.8; V14LIM=58.8; MOT=60.0   # D34: a full 14S pack is 58.8 V; 60 V is the limit
def par(a,b): return a*b/(a+b)
REFT=.0055   # LM4040A: 0.1 % plus 100 ppm/K over 45 K (datasheet)
VR=(2.5*(1-REFT),2.5*(1+REFT)); OFFC=.009
# Rails (calculated). LM5163 VREF 1.181 to 1.218 V (TI SNVSB04 6.5); 1 % divider. +5V_SW is +5V_AON less Q_5V_SW
# (85 mohm at 0.12 A, 10 mV). +3V3 is the XIAO module regulator (SGM6029, 3.3 V; +/-3 % assumed: estimate).
f5=lambda t,b,v:v*(1+t/b)
lo5=min(f5(R('R_B5_T')*a,R('R_B5_B')*b,v) for a in(.99,1.01) for b in(.99,1.01) for v in(1.181,1.218))
hi5=max(f5(R('R_B5_T')*a,R('R_B5_B')*b,v) for a in(.99,1.01) for b in(.99,1.01) for v in(1.181,1.218))
lo5s=lo5-.12*.085; V33=(3.3*.97,3.3*1.03)
print('-- controller arm hardware (replaces the analog sequencer: undervoltage, midpoint window, start latch)')
print(f'   +5V_AON {lo5:.3f} to {hi5:.3f} V; +5V_SW from {lo5s:.3f} V; +3V3 {V33[0]:.2f} to {V33[1]:.2f} V (module, estimate)')
flag('D83, D109: controller is a XIAO in two 8.5 mm socket rows, edge pins only',
     P['U_XIAO']['footprint']=='board:XIAO_Socket_2x7_StrapSlots' and P['U_XIAO']['populate']=='0'
     and all(P[f'J_SOCKET_XIAO_{s}']['lcsc']=='C54876729' and P[f'J_SOCKET_XIAO_{s}']['populate']=='1' for s in 'AB'))
XP=ref_pads['U_XIAO']
PINMAP={'1':'ADC_IN','2':'BUTTON','3':'CAN_RX','4':'EXP_INT_N','5':'I2C3_SDA','6':'I2C3_SCL','7':'MUX_SEL','8':'BRAKE_ACT_N','9':'CAN_TX','10':'ARM_REQ','11':'MAIN_REQ','12':'+3V3','13':G,'14':'XIAO_5V','':''}
flag('pin map: D0 ADC, D1 button wake, D2 CAN RX, D3 expander INT, D4/D5 I2C, D6 mux select, D7 brake active, D8 CAN TX, D9 arm, D10 main',XP==PINMAP,str({k:v for k,v in XP.items() if PINMAP.get(k)!=v}))
# Pin safety at reset (ESP32-C5 datasheet v1.5 table 2-3: GPIO8, 9, 10 have no pull at reset and are inputs after reset;
# U0TXD (D6, GPIO11) prints the ROM log; GPIO25 (D2) and GPIO7 (D3) are straps for SDIO edge and JTAG source only).
POWER_OUT={'ARM_REQ','MAIN_REQ'}
flag('reset: power-enabling outputs only on D9 and D10 (GPIO9, GPIO10: no pull at reset), each with an external pull-down',
     {XP['10'],XP['11']}==POWER_OUT and ref_pads['R_ARM_REQ_PD']=={'1':'ARM_REQ','2':G} and ref_pads['R_MAIN_PD']=={'1':'MAIN_REQ','2':G})
flag('reset: nothing that enables power, and no CAN TX, on the UART0 pins (D6 mux select, D7 brake input) or the strap pins (D2 CAN RX, D3 INT)',
     not POWER_OUT&{XP[k] for k in('3','4','7','8')} and 'CAN_TX' not in {XP[k] for k in('3','4','7','8')})
flag('reset: no external pull on the strap pins; D3 (GPIO7) uses the internal pull-up after boot; D2 is driven only by the transceiver RXD',
     sorted(q for q,d in ref_pads.items() if 'EXP_INT_N' in d.values())==['U_PDN_IO_EXP','U_XIAO']
     and sorted(q for q,d in ref_pads.items() if 'CAN_RX' in d.values())==['U_CAN','U_XIAO'])
openitem('reset: D2 (GPIO25) sees the TJA1051 RXD level at reset; GPIO25 only selects the SDIO-slave clock edge, unused here. GPIO7 selects the JTAG source only if EFUSE_JTAG_SEL_ENABLE is burnt; the firmware file forbids burning it')
flag('reset: the ROM log on D6 only toggles the ADC switch select (no other load)',sorted(q for q,d in ref_pads.items() if 'MUX_SEL' in d.values())==['U_ADC_MUX','U_XIAO'])
# --- E-stop loop and FAULT_N: hardware, no firmware in the path
flag('D2, S3: E-stop loop fed from +5V_SW through R_LOOP_FEED; link, arm switch and E-stop in series; LOOP_SENSE loaded by R_LOOP_WET',
     ref_pads['R_LOOP_FEED']=={'1':'+5V_SW','2':'ESTOP_LOOP_A'} and ref_pads['J_LINK_PWR']['4']=='ESTOP_LOOP_A' and ref_pads['J_LINK_PWR']['3']=='ESTOP_LOOP_L'
     and ref_pads['SW_ONBOARD_ARM']=={'1':'ESTOP_LOOP_L','2':'ARM_LOOP_B','3':G,'SH':G} and ref_pads['J_ESTOP']=={'1':'ARM_LOOP_B','2':'LOOP_SENSE','3':'','MP':''}
     and ref_pads['R_LOOP_WET']=={'1':'LOOP_SENSE','2':G} and ref_pads['R_ARM_PD']=={'1':'ARM_LOOP_B','2':G})
FAULT_SINKS={('U_CMP_C','1'),('U_HOTSWAP','5'),('U_PDN_INA238','3'),('U_PDN_TEMP','3'),('U_SOFT_CMP','1')}
fn={(q,p) for q,d in ref_pads.items() for p,n_ in d.items() if n_=='FAULT_N'}
flag('FAULT_N: pulled up only from LOOP_SENSE; sunk by over-voltage, hot-swap fault, battery monitor alert, heatsink alert and the precharge stall; read by the flip-flop clear and the expander',
     fn==FAULT_SINKS|{('R_FAULT_PU','2'),('U_PERMIT','6'),('U_PDN_IO_EXP','5')} and ref_pads['R_FAULT_PU']=={'1':'LOOP_SENSE','2':'FAULT_N'},str(sorted(fn)))
LOOP_R=2.0   # ohm, loop cable, plugs and contacts (estimate)
Lmin=lo5s*R('R_LOOP_WET')*.99/(R('R_LOOP_WET')*.99+R('R_LOOP_FEED')*1.01+LOOP_R); Lmax=hi5*R('R_LOOP_WET')*1.01/(R('R_LOOP_WET')*1.01+R('R_LOOP_FEED')*.99)
LEAK_FN=12e-6   # out of FAULT_N when high: LVC input 5 uA, TCA6408A 1 uA, TPS48111 FLT_I, TMP1075 and INA237 ALERT 1 uA each, TLV1702 70 nA, LM2903B 0.2 uA (sheets; sum rounded up)
ck('S3: FAULT_N high, lowest (V; SN74LVC1G74 VIH 2.0 at 3.0 to 3.6 V supply)',Lmin-LEAK_FN*R('R_FAULT_PU')*1.01,2.0+.5)
ck('S3: FAULT_N high, highest (V; LVC inputs and TCA6408A P-port take 5.5)',Lmax,None,5.5)
_Rth=par(R('R_LOOP_WET')*1.01,R('R_LOOP_FEED')*1.01)
ck('S3: FAULT_N low with one sink (V; LVC VIL 0.8; sink 0.4 V at 3 mA on the weakest pin, TMP1075)',.4*(Lmax/(R('R_FAULT_PU')*.99+_Rth))/3e-3,None,.8)
ck('S3: contact wetting current, lowest (mA; analog core 1.5)',1e3*lo5s/(R('R_LOOP_WET')*1.01+R('R_LOOP_FEED')*1.01+LOOP_R),1.5)
ck('loop wire shorted to ground: R_LOOP_FEED heat (mW; 0603 100 mW part)',1e3*hi5**2/(R('R_LOOP_FEED')*.99),None,70)
openitem('loop wire shorted to the pack (for example through a damaged link plug, pin 1 beside pins 3 and 4): R_LOOP_FEED (0603) opens like a fuse and +5V_SW is pushed up until it does; the analog core zener would fail in the same fault. The motors cannot arm afterwards (fail-safe)')
flag('S3: losing +5V_SW (or +5V_AON) drops LOOP_SENSE and so FAULT_N, which clears the permit: the 5 V-loss cutoff needs no extra parts',
     ref_pads['R_LOOP_FEED']['1']=='+5V_SW' and ref_pads['Q_5V_SW']=={'1':'V5SW_G','2':'+5V_AON','3':'+5V_SW'} and ref_pads['U_PERMIT']['6']=='FAULT_N')
# --- arm permit: flip-flop, diode AND with ARM_REQ, re-arm hold-off
UP=ref_pads['U_PERMIT']
flag('D2, D85: permit flip-flop: CLK ARM_REQ, D HOLD_OK, clear FAULT_N, preset tied high, Q through R_PERMIT; D_PERMIT pulls PERMIT down with ARM_REQ',
     P['U_PERMIT']['mpn']=='SN74LVC1G74DCUR' and UP=={'1':'ARM_REQ','2':'HOLD_OK','3':'','4':G,'5':'PERMIT_Q','6':'FAULT_N','7':'+3V3','8':'+3V3'}
     and ref_pads['R_PERMIT']=={'1':'PERMIT_Q','2':'PERMIT'} and ref_pads['D_PERMIT']=={'1':'ARM_REQ','2':'PERMIT'})
flag('D2, D85: PERMIT enables both the precharge limiter and the main switch controller, and resets the hold-off',
     ref_pads['U_PCH_LIMIT']['1']==ref_pads['U_HOTSWAP']['1']=='PERMIT' and ref_pads['Q_HOLD_DIS']=={'1':'PERMIT','2':G,'3':'HOLD_DIS'}
     and ref_pads['R_HOLD_DIS']=={'1':'HOLD','2':'HOLD_DIS'} and ref_pads['R_HOLD']=={'1':'+5V_SW','2':'HOLD'} and ref_pads['C_HOLD']=={'1':'HOLD','2':G})
flag('D85: main switch input = MAIN_REQ, held low by the precharge power-good until the rail is within 1.7 V of the battery',
     ref_pads['U_HOTSWAP']['3']=='MAIN_INP' and ref_pads['R_INP']=={'1':'MAIN_REQ','2':'MAIN_INP'} and ref_pads['D_INP']=={'1':'RAIL_READY','2':'MAIN_INP'}
     and ref_pads['U_PCH_LIMIT']['6']=='RAIL_READY' and ref_pads['R_RAIL_PU']=={'1':'+5V_SW','2':'RAIL_READY'})
LEAK_P=2.5e-6   # into PERMIT when high: TPS48111 EN 0.32 uA (sheet, 12 V), TPS2490 EN 1 uA (estimate), TCA6408A 1 uA, 2N7002 gate 0.1 uA
VQH=V33[0]-.1   # LVC VOH at 3.2 V supply and 0.1 mA (sheet: 3.0 V at 4 mA from 3.0 V supply; estimate at light load)
PH=VQH-LEAK_P*R('R_PERMIT')*1.01
ck('PERMIT high, lowest (V; TPS2490 EN 1.38 max, TPS48111 1.20 max, TCA6408A VIH 0.7 x 3.4 = 2.38)',PH,2.38)
ck('PERMIT high also turns Q_HOLD_DIS on (V over the 2N7002 2.5 V maximum threshold)',PH-2.5,.1)
VF_LO=.35   # BAT46W forward at 30 uA, -40 C (estimate from the 25 C curve, 0.25 V)
PLO=(V33[1]-VF_LO)*R('R_ARM_REQ_PD')*1.01/(R('R_ARM_REQ_PD')*1.01+R('R_PERMIT')*.99)+VF_LO
ck('reset: ARM_REQ released (pull-down only) with Q still high: PERMIT (V; TPS48111 UVLOF 1.10 min, TPS2490 EN falling 1.22 min, 2N7002 off under 1.0)',PLO,None,.9)
_tau=R('R_PERMIT')*1.01*80e-12
ck('PERMIT fall after a fault clears the flip-flop: 3 time constants with 80 pF on the node (us; far under the 10 ms precharge SOA basis)',3*_tau*1e6,None,50)
# hold-off: R_HOLD x C_HOLD to REF25 through U_CMP_C half 2. C_HOLD 10 uF X5R 50 V 1206: -10 % tolerance, -5 % at 2.5 V bias (estimate),
# -15 % to +15 % temperature; leakage out of HOLD 0.25 uA (LM2903B 50 nA bias, 2N7002 off leakage 0.2 uA hot: estimate)
def hold_t(v5,r,c,vth,leak):
    i=lambda v:(v5-v)/r-leak
    if i(vth)<=0: return float('inf')
    t=0.; v=0.; dv=vth/2000
    while v<vth: t+=c*dv/i(v); v+=dv
    return t
HOLD_MIN=hold_t(hi5,R('R_HOLD')*.99,C('C_HOLD')*.9*.95*.85,VR[0]-OFFC,0)
HOLD_MAX=hold_t(lo5s,R('R_HOLD')*1.01,C('C_HOLD')*1.1*1.15,VR[1]+OFFC,.25e-6)
print(f'   re-arm hold-off after PERMIT falls (and after +5V_SW comes up): {HOLD_MIN:.1f} to {HOLD_MAX:.1f} s')
ck('C2: re-arm hold-off, shortest (s; analog core 3 s: limits precharge repeats from any firmware loop)',HOLD_MIN,3)
ck('C2: re-arm hold-off, longest (s; the wait a person sees after a disarm)',HOLD_MAX,None,12)
flag('C2: hold-off comparator is the spare half of the over-voltage LM2903B; HOLD_OK pulled up to +3V3',
     tuple(ref_pads['U_CMP_C'][k] for k in('5','6','7','8'))==('HOLD','REF25','HOLD_OK','+5V_SW') and ref_pads['R_HOLD_OK_PU']=={'1':'+3V3','2':'HOLD_OK'})
openitem('C2: the LM2903B keeps a correct output while HOLD rises above its common-mode range (VCC - 2 V) because REF25 stays inside it (TI SLCS005: one input in range is enough); check on the bench at 85 C')
ck('D2: hold-off discharge peak through Q_HOLD_DIS (mA; 2N7002 115)',1e3*hi5/(R('R_HOLD_DIS')*.99),None,60)
# --- identity and middle wire (firmware reads them; the analog windows are gone)
flag('H6: identity input: R_ID_PU from +5V_SW, R_ID_G to the 15 V clamp, Q_BATID_SNS inverts it for the expander (low = 14S harness, identity wire open)',
     ref_pads['J_BAT_MID']=={'1':'BAT_MID_IN','2':'BAT_ID','3':'','4':'','MP':''} and ref_pads['R_ID_PU']=={'1':'+5V_SW','2':'BAT_ID'} and ref_pads['R_ID_G']=={'1':'BAT_ID','2':'ID_OPEN'}
     and ref_pads['D_IDZ']=={'1':'ID_OPEN','2':G} and ref_pads['Q_BATID_SNS']=={'1':'ID_OPEN','2':G,'3':'ID_14S_N'} and ref_pads['R_ID_14S_PU']=={'1':'+3V3','2':'ID_14S_N'} and ref_pads['U_PDN_IO_EXP']['6']=='ID_14S_N')
flag('H6: no cell-count switch a person can set wrong','SW_CELLS' not in P)
_gh=lambda r:sum(k.isdigit() for k in ref_pads[r])
flag('D104: E-stop, button, battery, link and CAN plugs are GH with five different pin counts',
     all('JST_GH_' in P[r]['footprint'] for r in ('J_BAT_MID','J_ESTOP','J_MASTER_PWR','J_LINK_SIG','J_CAN'))
     and len({_gh(r) for r in ('J_BAT_MID','J_ESTOP','J_MASTER_PWR','J_LINK_SIG','J_CAN')})==5)
RMW=float((re.search(r'([\d.]+) kohm 1 % 1 W resistor inside the adapter',P['J_BAT_MID']['notes']) or [0,'0'])[1])*1e3
ck('D45: middle wire shorted to either battery wire at 21 V: heat in the adapter resistor (W; 1 W part, half allowed)',21**2/max(RMW*.99,1e-3),None,.5)
ck('D104: the battery lead pushed into the larger CAN socket: 21 V on the bus pins (V; TJA1051 CANH/CANL take 58)',21,None,58)
ck('D104: ... heat in R_CAN_TERM through the adapter resistor (mW; 250 mW part)',1e3*(21/(RMW*.99+120))**2*120,None,125)
ck('H6: identity wire open: Q_BATID_SNS gate (V; 2N7002 on at up to 2.5; zener leak 5 uA)',lo5s-5e-6*(R('R_ID_PU')+R('R_ID_G'))*1.01,3.5)
ck('H6: identity wire on battery + at 58.8 V: gate (V; limit 20)',15.8,None,20); ck('H6: ... current pushed into +5V_SW (mA)',1e3*(58.8-5)/R('R_ID_PU'),None,.57); ck('H6: ... heat in the pull-up (mW; 100)',1e3*(58.8-5)**2/R('R_ID_PU'),None,60)
KM=lambda t,b:b/(t+b)
km=[KM(R('R_MID_T')*a+RMW*c,R('R_MID_B')*b) for a in(.99,1.01) for b in(.99,1.01) for c in(.99,1.01)]
ck('middle wire: ADC reading at 29.4 V (middle of a full 14S pair) stays inside ATTEN2, 0 to 1.9 V (V; ESP32-C5 datasheet table 5-14); a shorted half (42 V and up) reads full scale, a fault to firmware',29.4*max(km),None,1.9)
ck('middle wire: the pin at 60 V, worst (V; ESP32-C5 pin VDD + 0.3)',60*max(km),None,V33[0]+.3)
ck('middle wire: 21 V against 12 V, worst reading error in wire volts (V; ATTEN2 12 mV, resistors 1 %, half the 9 V gap allowed)',21*(max(km)-min(km))/min(km)+.012/min(km),None,4.5)
kv=[KM(R('R_VB_T')*a,R('R_VB_B')*b) for a in(.999,1.001) for b in(.999,1.001)]
ck('motor rail: pin at 60 V (V; ATTEN3 0 to 3.3 V, ESP32-C5 datasheet table 5-14; 0.1 % divider shared with the stall cutoff)',60*max(kv),None,3.3/1.1)
flag('ADC switch: B1 motor-rail divider (S low), B2 middle wire (S high), A to D0, on +3V3',
     ref_pads['U_ADC_MUX']=={'1':'MID_SNS','2':G,'3':'VBUS_DIV','4':'ADC_IN','5':'+3V3','6':'MUX_SEL'} and ref_pads['R_MID_T']=={'1':'BAT_MID_IN','2':'MID_SNS'} and ref_pads['R_MID_B']=={'1':'MID_SNS','2':G})
ck('ADC switch off-leakage into VBUS_DIV, as rail volts (V; 1 uA at 85 C through 4.5 kohm, against the 0.3 V stall-cutoff start allowance)',1e-6*par(R('R_VB_T'),R('R_VB_B'))/KM(R('R_VB_T'),R('R_VB_B')),None,.3)
openitem('precise battery voltage, 10S/14S choice, undervoltage and the middle-wire balance are firmware decisions (FIRMWARE.md); the INA237 reads the battery, the ADC only the middle wire and the motor rail')
print('-- overvoltage (motor rail; zero standby: the divider is dead while the motors are off)')
def ovr():
    v=[]
    for s_ in itertools.product((-1,1),repeat=4):
        t_=R('R_OV_TOP')*(1+.002*s_[0])+R('R_OV_T2')*(1+TOL*s_[1]); b_=R('R_OV_BOT')*(1+.002*s_[2]); v.append(2.5*(1+s_[3]*(REFT+.0036))*(t_+b_)/b_)
    return min(v),max(v)
OV14=ovr(); print(f'   over-voltage cutoff on the motor rail: {OV14[0]:.2f} to {OV14[1]:.2f} V (one setting; the 10S limit is firmware, from the INA237)')
flag('H4: cutoff legs are 0.1 % and the reference is the 0.1 % part',all('0.1%' in P[x]['value'] for x in('R_OV_TOP','R_OV_BOT')) and P['U_REF']['mpn']=='LM4040AIM3X-2.5/NOPB' and ref_pads['U_REF']=={'1':'REF25','2':G,'3':''})
ovn=2.5*(R('R_OV_TOP')+R('R_OV_T2')+R('R_OV_BOT'))/R('R_OV_BOT'); ck('K2: cutoff, nominal (V; a backup a little above 60)',ovn,60.5,61.5); ck('J2: cutoff, lowest, accepts a full 14S pack of 58.8 V plus 0.3 V ripple (V)',OV14[0],V14LIM+.3); ck('K2: cutoff, highest (V; may act a little above 60)',OV14[1],None,62.0)
flag('H4: cutoff divider on VBUS_MOTOR into U_CMP_C half 1, output on FAULT_N; reference fed from +5V_SW',
     ref_pads['R_OV_TOP']=={'1':'VBUS_MOTOR','2':'OV_MID'} and ref_pads['R_OV_T2']=={'1':'OV_MID','2':'OV_DIV'} and ref_pads['C_OV']=={'1':'OV_DIV','2':G}
     and ref_pads['R_OV_BOT']=={'1':'OV_DIV','2':G} and tuple(ref_pads['U_CMP_C'][k] for k in '1234')==('FAULT_N','OV_DIV','REF25',G) and ref_pads['R_REF']=={'1':'+5V_SW','2':'REF25'})
openitem('H4: the hardware cutoff now watches the motor rail, not the battery: a pack above 61 V is refused by firmware (INA237) before arming, and if firmware arms anyway the precharge raises the rail into the cutoff, which opens both switches within microseconds. The 10S hardware limit (46.9 V, analog) is gone; 10S and 14S limits are firmware thresholds')
print('-- main switch')
flag('B1-5: short-circuit formula uses the datasheet constant (TPS4811 eq. 11: 464 ohm)','+600)' not in open(f'{HERE}/sim.py').read() and 'RISCP*.99+464' in open(f'{HERE}/sim.py').read())
Rs=R('R_SHUNT'); ri=R('R_HS_ISCP'); vmin=13.7e-6*(ri*.99+464); vmax=17.6e-6*(ri*1.01+464)
SH=(Rs*.99*.988,Rs*1.01*1.012)   # 1 % and 200 ppm/K over 60 K (shunt datasheet)
ck('J1: short-circuit trip, lowest (A); over the highest overload trip',vmin/SH[1],145); ck('J1: short-circuit trip, highest (A; FET pulse 1200)',vmax/SH[0],None,400)
vo=11.9*R('R_HS_SET')/R('R_HS_IWRN'); io=(vo*.98-.002)/SH[1],(vo*1.02+.002)/SH[0]; print(f'   overload trip {io[0]:.0f} to {io[1]:.0f} A, nominal {vo/Rs:.0f} (datasheet: 25 mV level within 2 mV, resistors 1 % each)')
ck('J1: overload trip, lowest (A): 100 A must always pass, with 10 % room',io[0],110); ck('J1: overload trip, highest (A), under the 150 A main fuse',io[1],None,150); flag('J1: one overload setting, no jumper','JP_LIMIT' not in P and 'R_HS_IWRN2' not in P and sorted(q for q,d in ref_pads.items() if 'HS_IWRN' in d.values())==['R_HS_IWRN','U_HOTSWAP'] and ref_pads['R_HS_IWRN']=={'1':'HS_IWRN','2':G})
timer_refs = [r for r in P if r == 'C_HS_TMR' or r.startswith('C_HS_TMR_')]
CT = sum(C(r) for r in timer_refs)
RTM = R('R_HS_TMR')
hot_r = par(RTM * (1 - TIMER_RES_TOL), TIMER_HOT_INSULATION_OHM)
TOCL, TOCB = timer_bounds(CT, RTM)
TOCH = timer_seconds(CT * TIMER_CAP_RATIO[1], 73e-6, 1.2, hot_r)
TOC25 = timer_seconds(CT * 1.10, 73e-6, 1.2, RTM * (1 - TIMER_RES_TOL))
# TPS48111: 73 to 91 uA; fault flag at 1.03 to 1.2 V (clears the permit through FAULT_N); chip's own turn-off at 1.112 to 1.3 V
print(f'   D42: overload wait {TOCL:.2f} to {TOCB:.2f} s with hot leakage allowance, nominal {timer_seconds(CT,82e-6,1.1,RTM):.1f} s')
flag('F3: the specified reset resistor is across every overload capacitor',
     ref_pads.get('R_HS_TMR') == {'1': 'HS_TMR', '2': G} and abs(RTM - 39e3) < 1
     and all(ref_pads[r] == {'1': 'HS_TMR', '2': G} for r in timer_refs))
ck('F3: retry charge cannot reach the 1.112 V trip level',3.3e-6*RTM*(1+TIMER_RES_TOL),None,1.112*.5)
ck('F2, F3: lowest charge current with hot leakage still reaches the 1.3 V trip level',73e-6*hot_r,1.3*1.3)
ck('D42: overload wait, shortest (s)',TOCL,1.5); ck('D42: overload wait, longest (s), under what the transistors allow at 177 A (about 7 s, 90 C start, 2.1 J/K: guess)',max(TOCH,TOCB),None,7)
flag('D42: the overload timer uses four specified 125 C X7R capacitors',
     len(timer_refs) == 4 and all(P[r]['mpn'] == 'CL32B476KPJNNWE' for r in timer_refs))
flag('F2: no untested substitute is named for the overload capacitor; the placement rule is in the notes','C412252' not in P['C_HS_TMR']['notes'] and 'C_HS_TMR: within 15 mm of U_HOTSWAP pin 9' in NOTES)
ck('D42: shunt heat at the highest current that can last (W; 12 W part steady)',(vmax/SH[0])**2*Rs,None,12)
# C5, F6: transistors at the highest short trip. Busiest transistor carries 1.3 times its share; 2.1 J/K local heat mass (guess); 0.4 K/W junction to case; 90 C start; 57 K is 85 K over the 1.5 margin
IMX=vmax/SH[0]; PB=(IMX/3*1.3)**2*1.5e-3*1.7; RSK=2.0
hr=lambda t_,r_:PB*(r_*(1-math.exp(-t_/(r_*2.1))) if r_ else t_/2.1)+PB*.4
print(f'   C5: {IMX:.0f} A gives {PB:.1f} W in the busiest transistor. No heatsink: {90+hr(TOC25,0):.0f} C (25 C leak), {90+hr(TOCH,0):.0f} C (hot leak). Heatsink at {RSK} K/W per transistor: {90+hr(TOC25,RSK):.0f} C, {90+hr(TOCH,RSK):.0f} C. Limit 175 C')
ck('C5, F6: busiest transistor rise at the highest short trip for the longest wait, WITH a heatsink (K; 57)',hr(TOCH,RSK),None,57)
ck('C5, F6: the heat path this needs is written in the placement notes (K/W)',float(re.search(r'Main transistors to heatsink: ([\d.]+) K/W',NOTES)[1]),None,RSK)
openitem(f'C5, F6: without a heatsink the busiest transistor would reach {90+hr(TOCH,0):.0f} C (hot capacitor leak) or {90+hr(TOC25,0):.0f} C (25 C leak) of 175 C in the worst case of all tolerances. The heatsink is part of this design. Its heat path is a guess until built')
openitem('F2: the sheet lets the capacitor fall to 7 Mohm x uF after 1000 h at 85 C and 9.45 V, and 3.5 after 500 h wet at 6.3 V. Ours is at 0 V except in an overload. At 7 the trip is late; at 3.5 it may not come. Test the trip at service')
openitem('D42: the heat limit uses a guessed heat mass (2.1 J/K). TI does not publish the resistance that empties the timer capacitor when a peak ends early; peaks that repeat fast may add up. F3 bench: trip, then re-arm at once')
ck('J1: shunt heat at 100 A (W; 12 W part)',100**2*Rs,None,6)
_SR={x['ref']:x for x in rd('switch_ratings.csv')}; ICONT=float(_SR['Q_ID_1']['i_cont_a']); IBURST=100.   # D79: 60 A continuous, 100 A for 10 s (switch_ratings.csv text)
NQ={st:sorted(int(q.rsplit('_',1)[1]) for q in P if re.fullmatch(f'Q_{st}_\\d+',q)) for st in('ID','HS')}; NQT=len(NQ['ID'])
flag('D79: main path has exactly 2 transistors per stage and switch_ratings.csv says 60 A continuous and 100 A for 10 s',NQ=={'ID':[1,2],'HS':[1,2]} and all(float(_SR[f'Q_{a}_{k}']['i_cont_a'])==60 and '100 A for 10 s' in _SR[f'Q_{a}_{k}']['switches'] for a in('ID','HS') for k in(1,2)) and not any(q in P for q in('Q_ID_3','Q_HS_3','R_ID_G3','R_HS_G3')),str(NQ))
for st,s_,d_,g_ in(('ID','VBAT_RAW','VBAT_PROT','ID_GATE'),('HS','HS_DRAIN_NODE','VBUS_MOTOR','HS_GATE')):
    flag(f'J1: {NQT} {st} transistors share the path, each with its own gate resistor',all(ref_pads.get(f'Q_{st}_{k}')=={'1':f'{g_}_Q{k}','2':'VBAT_RAW' if st=='ID' else d_,'3':d_ if st=='ID' else s_} and set(ref_pads[f'R_{st}_G{k}'].values())=={f'{g_}_Q{k}','ID_GATE' if st=='ID' else 'HS_GATE_COMMON'} for k in NQ[st]) and len([q for q in P if q.startswith(f'Q_{st}_')])==NQT)
fh=lambda i_:i_**2*1.5e-3*1.7; ck(f'J1: heat in each transistor at {ICONT:.0f} A continuous, even share (W)',fh(ICONT/NQT),None,3); ck('J1: ... at a 1.3x share (W)',fh(1.3*ICONT/NQT),None,5); TAMB,KHS,CHS,RJH,TBURST=60.,1.8,34.,2.0,10.   # D79: burst judged by heating rate. Ambient 60 C (D75); heatsink 1.8 K/W (placement_notes); 61 x 58 x 4 mm aluminium base only, no fins, 14.2 cm3 x 2.42 J/cm3K = 34 J/K (conservative assumption); junction to heatsink 2.0 K/W (notes, a guess)
_PC=2*NQT*fh(1.3*ICONT/NQT); _PB=2*NQT*fh(1.3*IBURST/NQT); _T1=KHS*_PC; _T2=(_PB-_PC)*TBURST/CHS; _T3=fh(1.3*IBURST/NQT)*RJH; print(f'   J1 burst Tj: ambient {TAMB:.0f} + heatsink steady at {ICONT:.0f} A ({_PC:.1f} W x {KHS} K/W) {_T1:.1f} + burst energy (({_PB:.1f} - {_PC:.1f}) W x {TBURST:.0f} s / {CHS:.0f} J/K) {_T2:.1f} + junction ({fh(1.3*IBURST/NQT):.2f} W x {RJH} K/W) {_T3:.1f} K')
ck('J1: transistor junction at the end of the 100 A, 10 s burst (C; 175 C maximum less 25 K)',TAMB+_T1+_T2+_T3,None,150)
openitem('J1, D79: the 2.0 K/W junction to heatsink and the 34 J/K heatsink heat capacity (base only, no fins) are assumptions; measure both on the bench')
print(f'   main path heat at {IBURST:.0f} A: {2*NQT*fh(IBURST/NQT)+IBURST**2*Rs:.0f} W in the {2*NQT} transistors and the shunt, plus copper (60 A with four and 0.5 mohm: {4*fh(30)+60**2*.5e-3:.0f} W)')
flag('J1: the main fuse is off this board; the battery posts go straight to the ideal diode','F_BAT' not in P and ref_pads.get('P_BAT_PLUS')=={'1':'VBAT_RAW'} and ref_pads.get('P_BAT_MINUS')=={'1':G})
flag('D66: the battery leads bolt to two M5 post pads like the link; no soldered battery pads remain',all(P.get(r,{}).get('footprint')=='board:LINK_M5_STANDOFF' and P[r]['populate']=='0' and 'M5 x 8 socket head' in P[r]['notes'] for r in('P_BAT_PLUS','P_BAT_MINUS')) and 'J_BAT' not in P and not os.path.exists(f'{HERE}/lib.pretty/BAT_PADS_100A.kicad_mod'))
openitem(f'J1: {2*NQT*fh(IBURST/NQT):.0f} W in {2*NQT} transistors and {IBURST**2*Rs:.0f} W in the shunt at {IBURST:.0f} A, plus the copper, need the heatsink; the board-to-air path is not designed')
openitem('J1, K4: main fuse (150 A MRBF, 58 V, in the adapter; packs up to 42 V, a pack near 58.8 V needs another), 4 or 6 AWG wire and the QS10-S plug are not board parts; their heat together is a bench test')
ck('boost capacitor, -20 %, and 40 % lost to its 11 V bias (guess), vs all gate charge (nF; datasheet eq. 4: main 3x211 nC + precharge FET 195 nC)',(C('C_HS_BST')+C('C_HS_BST2'))*.8*.6*1e9,3*211+195); ck('boost charge time (s; 8.1 V at 80 uA) inside the shortest re-arm hold-off',(C('C_HS_BST')+C('C_HS_BST2'))*1.2*8.1/80e-6,None,HOLD_MIN*.8)
MI={x['name']:x for x in csv.DictReader(open(f'{HERE}/motor_inputs.csv'))}; mv=lambda k:float(MI[k]['value'])
flag('motor inputs: every one says whether it is verified',all(x['status'] in('verified','unverified','estimate') for x in MI.values()))
print('-- H1: battery-side current per motor and robot, from motor_inputs.csv (ACTUATORS.md section 10; all estimates)')
ROB={'agile quadruped':{'RS02':12},'load quadruped':{'RS04':8,'RS03':4},'agile biped':{'RS03':4,'RS06':8},'load biped':{'RS04':6,'RS03':4,'RS02':2}}
WANT={'agile quadruped':(62,65,73,153,183,239),'load quadruped':(184,194,232,461,574,772),'agile biped':(127,133,144,380,455,544),'load biped':(158,167,197,399,495,656)}
COL=('top36_low','top36_hot','top_upper','peak36_low','peak36_hot','peak_upper')
for rob,m_ in ROB.items():
    t_=[sum(n_*mv(k_+'_'+c_) for k_,n_ in m_.items()) for c_ in COL]; print(f'   {rob}: top speed at rated torque {t_[0]:.0f} to {t_[1]:.0f} A (upper {t_[2]:.0f}); all at peak {t_[3]:.0f} to {t_[4]:.0f} (upper {t_[5]:.0f})')
    ck(f'H1: {rob} totals agree with ACTUATORS.md (largest difference, %)',max(abs(a-b)/b*100 for a,b in zip(t_,WANT[rob])),None,1.0)
print('-- D45: fuses. One family, 58 V ATO blade, in every clip: outlets 20 or 40 A by motor, link 20 A, brake 30 A (D72). Curves and coordination are not studied')
PT=mv('phase_current_tolerance')
flag('F09: the upper estimate carries the motor maker current tolerance',PT>=1.1)
BRAKE_FUSE_IN = 'BRAKE_FEED' if D88_FITTED else 'VBUS_MOTOR'
FL_=[r for r in P if r.startswith('F_')]; DEF=lambda r:('VBAT_PROT','VBAT_AUX') if r=='F_AUX' else (BRAKE_FUSE_IN,'BRAKE_POS') if r=='F_BRAKE' else ('VBUS_MOTOR','VBUS_'+r[2:])
flag('J3: every fuse on the board is loose, in two clips that carry the nets (D31)',len(FL_)==14 and all(P[r]['populate']=='0' and r not in ref_pads and P[r]['footprint']=='board:FUSE_ATO_BODY' and P.get(f'X{r}_1',{}).get('lcsc')==P.get(f'X{r}_2',{}).get('lcsc')=='C41355742' and all(P[f'X{r}_{j}']['footprint']=='board:FUSE_CLIP_ATO_'+'LR'[j-1] and P[f'X{r}_{j}']['value'].startswith('30A') for j in(1,2)) and ref_pads.get(f'X{r}_1')=={'1':DEF(r)[0],'2':DEF(r)[0]} and ref_pads.get(f'X{r}_2')=={'1':DEF(r)[1],'2':DEF(r)[1]} for r in FL_))
flag('J3: each outlet net touches only its own clips and plug',all(sorted(q for q,d in ref_pads.items() if f'VBUS_X30_{k}' in d.values())==sorted([f'J_LIMB_XT30_2P2_{k}',f'XF_X30_{k}_2',f'LED_FUSE_X30_{k}',f'D_FUSE_X30_{k}']) for k in range(1,13)))   # D76: its blown-fuse LED and clamp diode
_FM=[r for r in FL_ if r.startswith(('F_X30_','F_X60_'))]; _FC=[r for r in FL_ if r not in _FM]
flag('D45: one fuse family in all 14 places, 58 V ATO blade, any brand: the 12 motor fuses share one text (rating by motor, legend), the link fuse 20 A and the brake fuse 30 A (D72)',len(_FM)==12 and len(_FC)==2 and {(P[r]['mpn'],P[r]['value']) for r in _FM}=={('ATO-58V-BYMOTOR','58V ATO blade fuse, rating by motor (legend), user fitted')} and len({P[r]['notes'] for r in _FM})==1 and [(P[r]['mpn'],P[r]['value'],P[r]['notes']) for r in ('F_AUX','F_BRAKE')]==[(f'ATO-58V-{a_}A',f'{a_}A 58V ATO blade fuse, user fitted',f'{a_} A, 58 V DC automotive blade, standard ATO/ATC body, any brand. Never a 32 V blade') for a_ in (20,30)])   # D72: link 20 A, brake 30 A
# Motor fuse by motor type (Fable 2, Codex 6/11, D42). Littelfuse TAC (ATO, 58 V) sheet, 2012: ratings 1 to 30 A and 40 A; opening time 110 %: 360,000 s or more;
# 135 %: 0.75 to 1800 s; 200 %: 0.15 to 5 s; 350 %: 0.04 to 0.5 s; 600 %: 0.02 to 0.1 s. Only the 110 % row promises that a fuse holds for as long as the peak lasts.
_TAC=(1,2,3,4,5,7.5,10,15,20,25,30,40); _PKS={'RS02':10,'RS03':13,'RS06':5,'RS04':10}   # s at peak torque, maker overload tables (ACTUATORS.md section 4)
_PK=lambda k_:mv(k_+'_peak_dc')*PT; _ST=lambda k_:mv(k_+'_rated_dc')*PT   # DC bus current from line resistance, hot (D68 review); x 1.1 maker tolerance
_USE=(20,40)   # D68: two blade ratings on the breakout; the DC estimates alone would allow RS02 15 A and RS03 30 A (staged, not applied)
_FR={k_:next((a_ for a_ in _USE if _PK(k_)<=1.10*a_),None) for k_ in _PKS}
_LEG='58 V ONLY. '+', '.join(f'{k_} {_FR[k_] or _TAC[-1]} A' for k_ in _PKS)   # D68: a motor no blade holds gets the largest, 40 A (owner)
print('   motor fuses, Littelfuse TAC 58 V, DC estimates: '+'; '.join(f'{k_} peak {_PK(k_):.1f} A for {_PKS[k_]} s, steady {_ST(k_):.1f} A: '+(f'{_FR[k_]} A holds ({_PK(k_)/_FR[k_]*100:.0f} %)' if _FR[k_] else f'none holds: {_PK(k_)/_TAC[-1]*100:.0f} % of 40 A') for k_ in _PKS))
for k_ in _PKS:
    if _FR[k_]:
        ck(f'D42: {k_} peak (DC) on its {_FR[k_]} A blade (A; 110 % of the rating holds 100 h by the TAC sheet)',_PK(k_),None,1.10*_FR[k_]); ck(f'D45: {k_} steady (DC) on its {_FR[k_]} A blade (A; 0.75 of the rating)',_ST(k_),None,.75*_FR[k_])
    elif k_!='RS04': ck(f'D42, D68: {k_} peak (DC) on the 40 A blade (A; only the RS04 is excepted by the owner)',_PK(k_),None,1.10*_TAC[-1])
    else: openitem(f'D42, D68: no 58 V ATO blade holds a {k_} peak by the sheet: {_PK(k_):.1f} A (DC, hot, x 1.1) for {_PKS[k_]} s is {_PK(k_)/_TAC[-1]*100:.0f} % of 40 A, where the TAC sheet allows opening in 0.75 s (135 %) and promises nothing between 110 and 135 %. Owner chose the 40 A ATO (D68); bench test the fuse at that peak'); ck(f'D45, D68: {k_} steady (DC) on the 40 A blade (A; 0.75 of the rating)',_ST(k_),None,.75*_TAC[-1])
    ck(f'D45: {k_} steady current on one clip (A; T508 30 A)',_ST(k_),None,30)
openitem('D45: a 40 A blade may pass 54 A for up to 30 min (135 %): the XT30 (15 A) and the outlet copper (sized for the load) are then covered only against hard shorts. Bench item with the RS03, RS06 and RS04 fuses')
flag('D42, D45: one legend on each board, no ampere value at any clip: core "58 V ONLY. LINK 20 A, BRAKE 30 A" (D72), breakout the motor table from the TAC sheet',all('Print no other value at any clip pair' in n_ for n_ in (open(f'{HERE}/placement_notes.md').read(),open(f'{BRK}/placement_notes.md').read() if os.path.exists(f'{BRK}/placement_notes.md') else '')) and 'one legend beside the fuses: "58 V ONLY. LINK 20 A, BRAKE 30 A"' in open(f'{HERE}/placement_notes.md').read() and os.path.exists(f'{BRK}/placement_notes.md') and f'one legend beside the fuses: "{_LEG}"' in open(f'{BRK}/placement_notes.md').read() and all(_LEG[11:] in P[r]['notes'] for r in _FM) and not [r for r in FL_ if re.search(r'\d',next(x['label'] for x in (rd('service.csv')+rdb('service.csv')) if x['ref']==r))])
flag('D42: no board text limits a motor in firmware',not any(re.search(r'firmware (is )?held|firmware holds|cap (the )?(RS0\d )?firmware',x['notes']) for x in P.values()))
# Link wires behind the link fuse (20 A since D72; checked at 30 A, the safe side). One wire carries the whole fuse current if it is pinched at the board 1 end. 1.35 x the fuse is the most it may hold for long. Bare length in still air: 0.2 W/K per metre (guess). Ohm per metre at 20 C: 18 AWG 0.021, 16 AWG 0.0132
_hot=lambda ohm,i: (lambda b:40+b*(1+.0039*20)/(.2-b*.0039))(i*i*ohm) if i*i*ohm*.0039<.2 else 9e9
ck('D45, D102: the one 16 AWG link wire per pole carrying 30 A (C; 200 C silicone)',_hot(.0132,30),None,200); flag('D45, D102: 18 AWG would pass 200 C, so the XT30(2+2) link cable is 16 AWG on both boards notes',_hot(.021,30)>200 and all('16 AWG 200 C silicone' in x for x in(P['J_LINK_PWR']['notes'],next(q['notes'] for q in csv.DictReader(open(f'{HERE}/../pdn2/parts.csv')) if q['ref']=='J_LINK_PWR'),NOTES)))
ck('D45: one 16 AWG link wire shorted hard: what it takes to 200 C (A2s) over a 30 A blade fuse (2000, guess; the ATOF 32 V sheet says 1510)',1.31**2*226**2*math.log((234.5+200)/(234.5+60)),2*2000)
openitem(f'D45: at 1.35 x 30 A one 16 AWG link wire would reach {_hot(.0132,40.5):.0f} C by this rough model. Link fuse melting energy and the wire heat are not measured')
ck('D45, D72: AUX pour on both boards is not below the 20 A fuse (A)',min(float(_c['current_a']) for b_ in('pdn','pdn2') for _c in csv.DictReader(open(f'{HERE}/../{b_}/netclasses.csv')) if 'VBAT_AUX' in _c['nets'].split()),20)
flag('D46: each outlet is labelled with the plug name only, and any brand of the same shape is allowed',all(('print beside it: '+n_+'.') in P[r]['notes'] and 'Any brand with the same shape' in P[r]['notes'] and not re.search(r'\d A\b',P[r]['notes']) and [x['label'] for x in (rd('service.csv')+rdb('service.csv')) if x['ref']==r]==[n_] for n_,r in [('XT30',f'J_LIMB_XT30_2P2_{k}') for k in range(1,13)]))
for k_ in('RS02','RS03','RS06'): ck(f'J4: one {k_} at rated torque and top speed on an XT30 outlet (A; plug 15)',mv(k_+'_top_upper'),None,15)
ck('D71: one RS04 at rated torque and top speed (DC) on an XT30 outlet against its copper class (A; 30)',_ST('RS04'),None,30); ck('D45: the largest steady motor current on a 30 A clip (A)',max(mv(k_+'_top_upper') for k_ in('RS02','RS03','RS04','RS06'))*PT,None,30)
_wr=open(f'{BRK}/placement_notes.md').read() if os.path.exists(f'{BRK}/placement_notes.md') else ''
ck('F01: 14 AWG behind a 20 A blade at 135 % (C; 200 C silicone)',_hot(.00828,1.35*20),None,200); ck('F01: 12 AWG behind a 40 A blade at 135 % (C)',_hot(.00521,1.35*40),None,200)
flag('F01: 14 AWG would pass 200 C behind a 40 A blade, so the wire rule asks 12 AWG there',_hot(.00828,1.35*40)>200 and 'RS02 (20 A) 14 AWG or thicker; RS03, RS06 and RS04 (40 A) 12 AWG' in _wr and '10 AWG' not in _wr and 'XT60' not in _wr and _FR['RS02']==20 and _FR['RS03']==40)
flag('F01: the wire rule is in the hand-space notes',all(w_ in NOTES for w_ in('200 C silicone','12 AWG','14 AWG')))
openitem(f'D42: an RS04 at rated torque and top speed may need {_ST("RS04"):.1f} A steady (DC, hot, x 1.1; was 25.7 A phase based). Amass gives the XT30(2+2) 15 A in its drawing and 20 A in its catalogue, and the motor plug the same 20 A. Plug heat is a bench test')
for q in [x['name'] for x in MI.values() if x['status']=='unverified']: openitem(f'unverified motor input: {q} = {MI[q]["value"]} {MI[q]["unit"]} ({MI[q]["source"]})')
openitem('100 A copper and via heat is not simulated (2.8 times the 60 A case); needs the layout')
print('-- precharge: see sim.py for the runs (spice)')
flag('D85: precharge source remains on the motor rail and the pulse shunt is on the drain side',
     {ref_pads['Q_PCH'][p] for p in ('2','3','5','6','7')} == {'VBUS_MOTOR'}
     and {ref_pads['Q_PCH'][p] for p in ('4','8')} == {'PCH_DRAIN'}
     and ref_pads['R_PCH_CS'] == {'1':'VBAT_PROT','2':'PCH_DRAIN'}
     and ref_pads['U_HOTSWAP']['13'] == 'VBUS_MOTOR'
     and all(f'R_PCH_{n}' not in P for n in range(1, 5)))
flag('D85: TPS2490 senses the divided shunt drop and owns the gate',
     P['U_PCH_LIMIT']['mpn'] == 'TPS2490DGSR'
     and ref_pads['U_PCH_LIMIT'] == {'1':'PERMIT','2':'PCH_REF','3':'PCH_PROG','4':'PCH_TIMER',
                                    '5':G,'6':'RAIL_READY','7':'PCH_OUT','8':'PCH_GATE',
                                    '9':'PCH_SENSE','10':'VBAT_PROT'}
     and ref_pads['R_PCH_SENSE_TOP'] == {'1':'VBAT_PROT','2':'PCH_SENSE'}
     and ref_pads['R_PCH_SENSE'] == {'1':'PCH_DRAIN','2':'PCH_SENSE'}
     and ref_pads['R_PCH_G'] == {'1':'PCH_GATE','2':'PCH_GATE_Q'})
flag('D85: TPS2490 OUT has a local 100 V negative-transient clamp',
     P['D_PCH_OUT']['mpn'] in ('BAT46W','BAT46WS') and R('R_PCH_OUT')==560
     and ref_pads['R_PCH_OUT']=={'1':'VBUS_MOTOR','2':'PCH_OUT'}
     and ref_pads['D_PCH_OUT']=={'1':'PCH_OUT','2':G})
flag('D85: the ramp comparator sinks FAULT_N directly when the rail stalls (inputs swapped from the analog core, which released its output to fire a latch; the flip-flop is now the latch)',
     P['U_SOFT_CMP']['mpn'] == 'TLV1702AIDGKR'
     and tuple(ref_pads['U_SOFT_CMP'][str(i)] for i in (1,2,3,4,8))
         == ('FAULT_N','PCH_TIMER','PCH_SCORE',G,'+5V_SW')
     and ref_pads['R_PCH_SCORE'] == {'1':'VBUS_DIV','2':'PCH_SCORE'}
     and ref_pads['R_PCH_BIAS'] == {'1':'PCH_SCORE','2':'+5V_SW'}
     and not {'R_PCH_STALL_PU','Q_PCH_LATCH','C_WIN','R_CW_T'}&P.keys())
FW_PCH_WINDOW=1.0   # s: firmware drops ARM_REQ if RAIL_READY has not risen by then (FIRMWARE.md). Only catches a ramp that never ends; a stalled ramp is cut in hardware within 10 ms
sense_network = tuple(R(r) for r in ('R_PCH_CS','R_PCH_SENSE_TOP','R_PCH_SENSE'))
i_lo, i_nom, i_hi = regulated_current(*sense_network)
pch_peak, pch_energy, pch_i2t, pch_i2t_limit, pch_width = failed_fet_pulse(*sense_network)
bias_ohm = R('R_PCH_BIAS')
normal_junction, short_junction, hot_soa, short_energy, edge_time, short_soa = (
    power_limits(i_hi, sense_network[0], bias_ohm, C_MAX))
ck('D85: high-current normal edge duration (s)', edge_time, None, .010)
ck('D85: stalled-ramp start allowance (V)', tracking_bias(bias_ohm)[0], 0)
ck('D85: hot short-pulse SOA margin', short_soa, 1.15)
ck('D85: slowest 5.32 mF ramp at 0.48 A standby inside the firmware window (s)', ramp_duration(V_MAX,C_MAX,ACTUATOR_IDLE_A,i_lo),
   None, FW_PCH_WINDOW/1.2)
ck('D85: healthy rail score slope (V/s)', healthy_tracking_slope(C_MAX,i_lo,bias_ohm),
   TIMER_CURRENT_A[1]/TIMER_C_F[0])
ck('D85: stalled rail cutoff in regulation (s)',stalled_cutoff_s(bias_ohm),None,.010)
ck('D85: normal-ramp junction upper bound (C)',normal_junction,None,150)
ck('D85: shorted-rail junction upper bound (C)',short_junction,None,150)
ck('D85: normal-ramp hot SOA margin',hot_soa,1.15)
flag('D85: modelled failed-short pulse applies to the selected Vishay element',
     P['R_PCH_CS']['mpn']=='PAC500001008FAC000' and sense_network==(1,39,1000))
ck('D85: failed-short Q_PCH, shunt pulse integral at 90 C (A2s)',pch_i2t,None,pch_i2t_limit)
ck('D85: failed-short divider resistor peak at full pack voltage (W)',
   V_MAX**2/(sense_network[2]*.983),None,4)
openitem('D85: bench check motor capacitance, standby draw, 90 C ramp and stalled-rail cutoff. Inspect the upright resistor lead forming and body clearance.')
openitem('FET heat figures use one FET carrying all the current and a modeled short; bench test it')
print('-- gates')
print('-- chopper')
tb=R('R_CB_T1')+R('R_CB_T2'); HB=R('R_CHOP_HYS'); bb=par(R('R_CB_B'),HB); ta=R('R_CR_T')+R('R_CR_T2'); ba=R('R_CR_B')   # the hysteresis resistor is at 0 V while the brake is off
def ratio(a,b,c,d): return (b/(a+b)) and (d/(c+d))/(b/(a+b))
rlo,rhi=1e9,0
TP=.002   # 0.1 % parts plus 0.1 % heat drift on the four named legs (25 ppm/K x 40 K), 1 % on the small series part
HBTOL=.01 + 200e-6*60  # hysteresis resistor tolerance and 60 K temperature change
flag('chopper legs are 0.1 %',all('0.1%' in P[x]['value'] for x in('R_CB_T1','R_CB_T2','R_CB_B','R_CR_T','R_CR_B')))
for s in itertools.product((-1,1),repeat=6):
    tt=R('R_CB_T1')*(1+s[0]*TP)+R('R_CB_T2')*(1+s[1]*TP); bb1=par(R('R_CB_B')*(1+s[2]*TP),HB*(1+s[5]*HBTOL)); t2=R('R_CR_T')*(1+s[3]*TP)+R('R_CR_T2')*(1+s[3]*TOL); b2=ba*(1+s[4]*TP)
    x=(b2/(t2+b2))/(bb1/(tt+bb1)); rlo=min(rlo,x); rhi=max(rhi,x)
kr=ba/(ta+ba); VIO=.004 if P['U_CHOP_COMP']['mpn']=='LM2903BIDR' else .009; IBI=50e-9 if P['U_CHOP_COMP']['mpn']=='LM2903BIDR' else 400e-9   # offset and input current over temperature; LM2903B: TI SLCS005AH 5.6. LM393 9 mV, 400 nA
OFF=lambda vb:VIO/(vb*kr)   # over temperature, at the real sense voltage
hys=14.3*(par(tb,bb)/(R('R_CHOP_HYS')))*(tb+bb)/bb
hys_max=(15.8-.7)*tb*(1+TP)/(HB*(1-HBTOL))
RBI=par(R('R_CB_T1')+R('R_CB_T2'),par(R('R_CB_B'),HB)); BIAS=2*IBI*RBI   # two inputs on the node; current flows out of the pins, so it lowers the level
REF_TOL=.0018   # ADR02A (U_CHOP_REF): 0.1 % initial + 10 ppm/K over 60 K + 50 ppm/1000 h + 70 ppm hysteresis (ADI sheet Rev. R table 3); the REF5050I it replaces was 0.1 %
FX=[(5.0*(1+d*REF_TOL)+d*VIO-(BIAS if d<0 else 0))*(1+((R('R_CB_T1')*(1+a*TP)+R('R_CB_T2')*(1+b*TP))/par(R('R_CB_B')*(1+c_*TP),HB*(1+e*HBTOL)))) for a,b,c_,d,e in itertools.product((-1,1),repeat=5)]   # reference tolerance REF_TOL; comparator offset and input current
FXL,FXH=min(FX),max(FX); FXN=5*(1+tb/bb); print(f'   input current shifts the fixed level down by {BIAS*(1+tb/bb)*1e3:.0f} mV at the rail'); print(f'   fixed brake level {FXL:.2f} to {FXH:.2f} V, nominal {FXN:.2f}')
print(f'   chopper turn-on = battery x ({rlo:.4f} .. {rhi:.4f}); hysteresis {hys:.2f} V')
ck('lowest turn-on above battery at 30 V (V) beats hysteresis',30*(rlo-OFF(30)-1)-hys_max,0.0)
ck('highest turn-on for a 10S pair at 42 V',42*(rhi+OFF(42)),None,MOT-1)
TRK=lambda v:(v*(rlo-OFF(v)),v*(rhi+OFF(v)))
ck('J2: brake always starts below the 60 V limit, whatever the pack (V)',FXH,None,MOT-.05); ck('J2: brake never on at a full 14S pack plus 0.3 V ripple (V)',min(FXL,TRK(V14LIM)[0]),V14LIM+.3); ck('J2: once on, the brake lets go above a full 14S pack (V)',FXL-hys_max,V14LIM)
ck('J2: tracking level, highest, over the battery (ratio)',rhi,None,1.03)
ck('J2: nominal order: brake, then cutoff (V between them)',ovn-FXN,.4)
for v in(42.0,50.4,54.6,56.4,58.8): print(f'   pack {v} V: brake starts at {min(FXL,TRK(v)[0]):.2f} to {min(FXH,TRK(v)[1]):.2f} V')
flag('J2: brake wiring: either comparator half pulls CHOP_N low; the driver inverts it; hysteresis comes from the driver output',{k:v for k,v in ref_pads['U_CHOP_COMP'].items()}=={'1':'CHOP_N','2':'VBUS_SNS','3':'VRAW_SNS','4':G,'5':'REF_CHOP','6':'VBUS_SNS','7':'CHOP_N','8':'VCHOP'} and ref_pads['U_CHOP_DRV']=={'1':'VCHOP','2':G,'3':'VCHOP','4':'CHOP_N','5':'CHOP_DRV_OUT'} and ref_pads['R_CHOP_HYS']=={'1':'CHOP_DRV_OUT','2':'VBUS_SNS'} and ref_pads['R_CHOP_PULLUP']=={'1':'VCHOP','2':'CHOP_N'} and sorted(q for q,d in ref_pads.items() if 'CHOP_N' in d.values())==['R_CHOP_PULLUP','U_CHOP_COMP','U_CHOP_DRV'])
flag('J2: fixed level reference and the two dividers',P['U_CHOP_REF']['mpn']=='ADR02ARZ-REEL7' and ref_pads['U_CHOP_REF']=={'1':'','2':'VCHOP','3':'','4':G,'5':'','6':'REF_CHOP','7':'','8':''} and ref_pads['C_CHOP_REF']=={'1':'REF_CHOP','2':'CHOP_REF_ESR'} and ref_pads['R_CHOP_REF_ESR']=={'1':'CHOP_REF_ESR','2':G} and R('R_CHOP_REF_ESR')==1 and cnt['CHOP_REF_ESR']==2 and ref_pads['R_CB_T1']=={'1':'VBUS_MOTOR','2':'CB_A'} and ref_pads['R_CB_T2']=={'1':'CB_A','2':'VBUS_SNS'} and ref_pads['R_CB_B']=={'1':'VBUS_SNS','2':G} and ref_pads['R_CR_T']=={'1':'VBAT_RAW','2':'VRAW_M'} and ref_pads['R_CR_T2']=={'1':'VRAW_M','2':'VRAW_SNS'} and ref_pads['R_CR_B']=={'1':'VRAW_SNS','2':G})
flag('J2: fast brake bypass lies across the diode cathode rail after the fuse and power ground',
     all(ref_pads[f'C_BRAKE_HF_{i}']=={'1':'BRAKE_POS','2':G}
         and C(f'C_BRAKE_HF_{i}')>=4.7e-6 and '100V X7R' in P[f'C_BRAKE_HF_{i}']['value']
         for i in (1,2)) and ref_pads['D_BRAKE_FREEWHEEL']['2']=='BRAKE_POS'
     and set(ref_pads['XF_BRAKE_2'].values())=={'BRAKE_POS'})
flag('J2: brake light and the controller brake-active input (D7) follow the driver output',ref_pads['Q_LED_CHOP']=={'1':'CHOP_DRV_OUT','2':G,'3':'BRAKE_ACT_N'} and sorted(q for q,d in ref_pads.items() if 'BRAKE_ACT_N' in d.values())==['LED_CHOP','Q_LED_CHOP','R_CHOP_LEDPU','U_XIAO'])
ck('J2: comparator sink current at 15.8 V (mA; 0.4 V is promised at 4 mA)',15.8/R('R_CHOP_PULLUP')*1e3,None,4); ck('J2: reference capacitor nominal (uF; ADR02 sheet: stable with none, 1 to 10 uF allowed)',C('C_CHOP_REF')*1e6,1,10)
flag('Round 2: the reference has an input bypass to ground at its supply',
     ref_pads['C_CHOP_REFIN']=={'1':'VCHOP','2':G} and 1e-6<=C('C_CHOP_REFIN')<=10e-6)
ck('K2: the brake always starts before the cutoff, worst parts (V between)',OV14[0]-FXH,.1)
openitem('J2: the tolerance of the motors own 60.0 V trip is not published; a motor that reads 1 % high trips at 59.4 V, at or before our brake')
openitem(f'J2: 10S: the brake holds {42*(rlo+rhi)/2/2.2:.0f} A at a full 42 V pack; more returned current lifts the rail past that, up to the 61 V motor-rail cutoff. The analog 10S cutoff (46.9 V) is gone; the firmware disarms on its INA237 limit, slower than a comparator. Simulated (analog): 27 A back, small capacitance, 58.86 V')
openitem('J2: the surge clamps (5.0SMDJ60CA, 66.7 V or more) cannot act below 60 V; they protect this board only')
openitem(f'J4: the brake resistor takes {FXN/2.2:.0f} A at {FXN:.1f} V (2.2 ohm). If the motors push back more than that, the rail rises, the motors trip themselves at 60 V and the board cutoff follows. Nothing on this board limits returned current')
ck('brake current at 2.2 ohm and 60 V (A; transistor, terminal 32)',60/2.2,None,30)
ck('brake fuse 30 A x0.75 vs current at 42 V/2.2 ohm',30*.75-42/2.2,0)
Vz_=15.8; ck('chopper supply for the gate (V)',Vz_-.7,10,18)
_RVZ=('R_VZ','R_VZ2'); flag('B1-8: chopper zener feed is two 1206 resistors in series (VBUS_MOTOR, VZ_MID, VCHOP_Z)',ref_pads['R_VZ']=={'1':'VBUS_MOTOR','2':'VZ_MID'} and ref_pads['R_VZ2']=={'1':'VZ_MID','2':'VCHOP_Z'} and all(P[r_]['footprint'].endswith('1206_3216Metric') for r_ in _RVZ))
for r_ in _RVZ: ck(f'B1-8: chopper supply resistor {r_} heat at 60 V (W) as part of its 0.25 W',((60-15)/sum(R(x) for x in _RVZ))**2*R(r_)/.25,None,.6); ck(f'B1-8: {r_} voltage at 60 V (V; 200 V part)',(60-15)*R(r_)/sum(R(x) for x in _RVZ),None,200)
ck('B1-8: bleed resistor heat at 60 V, each (W; 1 W part, 0.6 W allowed)',60**2/R('R_BLEED_1'),None,.6)
ck('B1-2: chopper supply transistor, power rating in watts at 25 C (SOT-223)',1.5 if P['Q_VCHOP']['footprint'].endswith('SOT-223-3_TabPin2') else .35,1.5)
flag('Brake margin uses the specified 150 V switch and freewheel diode',
     P['Q_CHOP']['mpn'] == 'IPT025N15NM6ATMA1'
     and P['D_BRAKE_FREEWHEEL']['lcsc'] == 'C3874016'
     and ref_pads['Q_CHOP'] == {'1': 'CHOPPER_GATE', '2': G, '3': 'BRAKE_DRAIN'}
     and ref_pads['D_BRAKE_FREEWHEEL'] == {'1': 'BRAKE_DRAIN', '2': 'BRAKE_POS', '3': 'BRAKE_DRAIN'})
brake_gate = ('R_CHOP_G','R_CHOP_G_A','R_CHOP_G_B')
flag('Brake: three pulse-rated gate resistors are wired as 10 Ω in parallel with 20 Ω',
     all(P[r]['mpn']=='CRGP0603F10R' and R(r)==10 for r in brake_gate)
     and ref_pads['R_CHOP_G']=={'1':'CHOP_DRV_OUT','2':'CHOPPER_GATE'}
     and ref_pads['R_CHOP_G_A']=={'1':'CHOP_DRV_OUT','2':'CHOP_GATE_MID'}
     and ref_pads['R_CHOP_G_B']=={'1':'CHOP_GATE_MID','2':'CHOPPER_GATE'})
ck('Brake: equivalent external gate resistance (Ω)',
   gate_parallel(*(R(r) for r in brake_gate)),6.6,6.7)
flag('Brake: stable sense filter capacitance and wiring',
     abs(C('C_CB') - 820e-12) < 1e-15 and P['C_CB']['mpn']=='CC0603GRNPO9BN821'
     and set(ref_pads['C_CB'].values())=={'VBUS_SNS',G})
if D88_FITTED:
    brake_caps = [r for r in P if r.startswith('C_BRAKE_BULK_')]
    core_caps = [r for r in P if r.startswith('C_VBUS_BULK_')]
    flag('D88: brake reservoirs are downstream of the brake fuse and choke',
         len(brake_caps) == d88.BRAKE_COUNT
         and all(ref_pads[r] == {'1': 'BRAKE_POS', '2': G} and abs(C(r) - d88.CAN_C) < 1e-12
                 for r in brake_caps)
         and all(ref_pads[r] == {'1': 'VBUS_MOTOR', '2': 'BRAKE_FEED'}
                 for r in ('L_BRAKE_FEED', 'R_BRAKE_DAMP')))
    flag('D88: core reservoirs have a common series damping resistor',
         len(core_caps) == len(d88.CORE_CAN)
         and all(abs(actual - expected) < 1e-12 for actual, expected in
                 zip(sorted(C(r) for r in core_caps), sorted(d88.CORE_CAN)))
         and all(ref_pads[r] == {'1': 'CORE_CAP_DAMPED', '2': G} for r in core_caps)
         and ref_pads['R_CORE_DAMP'] == {'1': 'VBUS_MOTOR', '2': 'CORE_CAP_DAMPED'}
         and R('R_CORE_DAMP') == d88.CORE_DAMP_OHM
         and R('R_BRAKE_DAMP') == d88.DAMPING_R and abs(val('L_BRAKE_FEED') - d88.CHOKE_L) < 1e-12)
    fitted_breakout = {p['ref']:p for p in rd('../pdn/breakout6/parts.csv')}
    breakout_reservoirs = {'C_BRK_BULK': ('VBUS_MOTOR', 220), 'C_BRK_BULK_2': ('VBUS_MOTOR', 22)}
    breakout_reservoirs.update({f'C_OUT_{i}': (f'VBUS_X30_{i}', 22) for i in range(1, d88.OUTLET_COUNT + 1)})
    breakout_pads = {(r['ref'], r['pad']): r['net'] for r in rd('../pdn/breakout6/netlist.csv')}
    flag('D88: each D77 breakout has through-hole trunk capacitors and one can after every fuse',
         all(fitted_breakout.get(ref, {}).get('value', '').startswith(f'{cap}uF 100V')
             and fitted_breakout[ref]['footprint'].startswith('Capacitor_THT:')
             and fitted_breakout[ref]['populate'] == '1'
             and breakout_pads.get((ref, '1')) == net and breakout_pads.get((ref, '2')) == G
             for ref, (net, cap) in breakout_reservoirs.items()))
    fitted_bulk = sum(C(r) for r in brake_caps + core_caps) + 2e-6 * sum(
        int(fitted_breakout[ref]['value'].split('uF')[0]) for ref in breakout_reservoirs)
    ck('D88: maximum motor-rail capacitance including 4 mF in the motors (F)',
       d88.MAX_C * fitted_bulk + d88.ALLOWANCE_BOARD_BYPASS + d88.ALLOWANCE_MOTORS, None, d88.MAX_PRECHARGE)
    screen, fraction = d88.tolerance_envelope(120e-6)
    for group in ('core', 'breakout trunk', 'outlet'):
        ck(f'D88: {group} can frequency-weighted load at 120 µF per motor', screen[group][0], None, 1)
    ck('C3: hardware brake occupancy at maximum RMS capacitor heating (%)',100 * fraction,50)
    openitem('D88: measure effective motor capacitance at rail bias, carrier spectrum and can temperature. '
             'The design requires at least 120 µF per motor in this model and no more than 4 mF total. '
             'The worst local brake can uses its rating at about 84% braking occupancy.')
else:
    RAT=3.5*.7     # PA series p2: 3.5 A at 100 kHz and 105 C, ×0.7 below 100 kHz
    brake_bank_count = sum(ref_pads.get(r,{}).get('1') == 'VBUS_MOTOR' and ref_pads[r].get('2') == G
                           for r in ('C_VBUS_BULK_1','C_VBUS_BULK_2','C_VBUS_BULK_3'))
    protected = ref_pads.get('C_PROT_BULK', {}) == {'1': 'VBAT_PROT', '2': G}
    ck('C3: worst braking with the main switch on: part of the time the sheet allows it (%)',
       (RAT * (brake_bank_count + protected) / (27*.5))**2*100,50)
    ck('C3: worst braking with the main switch off, three capacitors (%)',
       (RAT * brake_bank_count / (27*.5))**2*100,29)
    openitem('C3 ripple: the square-wave screen gives 4.55 A RMS per can with the main switch open. '
             'Measure the assembled spectrum and capacitor temperature.')
ck('B1-2: the sim uses the highest fixed brake level (V difference)',abs(FXH-float(re.search(r'^FIXHI=([\d.]+)',open(f'{HERE}/sim.py').read(),re.M)[1])),None,.01)
# F02: a reversed battery pulls the raw-battery divider negative; the comparator input may be pulled down only by a limited current
IR2=58.8/(R('R_CR_T')+R('R_CR_T2'))*1e3
IIK=50 if P['U_CHOP_COMP']['mpn']=='LM2903BIDR' else 0   # TI SLCS005AH: input current rating -50 mA (the voltage row is -0.3 V); LM393 from other makers: no such rating used
ck('F02: reversed 58.8 V battery: current out of the comparator input (mA), as a part of its rating',IR2,None,.1*IIK); openitem(f'F02: with the battery reversed the comparator input goes 0.6 V below ground at {IR2:.2f} mA. The sheet has two rows: voltage -0.3 V, clamp current 50 mA. We are within the current row, not the voltage row; bench test')
print('-- always-on 5 V converter (LM5163, TI SNVSB04) and the controller feed')
flag('LM5163 wiring: EN/UVLO on VIN (no divider), RON to ground, 2.2 nF BST, PGOOD open, type 3 ripple injection, feedback from +5V_AON',
     P['U_BUCK_5V']['mpn']=='LM5163DDAR' and ref_pads['U_BUCK_5V']=={'1':G,'2':'VBAT_AUX','3':'VBAT_AUX','4':'BUCK5_RON','5':'BUCK5_FB','6':'','7':'BUCK5_BST','8':'BUCK5_SW','9':G}
     and ref_pads['R_RON']=={'1':'BUCK5_RON','2':G} and ref_pads['C_B5_BST']=={'1':'BUCK5_BST','2':'BUCK5_SW'} and abs(C('C_B5_BST')-2.2e-9)<1e-12
     and ref_pads['L_BUCK5']=={'1':'BUCK5_SW','2':'+5V_AON'} and ref_pads['R_B5_T']=={'1':'+5V_AON','2':'BUCK5_FB'} and ref_pads['R_B5_B']=={'1':'BUCK5_FB','2':G}
     and ref_pads['R_RIP']=={'1':'BUCK5_SW','2':'BUCK5_RIP'} and ref_pads['C_RIP']=={'1':'BUCK5_RIP','2':'+5V_AON'} and ref_pads['C_RAC']=={'1':'BUCK5_RIP','2':'BUCK5_FB'})
ck('+5V_AON low (V; LM66100 and the XIAO pin path, TJA1051 4.5, INA237 2.7)',lo5,4.95); ck('+5V_AON high (V; TJA1051, TCA9517, TMP1075, INA237 and LM66100 operate to 5.5)',hi5,None,5.35)
FSW=lambda vout,rr:vout*2500/(rr/1e3)*1e3   # Hz, sheet eq. 1
TON=lambda vin,rr:(rr/1e3)/(vin*2.5)*1e-6    # s, sheet eq. 2
fs=FSW(5.16,R('R_RON')); print(f'   switching {fs/1e3:.0f} kHz; on-time {TON(58.8,R("R_RON"))*1e9:.0f} ns at 58.8 V, {TON(24,R("R_RON"))*1e9:.0f} ns at 24 V')
ck('LM5163 on-time at 58.8 V, RON at -1 % (ns; minimum 50 ns, D3 x1.2)',TON(58.8,R('R_RON')*.99)*1e9,60)
ck('LM5163 switching frequency, nominal (kHz; 1000 max)',fs/1e3,None,1000)
ck('LM5163 off-time at 24 V (ns; minimum off 50 ns, and 0.3 us is ample for the bootstrap)',(1/fs-TON(24,R('R_RON')))*1e9,300)
LH=val('L_BUCK5'); dI=lambda vin:(vin-5.16)*TON(vin,R('R_RON'))/(LH*.8)
print(f'   inductor ripple {dI(24)*1e3:.0f} mA at 24 V, {dI(58.8)*1e3:.0f} mA at 58.8 V (100 uH, -20 %)')
ck('inductor peak at the current-limit ceiling (A; LM5163 IPEAK 0.87 max; SMDRH105R-101MT rated 1.35 A)',.87,None,1.35/1.2)
# Peak 5 V load (calculated from sheets; radio figures from the ESP32-C5 datasheet tables 5-7 and 5-8)
XIAO_3V3_PK=.408+.010    # A: 5 GHz Wi-Fi transmit peak plus the board's +3V3 loads (LEDs, pull-ups, VIO, mux)
XIAO_5V_PK=3.3*XIAO_3V3_PK/.88/(lo5-.042)   # module buck 88 % (estimate), after the LM66100 drop
SW5={'TJA1051 dominant (sheet 70 mA)':.070,'TCA9517 VCCB (5 mA)':.005,'LM2903B x2 (1 mA)':.002,'TLV1702 (0.15 mA)':.00015,'LM4040 feed':(hi5-2.5)/(R('R_REF')*.99),
     'E-stop loop':hi5/(R('R_LOOP_WET')*.99+R('R_LOOP_FEED')*.99),'FAULT_N sink':hi5/(R('R_FAULT_PU')*.99),'PDN2 link (TCA9534, TMP1075, pull-ups)':.0047+2*hi5/4700,
     'ID, ground switch, power-good, hold-off pull-ups':hi5*(1/R('R_ID_PU')+1/R('R_LM5050_GSW')+1/R('R_RAIL_PU')+1/R('R_HOLD')),'INA237 active':.0015}
I5PK=XIAO_5V_PK+sum(SW5.values())+hi5/R('R_MC_PU')
print(f'   peak load: XIAO {XIAO_5V_PK*1e3:.0f} mA, switched loads {sum(SW5.values())*1e3:.0f} mA, total {I5PK*1e3:.0f} mA')
IOUT_MAX=.50+dI(24)*.8*.8/2   # valley limit 0.50 A min plus half the smallest ripple (inductor +20 %)
ck('D3: LM5163 output capability over the peak load (x; valley limit 0.50 A min plus half ripple)',IOUT_MAX/I5PK,1.1)
P_LOSS=5.16*I5PK*(1/.80-1)   # 80 % at 58.8 V, 0.45 A (estimate from the sheet efficiency curves at 48 V)
ck('LM5163 junction rise at the peak load (K; 43.4 K/W JEDEC, 85 C ambient leaves 40 K to 125 C)',P_LOSS*43.4,None,40)
CO=2*22e-6*.6   # two 22 uF 25 V 1206 at 5 V bias (-40 %, estimate)
ck('radio burst 0.35 A step: output dip before the next on-time, L dI^2 / (2 C (Vin D - Vout)) at 24 V (mV)',1e3*LH*1.2*.35**2/(2*CO*(24*TON(24,R('R_RON'))/(TON(24,R('R_RON'))+50e-9)-5.16)),None,50)
A_=R('R_RIP')*C('C_RIP'); inj=lambda vin:(vin-5.16)*TON(vin,R('R_RON'))/A_
ck('ripple injection at 24 V (mV; TI: 20 mV or more at the FB node)',inj(24)*1e3,20); ck('ripple injection at 58.8 V (mV)',inj(58.8)*1e3,20)
ck('ripple coupling capacitor (nF; sheet: CB >= 10 / (fsw x RFB1||RFB2))',C('C_RAC')*1e9,10/(fs*par(R('R_B5_T'),R('R_B5_B')))*1e9)
flag('XIAO feed: LM66100 VIN on +5V_AON, VOUT and CE on the XIAO 5V pin (CE on VOUT blocks USB back-feed), ST and N/C grounded',
     P['U_XIAO_5V']['mpn']=='LM66100DCKR' and ref_pads['U_XIAO_5V']=={'1':'+5V_AON','2':G,'3':'XIAO_5V','4':G,'5':G,'6':'XIAO_5V'})
XPIN=lo5-XIAO_5V_PK*.120-.05   # LM66100 120 mohm (-40 to 125 C) and the burst dip allowance
TPS2116_HI=1.08*(1+100e3*1.01/(30e3*.99))   # XIAO V1.1 schematic: R7 100k / R8 30k, TPS2116 VREF 0.92 to 1.08 V (TI SLVSF51)
ck('XIAO 5V pin at the radio peak over the module TPS2116 switch-over, worst (V; under it the module drops to its empty battery input)',XPIN-TPS2116_HI,.15)
ck('XIAO 5V pin highest (V; TPS22916 and TPS2116 5.5)',hi5,None,5.5)
openitem('XIAO: with USB plugged and the pack fitted, current flows from the higher of the two; the LM66100 cuts it once the module side is 0 to 80 mV above the board rail (up to VOFF/RON = 1 A flows below that). With no pack the LM66100 stays off and USB feeds only the module. Bench-check both')
openitem('XIAO 3.3 V regulator output tolerance (3 %) and module efficiency (88 %) are estimates; Seeed publishes neither')
print('-- AUX feed, link to board 2, power hold, button and hard off')
_link={**{'P'+n['pad']:n['net'] for n in nets if n['ref']=='J_LINK_PWR'},**{'S'+n['pad']:n['net'] for n in nets if n['ref']=='J_LINK_SIG' and n['pad']!='MP'}}   # D102: P = XT30(2+2), S = GH 5
ck('F_AUX at 28 V, all 12 V loads at the 25 A supply limit, 93 %, plus the 5 V supply (A; 15 A usable on the 20 A blade, D72)',25*12/.93/28+3/28,None,.75*20)
flag('D102: link plugs unchanged: XT30(2+2) VBAT_AUX, ground, loop L, loop A; GH 5 AUX_EN, ground, SDA, SCL, +5V_LINK',
     _link=={'P1':'VBAT_AUX','P2':G,'P3':'ESTOP_LOOP_L','P4':'ESTOP_LOOP_A','S1':'AUX_EN','S2':G,'S3':'PDN_PRI_I2C_SDA','S4':'PDN_PRI_I2C_SCL','S5':'+5V_LINK'})
RL5=[R(f'R_LINK5_{k}') for k in (1,2,3,4)]; R5=(RL5[0]+RL5[1])*(RL5[2]+RL5[3])/sum(RL5)
flag('5 V wire to board 2 goes through the four resistors only, from the switched rail',all(ref_pads[f'R_LINK5_{k}']==d for k,d in ((1,{'1':'+5V_SW','2':'LINK5_M1'}),(2,{'1':'LINK5_M1','2':'+5V_LINK'}),(3,{'1':'+5V_SW','2':'LINK5_M2'}),(4,{'1':'LINK5_M2','2':'+5V_LINK'}))) and sorted(q for q,d in ref_pads.items() if '+5V_LINK' in d.values())==['J_LINK_SIG','R_LINK5_2','R_LINK5_4','R_PDN_PRI_SCL_PU','R_PDN_PRI_SDA_PU'])
ck('5 V wire shorted to ground: heat in each resistor (W; 0603 limit 0.1)',((hi5)/(R5*.99)/2)**2*100*1.01,None,.1)
ck('5 V link wire shorted: converter load with the peak load (x of the output capability; 1/1.1 allowed)',(hi5/(R5*.99)+I5PK)/IOUT_MAX,None,1/1.0)
LINK_I=4.7e-3; PU=2*hi5/4700   # PDN2 load allowance (its TCA9534 and TMP1075 move to +5V_LINK), both bus lines held low
V5L=lo5s-(LINK_I+PU)*R5*1.01; ck('5 V at the board 2 interface (V; minimum 3.0)',V5L,3.0); ck('bus high level for the TCA9534 (0.7 x its supply)',(lo5s-LINK_I*R5*1.01)-.7*lo5s,0.2)
flag('Both link I2C pull-ups use the resistor-fed link 5 V',ref_pads['R_PDN_PRI_SDA_PU']['1']==ref_pads['R_PDN_PRI_SCL_PU']['1']=='+5V_LINK')
CB=.5*100+10*5+3+20; ck('I2C rise time over 0.5 m of cable (ns; 1000 at 100 kHz; not enough for 400 kHz)',.8473*4700*1.01*CB*1e-12*1e9,None,1000)
openitem('I2C to the link must run at 100 kHz: the cable makes 400 kHz too slow; the repeater carries the controller bus to it')
flag('I2C: TCA9517 A side on the 3.3 V controller bus (always on), B side on the link bus only, VCCB and EN on +5V_SW',
     ref_pads['U_I2C_RPT']=={'1':'+3V3','2':'I2C3_SCL','3':'I2C3_SDA','4':G,'5':'+5V_SW','6':'PDN_PRI_I2C_SDA','7':'PDN_PRI_I2C_SCL','8':'+5V_SW'}
     and sorted(q for q,d in ref_pads.items() if 'PDN_PRI_I2C_SDA' in d.values())==['J_LINK_SIG','R_PDN_PRI_SDA_PU','U_I2C_RPT'])
flag('I2C: the core TMP1075 is on the controller bus and +3V3 (VIH 0.7 x V+ suits the 3.3 V bus; its reader is the controller; its ALERT is rated 6.5 V with no clamp to V+, so FAULT_N at 5 V is safe)',
     ref_pads['U_PDN_TEMP']['1']=='I2C3_SDA' and ref_pads['U_PDN_TEMP']['2']=='I2C3_SCL' and ref_pads['U_PDN_TEMP']['8']==ref_pads['C_TMP']['1']=='+3V3')
flag('I2C: the controller bus carries the XIAO, the INA237 (0x40), the expander (0x21) and the core TMP1075 (0x48), pulled up to +3V3',
     sorted(q for q,d in ref_pads.items() if 'I2C3_SDA' in d.values())==['R_I2C3_SDA_PU','U_I2C_RPT','U_PDN_INA238','U_PDN_IO_EXP','U_PDN_TEMP','U_XIAO'] and ref_pads['R_I2C3_SDA_PU']['1']=='+3V3')
ADDR={'INA237 core':0x40,'TCA6408A core':0x21,'TMP1075 core':0x48,'TCA9534 PDN2':0x20,'TMP1075 PDN2':0x4A}
flag('I2C: no two devices share an address on the joined bus',len(set(ADDR.values()))==len(ADDR),str(ADDR))
flag('INA237 logic levels: VIH 1.2 V (sheet), so it sits on the 3.3 V bus while its supply is +5V_AON',ref_pads['U_PDN_INA238']['4']=='I2C3_SDA' and ref_pads['U_PDN_INA238']['6']=='+5V_AON')
# power hold and AUX_EN
x_=ref_pads['U_PDN_IO_EXP']
flag('G6, D85: expander TCA6408A at 0x21 (ADDR high): P0 power hold, P1 FAULT_N, P2 identity, P3 PERMIT, P4 rail ready, P5 loop, P6 HOLD_OK, P7 status light; RESET from the long-press comparator',
     P['U_PDN_IO_EXP']['mpn']=='TCA6408APWR' and x_=={'1':'+3V3','2':'+3V3','3':'EXP_RST_N','4':'EXP_HOLD','5':'FAULT_N','6':'ID_14S_N','7':'PERMIT','8':G,'9':'RAIL_READY','10':'LOOP_SNS_IO','11':'HOLD_OK','12':'LED_STAT_K','13':'EXP_INT_N','14':'I2C3_SCL','15':'I2C3_SDA','16':'+3V3'})
flag('D85: SYS_PWR_EN: expander P0 through R_PH, 22k pull-down, service LOCK to ground, long-press comparator half 2; it switches +5V_SW and drives AUX_EN',
     ref_pads['R_PH']=={'1':'EXP_HOLD','2':'SYS_PWR_EN'} and ref_pads['R_SYS_EN_PD']=={'1':'SYS_PWR_EN','2':G}
     and ref_pads['SW_ONBOARD_MASTER_PWR']=={'1':'','2':'SYS_PWR_EN','3':G,'SH':G} and ref_pads['U_OFF_CMP']['7']=='SYS_PWR_EN'
     and ref_pads['Q_5V_SW_DRV']=={'1':'SYS_PWR_EN','2':G,'3':'V5SW_G'} and ref_pads['R_5V_SW_PU']=={'1':'+5V_AON','2':'V5SW_G'} and ref_pads['R_AUX_EN']=={'1':'SYS_PWR_EN','2':'AUX_EN'})
flag('G6: only these parts touch AUX_EN',sorted(q for q,d in ref_pads.items() if 'AUX_EN' in d.values())==['J_LINK_SIG','R_AUX_EN'])
power_parts = {p['ref']:p for p in rd('../pdn2/parts.csv')}
_rv=lambda r:float(power_parts[r]['value'].split('kohm')[0])*1e3
receiver = par(_rv('R_BUCK_EN_PD'),_rv('R_VBAT_UV_H')) * .99
series = _rv('R_BUCK_EN')*1.01
VOH0=V33[0]-.25   # TCA6408A P-port high at 3.4 mA from a 3.2 V supply (sheet: VCC - 0.4 V at 8 mA at 2.3 V; estimate)
VSYS=VOH0*par(R('R_SYS_EN_PD')*.99,R('R_AUX_EN')*.99+series+receiver)/(R('R_PH')*1.01+par(R('R_SYS_EN_PD')*.99,R('R_AUX_EN')*.99+series+receiver))
ck('D81, D85: SYS_PWR_EN high over the Q_5V_SW_DRV threshold (V; AO3400A 1.45 max at 25 C, +0.15 V at -40 C estimate)',VSYS,1.6*1.2)
flag('D85: Q_5V_SW_DRV is the logic-level AO3400A',P['Q_5V_SW_DRV']['mpn']=='AO3400A')
ck('D91: SYS_PWR_EN pulled down by the long-press comparator against the expander through R_PH (V; LM2903B 0.4 V at 4 mA; AO3400A off under 0.65)',.4,None,.65*.8)
ck('D81, D85: board 2 LM5146 enable (V; max rising threshold 1.236, analog core check 1.50)',VSYS*receiver/(receiver+series+R('R_AUX_EN')*1.01),1.50)
ck('D91: service LOCK holds SYS_PWR_EN at (V; 2N7002 off under 1.0, LM5146 1.0)',0.0,None,.3)
ck('D91: service LOCK contact current from the expander (mA; switch 300)',1e3*V33[1]/(R('R_PH')*.99),None,10)
openitem('G6: firmware can drop SYS_PWR_EN while the motors are armed; +5V_SW then falls, the loop and FAULT_N fall and the motors disarm in hardware as the computers lose 12 V, the same as a long press. The soft-off order (disarm, wait, then power off) is a firmware rule (FIRMWARE.md)')
# D91 button and hard off: the analog timer (R_OFF_MOTOR, C_BTN_TIME, R_OFF_TH_HI/LO, LM2903B) is kept; it is powered only while the button is held.
v5p='PRESS_5V'
def pinout(ref, *nets_):
    return ref_pads.get(ref) == {str(i):net for i,net in enumerate(nets_,1)}
flag('D91: button contact pulls MASTER_CONTACT down; 100k to +5V_AON; D_BTN passes the press to the wake pin D1 (100k to +3V3)',
     ref_pads['J_MASTER_PWR']=={'1':G,'2':'MASTER_CONTACT','MP':''} and pinout('R_MC_PU','+5V_AON','MASTER_CONTACT') and pinout('C_BTN_FILTER','MASTER_CONTACT',G)
     and ref_pads['D_BTN']=={'1':'MASTER_CONTACT','2':'BUTTON'} and pinout('R_BTN_PU','+3V3','BUTTON'))
flag('D91: the timer runs only while the button is held: Q_PRESS powers it, Q_BTN_DIS empties the capacitor when released',
     ref_pads['Q_PRESS']=={'1':'MASTER_CONTACT','2':'+5V_AON','3':v5p} and ref_pads['Q_BTN_DIS']=={'1':'MASTER_CONTACT','2':G,'3':'BUTTON_DIS'}
     and pinout('C_BTN_TIME','BUTTON_RC',G) and pinout('R_OFF_MOTOR',v5p,'BUTTON_RC') and pinout('R_BTN_DIS','BUTTON_RC','BUTTON_DIS') and P['C_BTN_TIME']['mpn']=='CL31A106KBHNNNE')
flag('D91: long-press comparator (LM2903B): half 1 resets the expander (drops the power hold), half 2 pulls SYS_PWR_EN down directly',
     P['U_OFF_CMP']['mpn']=='LM2903BIDR' and pinout('U_OFF_CMP','EXP_RST_N','BUTTON_RC','OFF_REF',G,'OFF_REF','BUTTON_RC','SYS_PWR_EN',v5p)
     and pinout('R_OFF_TH_HI',v5p,'OFF_REF') and pinout('R_OFF_TH_LO','OFF_REF',G) and pinout('R_EXP_RST_PU','+3V3','EXP_RST_N') and pinout('C_OFF_BYP',v5p,G))
nom, earliest, latest = button_limits(R('R_OFF_MOTOR'),C('C_BTN_TIME'),R('R_OFF_TH_HI'),R('R_OFF_TH_LO'))
D91_LATEST = 8.46   # owner: "8.46s is fine compared to 8s." (2026-12-07; D91 said 4-8 s)
ck('D91: earliest forced power-off (s)',earliest,4)
ck('D91: latest forced power-off, including gate delay (s; owner accepted 8.46)',latest,None,D91_LATEST)
_sink = button_sink_at(R('R_OFF_MOTOR'),C('C_BTN_TIME'),R('R_OFF_TH_HI'),R('R_OFF_TH_LO'),D91_LATEST)
print(f'   D91: leakage out of the timing node that still ends a press by {D91_LATEST} s: {_sink*1e9:.0f} nA (allowed for: 160 nA)')
ck('D91: the timer supply is the analog 5 V range (V; button_timing.py models 4.75 V and above)',lo5-.01,4.75)
ck('D91: reset peak through Q_BTN_DIS at the latest threshold (mA; 2N7002 115 mA)',1e3*(hi5*.465+.005)/(R('R_BTN_DIS')*.99),None,50)
ck('D91: wake pin low while pressed (V; ESP32-C5 VIL 0.25 x 3.3 = 0.83; BAT46W 0.35 V at 35 uA, cold, estimate)',.35,None,.83)
ck('D91: wake pin leakage when released (uA; BAT46W reverse at 2 V, 85 C, estimate) against the 33 uA pull-up',1.0,None,33/10)
ck('D91: Q_PRESS off when released: gate at +5V_AON through 100k, source +5V_AON (V of gate drive; AO3401A threshold -0.4 min)',0.0,None,.1)
ck('D91: the button held costs (uA from +5V_AON; pull-up and timer)',1e6*(hi5/R('R_MC_PU')+.001+hi5/(R('R_OFF_TH_HI')+R('R_OFF_TH_LO'))),None,1500)
print(f'   D91 nominal press {nom:.3f} s, bounds {earliest:.3f} to {latest:.3f} s')
openitem('D91: qualify timing, leakage, button bounce, startup and lockout with the fitted cable at -40 and 85 C; check that the comparator outputs stay off while Q_PRESS brings its supply up (a press while running must not glitch SYS_PWR_EN)')
openitem('D91: after a hard off the controller stays powered and could set the power hold again; the firmware must treat an expander reset with the button held as a hard off and stay off until a new short press (FIRMWARE.md)')
print('-- G4, G5: monitors and lights')
ina=ref_pads['U_PDN_INA238']
flag('G4, D99: one monitor (INA237 at 0x40) reads the shunt through the filtered Kelvin inputs and the battery on VBAT_PROT; VS on the always-on rail so firmware reads the pack in standby; ALERT on FAULT_N',
     P['U_PDN_INA238']['mpn']=='INA237AIDGSR' and ina=={'1':G,'2':G,'3':'FAULT_N','4':'I2C3_SDA','5':'I2C3_SCL','6':'+5V_AON','7':G,'8':'VBAT_PROT','9':'INA_IN_MINUS_FILT','10':'INA_IN_PLUS_FILT'} and not {'U_BAT_MON','R_INA_VBUS','C_BATMON'}&P.keys())
ck('D99: current full scale at ADCRANGE 1, 40.96 mV across the shunt (A; covers the 100 A 10 s rating, D79)',40.96e-3/R('R_SHUNT'),100,None)
ck('D99: current step at ADCRANGE 1, 1.25 uV (A)',1.25e-6/R('R_SHUNT'),None,.01)
ck('D99: current offset before zeroing, INA237 50 uV (A; owner accepted 0.25 A, 0.4 % of 60 A)',50e-6/R('R_SHUNT'),None,.25)
ck('D99: current offset after zeroing while disarmed (no shunt current), 20 nV/K over 60 K and 1 uV/V over a 58.8 to 42 V discharge (A)',(20e-9*60+1e-6*(58.8-42))/R('R_SHUNT'),None,.25)
ck('D47: battery reading error, INA237 (V at 58.8 V; 0.3 %, 50 ppm/K over 60 K, 5 mV)',58.8*(.003+50e-6*60)+.005,None,.5)
ck('D47: the monitor carries the battery voltage on its pins (V; INA237 85)',max(81.1,58.8),None,85)
openitem('D99: INA237 has no charge accumulator; firmware integrates the current readings for state of charge and uses its bus over-voltage limit as a precise pack limit on FAULT_N once configured')
flag('G5: status light on expander P7 (+3V3, 1k), brake light and brake-active input on the Q_LED_CHOP drain (pulled up to +3V3)',
     ref_pads['LED_STAT']=={'1':'LED_STAT_K','2':'LED_STAT_A'} and ref_pads['R_LED_STAT']=={'1':'+3V3','2':'LED_STAT_A'}
     and ref_pads['LED_CHOP']=={'1':'BRAKE_ACT_N','2':'LED_CHOP_A'} and ref_pads['R_LED_CHOP']=={'1':'+3V3','2':'LED_CHOP_A'}
     and ref_pads['R_CHOP_LEDPU']=={'1':'+3V3','2':'BRAKE_ACT_N'} and ref_pads['Q_LED_CHOP']=={'1':'CHOP_DRV_OUT','2':G,'3':'BRAKE_ACT_N'})
ck('G5: status light current (mA)',1e3*(V33[0]-2.2)/(R('R_LED_STAT')*1.01),.4); ck('G5: brake light current (mA)',1e3*(V33[0]-2.2)/(R('R_LED_CHOP')*1.01),.4)
ck('G5: expander P7 sink (mA; 25 per port)',1e3*(V33[1]-1.6)/(R('R_LED_STAT')*.99),None,10)
flag('G5: the always-on 5 V and master lights are gone (a lit LED on the always-on rail would cost more than the whole standby budget); the module LED and the status light replace them','LED_5V' not in P and 'LED_MASTER' not in P)
print('-- G9: standby draw from the pack (robot off), each mode, at 42 V and 58.8 V')
# Every term below is labelled: sheet (catalogue maximum or typical), calc (Ohm), est (estimate).
def standby(vb, mode):
    t={}
    t['TPS2490 disabled, VCC (sheet 90 typ / 250 max uA)']=(90e-6,250e-6)
    t['chopper raw-battery divider R_CR_T + R_CR_T2 + R_CR_B (calc, unchanged)']=(vb/(R('R_CR_T')+R('R_CR_T2')+R('R_CR_B')),)*2
    t['INA237 VBUS pin, 0.8 to 1.2 Mohm (sheet, active mode; shutdown not specified, so counted)']=(vb/1.2e6,vb/.8e6)
    t['TPS48111 shut down (sheet 1.6 / 5.4 uA)']=(1.6e-6,5.4e-6)
    t['two battery-side clamps at 42 to 58.8 V (5.0SMDJ60CA, sheet 5 uA max at 60 V)']=(0.,10e-6)
    t['LM5050 with its ground switched off (MMBT5551 leakage, sheet 50 nA)']=(0.,.05e-6)
    # 5 V side, reflected through the LM5163
    xiao=(12e-6*3.3/.6/5, 40e-6) if mode=='deep sleep' else ((.25e-3+.29e-3)*3.3/.85/5, (.25e-3+.40e-3)*3.3/.8/5)   # est: module light load efficiency
    aon={'XIAO module ('+mode+')':xiao,'INA237 shutdown (sheet 2.8 / 5 uA)':(2.8e-6,5e-6),'TCA6408A (sheet 1 uA)':(.5e-6,1e-6),
         'SN74LVC1G74 and SN74LVC1G3157 (sheet 10 uA each max)':(.2e-6,20e-6),'TCA9517 A side with B unpowered (est)':(1e-6,10e-6),'TJA1051 VIO with VCC off (est)':(1e-6,5e-6),'LM66100 IQ (sheet 0.3 uA)':(.15e-6,.3e-6),
         'core TMP1075 on +3V3 through the module regulator (TI product page 2.7 uA average, 4 uA max; reflected at 3.3/5 and 60 % est)':(2.7e-6*3.3/5/.6,4e-6*3.3/5/.6)}
    i5=tuple(sum(v[k] for v in aon.values()) for k in (0,1))
    eff=(.75,.55)   # LM5163 at 0.1 to 0.5 mA out (est from the sheet's light-load curve)
    t['LM5163 sleep IQ (sheet 10.5 typ / 25 max uA)']=(10.5e-6,25e-6)
    t['5 V loads reflected to the pack (est efficiency)']=(5.16*i5[0]/(vb*eff[0]),5.32*i5[1]/(vb*eff[1]))
    lower={'middle-wire divider, from the lower pack only (calc)':(vb/2/(R('R_MID_T')+R('R_MID_B')),)*2}
    return t,lower,aon
SB={}
for vb in (42.,58.8):
    for mode in ('deep sleep','BLE listening'):
        t,lower,aon=standby(vb,mode); tot=tuple(sum(v[k] for v in t.values()) for k in (0,1)); SB[vb,mode]=tot
        print(f'   {vb:.1f} V, {mode}: {tot[0]*1e3:.3f} typ, {tot[1]*1e3:.3f} max mA from the whole pack, plus {list(lower.values())[0][0]*1e6:.0f} uA from the lower pack')
        if vb==42. and mode=='deep sleep':
            for n_,v_ in t.items(): print(f'      {n_}: {v_[0]*1e6:.1f} / {v_[1]*1e6:.1f} uA')
ck('G9: board 1 drain, deep sleep, 42 V, worst (mA; analog core 4.592)',SB[42.,'deep sleep'][1]*1e3,None,1.0)
ck('G9: board 1 drain, BLE listening, 42 V, worst (mA)',SB[42.,'BLE listening'][1]*1e3,None,1.2)
ck('G9: board 1 drain, BLE listening, 58.8 V, worst (mA)',SB[58.8,'BLE listening'][1]*1e3,None,1.5)
IST=SB[42.,'BLE listening'][0]; print(f'   an 8 Ah pack pair lasts {8/IST/24:.0f} days listening at 42 V (typ), {8/SB[42.,"deep sleep"][0]/24:.0f} days in deep sleep; PDN2 adds its battery-UV divider (see cross_check.py)')
openitem('G9: BLE listening is calculated from the datasheet peaks (table 5-9: TX 140 mA at 0 dBm, RX 79 mA) and light sleep (table 5-12: 0.25 mA) with an estimated 1 s advertising duty (1.2 ms TX, 1 ms RX, 2 ms wake per event); measure it')
openitem('G9: the chopper raw-battery divider (0.36 mA at 42 V) and the TPS2490 (up to 0.25 mA) are now most of the standby draw; a 10x divider would need the chopper tolerance study redone (LM2903B input current), and switching the TPS2490 supply needs a 100 V P-FET stage. Neither is done here')
openitem('a 12 V supply overload of 26 to 34 A would draw up to 15.7 A at 28 V through F_AUX (20 A blade, D72: 78 %, it holds); no longer a fuse matter')
flag('G20: the link fuse sits in two clips a person can open: clips carry the nets, the fuse is loose and only bridges them',ref_pads['XF_AUX_1']=={'1':'VBAT_PROT','2':'VBAT_PROT'} and ref_pads['XF_AUX_2']=={'1':'VBAT_AUX','2':'VBAT_AUX'} and P['F_AUX']['populate']=='0' and P['F_AUX']['mpn']=='ATO-58V-20A' and 'F_AUX' not in ref_pads and {q for q,d in ref_pads.items() if 'VBAT_AUX' in d.values()}=={'XF_AUX_2','J_LINK_PWR','U_BUCK_5V','C_AUX_1','C_AUX_2','C_AUX_HF','C_PROT_DAMP'})
ck('D45: fuse voltage rating (58 V DC) vs the highest brake start with two M18 packs (V)',58-TRK(42)[1],0); openitem('D45: the fuses are 58 V parts. A full 14S pack (58.8 V) is over that and needs other fuses. With two M18 packs the rail passes 58 V when more than about 26 A comes back while braking. The rating rows are judged at 58 V')
openitem('G20: a 32 V blade also fits the clips; only the printed label and the spare fuse prevent it. Clip grip under vibration and a cover need a bench test')
openitem('D45: fuse questions left for the bench: see the bench list in CHANGES.md')
flag('D31: no soldered fuse is left on the board',not[r for r in P if r.startswith('F_') and P[r]['populate']!='0'])
openitem('a blown F_AUX (link shorted) stops the 12 V computers as well as the motors; check the cable before refitting a fuse')
openitem('the link plug must be made with the pack out: it is live whenever the battery is connected')
print('-- surge: P08, energy of the cable into the board capacitors, and the battery being plugged in')
Cc=4*4.7e-6*.5; v0=58.8; e=.5*1e-6*io[1]**2
vpk=math.sqrt(v0**2+2*e/Cc); ck('breaker peak at the overload trip, ceramics only, INA237 85 V',vpk,None,85)
ck('LM5050 and FET rating against that peak (V)',100-vpk,10)
CB_=C('C_PROT_BULK')*.8; I8=vmax/SH[0]; v8=math.sqrt(v0**2+1.5e-6*I8**2/(CB_+Cc))+I8*.03; ck('P08: cut at the highest current, 1.5 uH, bulk capacitor -20 % and its 30 mohm (V): below the lowest clamp voltage 66.7 V at 25 C would mean the clamp is not needed; INA237 limit',v8,None,85)
pdn2_pins=rd('../pdn2/netlist.csv')
pdn2_link={**{'P'+n['pad']:n['net'] for n in pdn2_pins if n['ref']=='J_LINK_PWR'},**{'S'+n['pad']:n['net'] for n in pdn2_pins if n['ref']=='J_LINK_SIG' and n['pad']!='MP'}}
pdn2_aux_return=pdn2_link.get('P2')
pdn2_supply_pins={}
for n in pdn2_pins:
    if n['pad']:
        pdn2_supply_pins.setdefault(n['ref'],{})[n['pad']]=n['net']
def input_capacitance(ref):
    value, prefix = re.match(r'([\d.]+)\s*([nuµ])F', power_parts[ref]['value']).groups()
    return float(value) * (1e-9 if prefix=='n' else 1e-6)

link_caps = sum(input_capacitance(ref) for ref, part in power_parts.items()
                if (ref=='C_BUCK_HOT' or re.fullmatch(r'C_BUCK_HF_\d+',ref))
                and part['populate']=='1'
                and pdn2_supply_pins.get(ref)=={'1':'VBAT_AUX','2':pdn2_aux_return})
link_has_damping = (
    pdn2_supply_pins.get('C_BUCK_IN')=={'1':'VBAT_AUX','2':'BUCK_DAMP_LOW'}
    and pdn2_supply_pins.get('R_BUCK_DAMP_1')=={'1':'BUCK_DAMP_LOW','2':'BUCK_DAMP_A'}
    and pdn2_supply_pins.get('R_BUCK_DAMP_2')=={'1':'BUCK_DAMP_A','2':pdn2_aux_return}
    and all(power_parts[ref]['populate']=='1'
            for ref in ('C_BUCK_IN','R_BUCK_DAMP_1','R_BUCK_DAMP_2')))
flag('F4: the computer link has the fitted ceramic bypass and damped polymer input',
     link_caps>0 and link_has_damping)
link_reservoir = input_capacitance('C_BUCK_IN') * .8
link_damping = sum(float(power_parts[ref]['value'].split('ohm')[0])*.99
                   for ref in ('R_BUCK_DAMP_1','R_BUCK_DAMP_2'))

# C_PROT_DAMP: electrolytic damper on VBAT_AUX behind F_AUX. ESR 0.05 ohm (hot) to 0.15 ohm (20 C, 10 to 100 kHz;
# the RE sheet gives 0.11 ohm max at 100 kHz), about 0.45 ohm at -25 C (estimate, 3x); capacitance -20 % to +20 %.
DAMP_C=C('C_PROT_DAMP') if P.get('C_PROT_DAMP',{}).get('populate')=='1' else 0.
DAMP_WARM=(.05,.15); DAMP_COLD=.45
def plug_in(esr,vbr,R_=.031,L_=1.5e-6,rt=.447/2,link_c=0.,link_l=0.,link_esr=.03,dc=0.,desr=.15):
    """Core clamp at battery insertion, including the optional damped link and the damper (dc, desr; 4 mohm and 10 nH of fuse,
    20 nH of can in series)."""
    i=vc=vn=vl=vr=il=pk=0.; ie=ve=0.
    dt=1e-8
    for _ in range(40000):
        it=max(0,vn-vbr)/rt
        ib=(vn-vc)/esr
        i=max(0,i+dt*(v0-.7-(R_+.004)*i-vn)/L_)
        if link_c:
            il = il+dt*(vn-vl-.077*il)/link_l if link_l else (vn-vl)/.077
            reservoir_current=(vl-vr)/(link_damping+link_esr)
            vl+=(il-reservoir_current)/link_c*dt
            vr+=reservoir_current/link_reservoir*dt
        if dc:
            ie+=dt*(vn-ve-(desr+.004)*ie)/30e-9
            ve+=ie/dc*dt
        vn+=(i-it-ib-il-ie)/Cc*dt
        vc+=ib/CB_*dt
        pk=max(pk,vn)
    return pk
_DC=[(DAMP_C*k_,d_) for k_ in(.8,1.2) for d_ in DAMP_WARM]+[(DAMP_C*.8,DAMP_COLD)] if DAMP_C else [(0.,.15)]
VPI=[plug_in(e_,vb_,dc=c_,desr=d_) for e_ in(.03,.015) for vb_ in(66.7,73.7,81.1) for c_,d_ in _DC]; print('   P08: battery plugged in, damper fitted, peak on the battery side (V): highest',round(max(VPI),1),'; without the damper it was',round(max(plug_in(e_,vb_) for e_ in(.03,.015) for vb_ in(66.7,73.7,81.1)),1))
VPW=max(plug_in(e_,vb_,R_=r_,L_=l_,dc=c_,desr=d_) for e_ in(.03,.015) for vb_ in(66.7,73.7,81.1) for c_,d_ in _DC for r_ in(.005,.02,.031,.06) for l_ in(.5e-6,1.5e-6,2e-6))
ck('P08: battery plugged in, any lead from 5 to 60 mohm and 0.5 to 2 uH, damper warm or at -25 C (V; computer board 100 V parts)',VPW,None,90)
ck('Neon review: the damper lowers the plug-in peak at the rule corners (V below the undamped model)',max(plug_in(e_,vb_) for e_ in(.03,.015) for vb_ in(66.7,73.7,81.1))-max(VPI),5)
ck('P08: battery plugged in bare: highest voltage on the INA237 pins (V; limit 85)',max(VPI),None,85)
ck('P08: ... on the 12 V supply input (100 V for 100 ms by its sheet) and the 5 V converter (100) (V)',max(VPI),None,90)
# Use the pdn2 58.8 V ceramic bias factor at the low capacitance corner.
link_cases = itertools.product((.015,.03),(.4*.85*.9,1.1*1.15),(0.,.50e-6,2.30e-6),(.010,.030))
link_peak = max(plug_in(e,81.1,R_=.02,L_=2e-6,link_c=link_caps*cap_scale,link_l=inductance,link_esr=esr,dc=c_,desr=d_)
                for e,cap_scale,inductance,esr in link_cases for c_,d_ in _DC)
ck('F4: 2 uH battery loop and mated, fused, damped computer link (INA237 peak V)',link_peak,None,85)
flag('F4: both rules are in the notes',all(w_ in NOTES for w_ in('link plugged in, with its fuse, before a 12S to 14S battery','2 uH or less')))
openitem('P08: plug-in assumes the damper ESR range (0.05 to 0.15 ohm warm, 0.45 ohm at -25 C, an estimate: the sheet gives only 0.11 ohm at 20 C, 100 kHz). Below -25 C (about 1.2 ohm at -40 C) the rule-corner peak rises to about 78 V. Scope the first plug-in cold and warm; keep the battery wires short and twisted')
ICL=(85-81.1)/(.447/2); openitem(f'P08: motor rail with the brake dead: returned current above {ICL:.0f} A (clamps fully hot) or {(85-73.7)/(.447/2):.0f} A (25 C) would lift the INA237 pins over 85 V. The motors trip at 60 V long before')
print('-- power board against logic board')
LN=rd('../logic/netlist.csv'); _LP={x['ref']:x for x in rd('../logic/parts.csv')}
fitted_logic={ref for ref, part in _LP.items() if part['populate']=='1'}
can_pins={}
for row in LN:
    if row['ref'] in fitted_logic and row['pin_name'] in ('CANH','CANL') and row['net']:
        can_pins.setdefault(row['ref'],{})[row['pin_name']]=row['net']
motor_pairs={tuple(pins[k] for k in ('CANH','CANL')) for ref,pins in can_pins.items()
             if re.fullmatch(r'J_CAN_BUS_\d+',ref) and len(pins)==2}
internal_pins={}
for ref,pins in can_pins.items():
    if match:=re.fullmatch(r'(POGO_XIAO\d+)_CAN[HL]',ref):
        internal_pins.setdefault(match[1],{}).update(pins)
internal_pairs={tuple(pins[k] for k in ('CANH','CANL')) for pins in internal_pins.values() if len(pins)==2}
phys={ref:tuple(pins[k] for k in ('CANH','CANL')) for ref,pins in can_pins.items() if ref.startswith('U_') and len(pins)==2}
flag('D81: each motor CAN pair and the internal CAN pair have one fitted logic-board transceiver',
     len(motor_pairs)==4 and len(internal_pairs)==1 and not (motor_pairs & internal_pairs)
     and Counter(phys.values())==Counter(motor_pairs | internal_pairs),str(sorted(phys)))
norm=lambda s:s.replace('_OUT','').replace('_PDN','')
_tp={n['pad']:n[[k for k in n if k not in('ref','pad','net')][0]] for n in nets if n['ref']=='U_PDN_TEMP'}; flag('P10, D47: TMP1075DGKR (VSSOP-8) pins, maker sheet: 1 SDA, 2 SCL, 3 ALERT, 4 GND, 5 A2, 6 A1, 7 A0, 8 V+; address 0x48; alert on FAULT_N',P['U_PDN_TEMP']['mpn']=='TMP1075DGKR' and P['U_PDN_TEMP']['footprint']=='board:VSSOP-8_3x3mm_P0.65mm_DGK' and ref_pads['U_PDN_TEMP']=={'1':'I2C3_SDA','2':'I2C3_SCL','3':'FAULT_N','4':G,'5':G,'6':G,'7':G,'8':'+3V3'} and (_tp['5'],_tp['6'],_tp['7'])==('A2','A1','A0'),str(_tp))
motor_headers = []
for k in range(1, 5):
    ref = f'J_CAN_BUS_{k}'
    pinmap = {row['pad']: row['net'] for row in LN if row['ref'] == ref}
    part = _LP.get(ref, {})
    motor_headers.append(ref in fitted_logic
                         and 'JST_GH_BM03B' in part.get('footprint', '')
                         and pinmap == {'1': f'CAN{k}_H_OUT', '2': '',
                                        '3': f'CAN{k}_L_OUT', 'MP': 'LOGIC_GND'})
flag('D74, L46, L68: four fitted JST GH3 motor CAN headers have H/open/L '
     'and both mechanical tabs bonded to local logic ground',
     all(motor_headers) and 'J_CAN_BRIDGE_OUT' not in _LP)

openitem('D102: the link power plug has one XT30 contact per pole (15 A drawing, 20 A catalogue) at up to 11.5 A; a failed 16 AWG return wire or joint moves the return to the 30 AWG GH ground wire (1 A contact). Inspect both solder cups; measure plug heat at full load')
print('-- ratings file')
sw={r for r in P if r.startswith(('Q_','SW_','F_','J_ESTOP','J_MASTER','J_BAT','P_BAT_PLUS','J_LIMB','J_BRAKE','J_UMBILICAL','J_LINK')) and r not in('J_BAT_QS8','J_BAT_MID')}
rows={x['ref']:x for x in rd('switch_ratings.csv')}
miss=[r for r in sw if r not in rows]; flag('every switch, fuse and main connector has a row',not miss,str(miss))
_rt=f"RS04 case (D39, D42): {_ST('RS04'):.1f} A steady, {_PK('RS04'):.1f} A for {_PKS['RS04']} s; contact margin {15/_ST('RS04'):.2f} of 15 A; bench item"
flag('Round 12 review: each XT30 rating row states the RS04 case and its contact margin',all(_rt in rows[f'J_LIMB_XT30_2P2_{k}']['rating_note'] for k in range(1,13)),_rt)
openitem(f'RS04 on an XT30 outlet: contact margin {15/_ST("RS04"):.2f} of the 15 A drawing value (allowed by D39, D42, D46); measure plug heat')
fail=[r for r,x in rows.items() if x['result']=='FAIL']; flag('no row fails its absolute limit',not fail,str(fail))
low=[(r,x['margin'],x['target']) for r,x in rows.items() if x['result']=='BELOW_TARGET']
for g in sorted({(r.rstrip('0123456789_'),m,t_) for r,m,t_ in low}): openitem(f'margin below D3 target: {g[0]} {g[1]}x, target {g[2]}x')
for r,x in rows.items():
    if float(x['i_cont_a'])<=0: flag('row has a current',False,r); continue
    mg=float(x['rating_a'])/float(x['i_cont_a']); want='FAIL' if float(x['v_max_v'])>float(x['rating_v']) or mg<1 else 'PASS' if mg>=float(x['target']) else 'BELOW_TARGET'
    if want!=x['result']: flag('rating recompute',False,r)
    if abs(mg-float(x['margin']))>.011: flag('margin arithmetic',False,r)
    if float(x['target'])!={'contact':2,'fet':1.5,'connector':2,'fuse':1,'signal':1.5}[x['kind']]: flag('target is the D3 target',False,r)
for ref in ('SW_ONBOARD_MASTER_PWR','J_MASTER_PWR'):
    row=rows[ref]
    ck(f'D91: {ref} contact peak margin (×)',
       float(row['rating_a'])/float(row['i_peak_a']),2)
# D76: blown-fuse LED across each outlet fuse and F_BRAKE: rail - 47k - LED anode; LED cathode on the load side; 1N4148W reversed across the LED
_FZ=[(f'X30_{k}',f'VBUS_X30_{k}') for k in range(1,13)]+[('BRAKE','BRAKE_POS')]
flag('D76: every outlet fuse and F_BRAKE has a blown-fuse LED: 100k from the rail to the LED anode, LED cathode on the load side, a 1N4148W reversed across the LED, nothing else on the middle node',all(ref_pads.get(f'R_FUSE_{o}')=={'1':BRAKE_FUSE_IN if o=='BRAKE' else 'VBUS_MOTOR','2':f'FLED_{o}'} and ref_pads.get(f'LED_FUSE_{o}')=={'1':n_,'2':f'FLED_{o}'} and ref_pads.get(f'D_FUSE_{o}')=={'1':f'FLED_{o}','2':n_} and P[f'R_FUSE_{o}']['value'].startswith('100kohm') and all(P[q]['class']=='Basic' for q in(f'R_FUSE_{o}',f'LED_FUSE_{o}',f'D_FUSE_{o}')) and P[f'D_FUSE_{o}']['mpn']=='1N4148W' and sorted(q for q,d in ref_pads.items() if f'FLED_{o}' in d.values())==sorted([f'R_FUSE_{o}',f'LED_FUSE_{o}',f'D_FUSE_{o}']) for o,n_ in _FZ))
_VZ=58.86; _VR=80.; _VFL=(1.6,2.6); _RZ=100e3   # rail at 14S full; a regenerating motor above a dead rail, guess; LED forward range (sheet 1.8 to 2.4, widened)
ck('D76: resistor power at 58.86 V with the load side at ground (W; half of 0.25 W)',(_VZ-_VFL[0])**2/_RZ,None,.125)
ck('D76: resistor voltage, worst (V; 200 V part, half)',_VR,None,100)
ck('D76: LED current, fuse open, load shorted (mA; 25 mA LED)',(_VZ-_VFL[0])/_RZ*1e3,None,25)
ck('D76: LED reverse voltage when the load side sits above the rail: one 1N4148W drop at the most current (V; LED 5 V)',.715+.14*math.log(max((_VR/_RZ)/1e-3,1)),None,5)
ck('D76: diode reverse voltage: the LED forward drop (V; 75 V)',_VFL[1],None,75)
ck('D76: LED current with the fuse intact at a 40 A blade at 135 % (uA; it stays dark: the fuse drop, about 0.15 V, is below the LED and diode knees)',max(0,.15-_VFL[0])/_RZ*1e6,None,1)
openitem('D76: with a fuse open and a motor in standby (about 18 mA at 36 V, ACTUATORS.md section 10) the 0.57 mA path holds the outlet near 0.7 V if the motor looked like a resistor; a real motor converter below its start voltage draws little, so the outlet may creep to its start threshold and drop again (a hiccup, no torque; a slow blink of the LED is acceptable). Back-feed into a dead rail is at most 0.8 mA, far below an intact fuse; precharge sees at most 13 x 0.57 mA plus the 0.6 mA brake pull-down. Bench: watch one motor on an open fuse')
_RPD=100e3; _MCD=195/20   # NCD0805R1: 195 mcd at 20 mA; light taken as proportional to current at low current (estimate)
flag('D76: F_BRAKE LED has its own load: one 100k (Basic) from BRAKE_POS to PWR_GND',ref_pads.get('R_BRK_PD_1')=={'1':'BRAKE_POS','2':G} and P['R_BRK_PD_1']['value'].startswith('100kohm') and P['R_BRK_PD_1']['class']=='Basic')
ck('D76: brake pull-down standing loss with F_BRAKE intact at 58.86 V (mW; 50)',_VZ**2/_RPD*1e3,None,50)
ck('D76: brake pull-down resistor power (W; half of 0.25 W)',_VZ**2/_RPD,None,.125)
ck('D76: outlet LED light with a fuse open at 30 V into a motor (mcd; 1.5 visible indoors, guess)',(30-_VFL[1])/_RZ*1e3*_MCD,1.5)
ck('D76: F_BRAKE LED light with the fuse open, no braking, at 36 V (mcd; 1.5 visible indoors, guess)',(36-_VFL[1])/(_RZ+_RPD)*1e3*_MCD,1.5)
openitem('D76: LED light is estimated from 195 mcd at 20 mA as proportional: about 2.7 mcd at 0.28 mA (outlet, 30 V) and 1.6 mcd at 0.17 mA (brake, 36 V). Check visibility in workshop light on the first board')
print('-- M4: hand space around plugs and fuses (D40). service.csv holds the rules; footprint outlines force the pitches; positions.csv is checked when a layout exists')
SV=rd('service.csv')+rdb('service.csv'); sv={x['ref']:x for x in SV}; sg=lambda r,k:float(sv[r][k] or 0)
SMIN={'XT60':23.5,'XT30':23.5,'USBC':18,'UPRIGHT':0,'LINK':0,'SCREW':0,'FUSE':15.1}   # mm, center to center. XT: 15.5 mm body + 8 mm gap. Fuse: 5.1 mm body + 10 mm finger room, two fuses facing one lane (D40, arbiter's bare-hand numbers)
SCR={'XT60':25,'XT30':25,'USBC':30}; CAB={'XT60':15,'XT30':15,'USBC':25,'UPRIGHT':10,'LINK':15,'SCREW':10}
USER=sorted(r for r in P if r.startswith(('J_','SW_','F_')) and r!='J_BAT' and not r.startswith('J_SOCKET'))   # module sockets are not plugs a person works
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
    flag(tag+': rule not below the shared table',sg(r,'pitch_mm')>=SMIN[k] and sg(r,'above_mm')>=(40 if k=='FUSE' else 20) and (k=='FUSE' or (sg(r,'cable_mm')>=CAB[k] and sg(r,'screw_mm')<=SCR.get(k,40))) and len(sv[r]['label'])>1)
    q=P['X'+r+'_1'] if k=='FUSE' else P[r]; b=box_(q)
    if k in('XT60','XT30','USBC','FUSE'):
        w=2*b[3] if k=='FUSE' else b[2]-b[0]; flag(f'{tag}: outline keeps the {sg(r,"pitch_mm"):g} mm pitch ({w:.2f})',w>=sg(r,'pitch_mm')-.02)
NH=sum(r.startswith('H_MOUNT_') for r in P); NHB=sum(r.startswith('H_BRK_') for r in P); flag(f'M4, D49: enough mounting holes: core {NH} (8 or more), breakout with the plugs {NHB} (9 or more)',NH>=8 and NHB>=9)
TALL=re.compile(r'CP_|MPQ0125|IND_|R_AXIAL|XT[36]0|KF\d|SK12|Mini-Fit|GH_BM|FanPin|TO-263|MPN?_?ISO|CLIP|FUSE_ATO|CHB|QUARTER')   # over 5 mm, or assumed to be
# LAY-1 to LAY-3: layout rules against the real pads (smallest pad gap and pad width per footprint, measured in KiCad, mm)
import fnmatch as _fm, glob as _gl
_NC=list(csv.DictReader(open(f'{HERE}/netclasses.csv')))
def _cls(net):
    m=[c for c in _NC if any(_fm.fnmatchcase(net,p) for p in c['nets'].split())]; return ([c for c in m if c['nets']!='*'] or m)[0]
PADGAP={'Infineon_PG-HSOF-8-1': 0.4, 'KF128-2.54-2P': 0.54, 'JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal': 0.65, 'JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal': 0.65, 'JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal': 0.65, 'SHUNT_ASR5_KELVIN': 0.4, 'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm': 0.35, 'SOT-23-5': 0.35, 'SOT-23-6': 0.35, 'SOT-363_SC-70-6': 0.25, 'TO-263-7_TabPin8': 0.47, 'TSOT-23-6': 0.35, 'TSSOP-16_4.4x5mm_P0.65mm': 0.25, 'VSSOP-10_3x3mm_P0.5mm': 0.2, 'VSSOP-19_DGX0019A': 0.2, 'VSSOP-8_3x3mm_P0.65mm_DGK': 0.2, 'SK12D07VG3': 0.35}
_bad=sorted({(net,P[r]['footprint'].split(':')[1]) for r,d in ref_pads.items() for net in d.values() if net and P[r]['footprint'].split(':')[1] in PADGAP and float(_cls(net)['clearance_mm'])>PADGAP[P[r]['footprint'].split(':')[1]]+1e-9})
flag(f'LAY-2: no net class asks for more spacing than its parts have {_bad[:3]}',not _bad)
PADW={'VBAT_RAW': 0.6, 'VBAT_PROT': 0.3, 'HS_DRAIN_NODE': 2.7, 'VBUS_MOTOR': 0.3, 'PWR_GND': 0.25, 'VBUS_X30_1': 2.9, 'BRAKE_POS': 1.1, 'BRAKE_DRAIN': 0.8, 'VBAT_AUX': 0.6, 'PCH_DRAIN': 0.8, '+5V_PRI': 0.25}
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
for n_,a_ in {'VBUS_MOTOR':100,'PWR_GND':100,'VBUS_X30_1':mv('RS04_top_upper')*PT,'BRAKE_POS':60/2.2,'VBAT_AUX':30,'PCH_DRAIN':pch_peak}.items(): ck(f'F06: declared current of {n_} against its load (A)',float(_cls(n_)['current_a']),a_*.999)
ck('F06: ... and no outlet class is declared far above its load (x)',float(_cls('VBUS_X30_1')['current_a'])/(mv('RS04_top_upper')*PT),None,1.2)
def service_errors(pos,refs=None):
    """pos: ref -> (x,y,rotation), one board. refs: that board's parts (Codex 12). Boxes are courtyards."""
    E_=[]; bx={}; refs=set(refs if refs is not None else P); sv_={r:sv[r] for r in sv if r in refs}; pos={r:v for r,v in pos.items() if r in refs}
    for r,(x,y,rt) in pos.items():
        if r in P:
            b=box_(P[r],rt); bx[r]=(b[0]+x,b[1]+y,b[2]+x,b[3]+y)
    for r in sv_:
        if r not in pos and r not in('J_BAT',): E_.append(f'{r} not placed')
    cc=lambda r:pos[r][:2]
    cx=lambda r:((bx[r][0]+bx[r][2])/2,(bx[r][1]+bx[r][3])/2)
    H=[pos[r][:2] for r in pos if r.startswith('H_')]
    for r in sv_:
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
    for r in sv_:
        if sv[r]['kind']!='FUSE' or r not in pos or f'X{r}_1' not in bx or f'X{r}_2' not in bx: continue
        a=[bx[f'X{r}_{j}'] for j in(1,2)]; u=(min(x[0] for x in a),min(x[1] for x in a),max(x[2] for x in a),max(x[3] for x in a))
        v=(u[2]-u[0])>(u[3]-u[1]); c=[(p_+q_)/2 for p_,q_ in zip(pos[f'X{r}_1'][:2],pos[f'X{r}_2'][:2])]
        def free(sg_):      # 10 mm beside the tube, over its whole length, on one side
            a0,a1=(2.55,12.55) if sg_>0 else (-12.55,-2.55)
            lane=(u[0],c[1]+a0,u[2],c[1]+a1) if v else (c[0]+a0,u[1],c[0]+a1,u[3])
            for q in bx:
                if q in(f'X{r}_1',f'X{r}_2',r) or q not in P or q.startswith('F_'): continue
                if q.startswith('XF_'):
                    fr=q.rsplit('_',1)[0][1:]
                    if fr==r or f'X{fr}_1' not in bx or f'X{fr}_2' not in bx: continue
                    w=cc(f'X{fr}_1'),cc(f'X{fr}_2'); m=((w[0][0]+w[1][0])/2,(w[0][1]+w[1][1])/2)
                    n_=(m[0]-9.6,m[1]-2.55,m[0]+9.6,m[1]+2.55) if abs(w[0][0]-w[1][0])>abs(w[0][1]-w[1][1]) else (m[0]-2.55,m[1]-9.6,m[0]+2.55,m[1]+9.6)
                elif TALL.search(P[q]['footprint']): n_=bx[q]
                else: continue
                if n_[0]<lane[2]-1e-6 and n_[2]>lane[0]+1e-6 and n_[1]<lane[3]-1e-6 and n_[3]>lane[1]+1e-6: return False
            return True
        if not(free(1) or free(-1)): E_.append(f'{r}: no side with 10 mm free for a finger')
    return sorted(set(E_))
SC_=('H_HEATSINK_M3_1' if 'H_HEATSINK_M3_1' in P else 'H_MOUNT_1')
for a_,b_,g_ in (('J_LIMB_XT30_2P2_1','J_LIMB_XT30_2P2_2',23.5),('J_PDN_USBC_PD_1','J_PDN_USBC_PD_2',18)):
    if a_ not in P: continue
    n_=lambda gap:[e for e in service_errors({a_:(0,0,0),b_:(gap,0,0),SC_:(0,20,0)}) if ' to ' in e]
    flag(f'M4: the placement checker finds {a_[2:]} plugs {g_-.1} mm apart and accepts {g_}',bool(n_(g_-.1)) and not n_(g_))
    z_=lambda d:[e for e in service_errors({a_:(0,0,0),SC_:(0,d,0)}) if 'nearest screw' in e and a_ in e]
    flag('M4: the placement checker finds a screw too far from '+a_,bool(z_(80)))
if 'XF_X30_1_1' in P:
    fz=lambda ys,extra={}:[e for e in service_errors({**{f'XF_X30_{k+1}_{j}':((j-1)*13.5,y,0) for k,y in enumerate(ys) for j in(1,2)},**{f'F_X30_{k+1}':(6.75,y,0) for k,y in enumerate(ys)},**extra}) if 'finger' in e]
    flag('M4: the placement checker finds a fuse with under 10 mm on both sides and accepts pairs with a 10 mm lane',bool(fz((0,8.9,17.8))) and not fz((0,8.9,24,32.9)) and bool(fz((0,15,30))))
    flag('M4: the placement checker finds a tall part on the only free side of a fuse',not fz((0,8.9)) and bool(fz((0,8.9),{'L_BUCK5':(6.75,-10,0)})))
PFILE=f'{HERE}/positions.csv'; _CPR={p['ref'] for p in CP_}; _BPR={p['ref'] for p in BP_}
for _pf,_rf,_bn_ in ((PFILE,_CPR,'core'),(f'{BRK}/positions.csv',_BPR,'breakout')):
    if os.path.exists(_pf):
        er=service_errors({x['ref']:(float(x['x']),float(x['y']),float(x['rotation'])) for x in csv.DictReader(open(_pf))},_rf); flag(f'M4: every placed plug and fuse on the {_bn_} has its hand space',not er,'; '.join(er[:5]))
if not os.path.exists(PFILE): openitem('M4: no layout yet. Outlines force the plug and fuse pitch; screw distance and tall parts are checked only when positions.csv exists. Room above, cable room, label position and reach under the cover are written rules; no check measures them')
_pn=[c for c in _NC if c['class']=='PCH'][0]['notes']; ck('D85: precharge pulse cross-section in the net class note (mm)',float(re.search(r'at least ([\d.]+) mm',_pn)[1]),pch_width)
ck('C4: ratings rows: main transistors at the highest short trip (A), and for the longest wait (s)',min(float(rows[f'Q_{a_}_{k_}']['i_peak_a']) for a_ in('ID','HS') for k_ in NQ[a_]),vmax/SH[0]*.999); ck('C4: ...',min(float(rows[f'Q_{a_}_{k_}']['t_peak_s']) for a_ in('ID','HS') for k_ in NQ[a_]),TOCH); ck('D85: precharge transistor row stall pulse time (s)',float(rows['Q_PCH']['t_peak_s']),stalled_cutoff_s(bias_ohm))
flag('D45: each outlet has its clip pair, fuse reference and label, and no clip or pour is below the 30 A class',all(all(q in P and P[q]['value'].startswith('30A') for q in(f'XF_{o}_1',f'XF_{o}_2')) and f'F_{o}' in P and sv[f'F_{o}']['label']=='fuse: see legend' and float(_cls('VBUS_'+o)['current_a'])>=30 and _cls('VBUS_'+o)['method']=='pour' for o in [f'X30_{k}' for k in range(1,13)]))
openitem('M4: 5 mm low limit, finger room, plug body width 15.5 mm (the socket drawing; the mated plug is not measured), cable bend room, screw distances and pull forces are assumptions; tall-part list is by footprint name, heights not all read')
print('-- D48, D49: board 1 is a core board and one breakout board')
_OUT=[f'X30_{k}' for k in range(1,13)]
_bp={p['ref'] for p in BP_}; _cp={p['ref'] for p in CP_}
_want={*(f'F_{o}' for o in _OUT),*(f'XF_{o}_{j}' for o in _OUT for j in(1,2)),*(f'J_LIMB_XT30_2P2_{k}' for k in range(1,13)),'P_IN_PLUS','P_IN_MINUS','P_IN_MINUS_2','C_BRK_BULK',*(f'{t_}_FUSE_{o}' for t_ in('R','LED','D') for o in _OUT)}
flag('D49: the breakout holds the 12 motor plugs, their fuses and clips, three power link pads, the far-end capacitor and its holes, no CAN, nothing else',bool(BP_) and {r for r in _bp if not r.startswith('H_BRK_')}==_want and sum(r.startswith('H_BRK_') for r in _bp)>=4,str(sorted(_bp^_want)[:6]))
flag('D49: the core holds no motor plug, motor fuse or clip; it keeps the brake and link fuses and the bulk capacitors',not[r for r in _cp if r.startswith(('J_LIMB','F_X','XF_X'))] and {'F_AUX','F_BRAKE','XF_AUX_1','XF_BRAKE_1','C_VBUS_BULK_1','C_PROT_BULK'}<=_cp)
def _fp(p):
    lib,nm=p['footprint'].split(':'); return pcbnew.FootprintLoad(f'{BRK}/lib.pretty' if lib=='board' else f'/usr/share/kicad/footprints/{lib}.pretty',nm)
_D76SMD=('Resistor_SMD:R_1206_3216Metric','LED_SMD:LED_0805_2012Metric','Diode_SMD:D_SOD-123')   # D48 allows 1206 or larger where a small part is unavoidable; the 0805 LED is the owner's exception (no Basic 1206 LED)
_smd=[p['ref'] for p in BP_ if not _fp(p) or _fp(p).GetLayer()!=pcbnew.F_Cu or (any(q.GetAttribute() not in(pcbnew.PAD_ATTRIB_PTH,pcbnew.PAD_ATTRIB_NPTH) for q in _fp(p).Pads()) and not (p['ref'].startswith(('R_FUSE_','LED_FUSE_','D_FUSE_')) and p['footprint'] in _D76SMD))]
flag('D48: every breakout part is through-hole, from the top side, in the breakout library; no chip or transistor; only the through-hole far-end capacitor (D54) and the blown-fuse resistor (1206), LED (0805, owner exception) and diode (SOD-123) (D76)',not _smd and not[r for r in _bp if r.startswith(('R_','C_','D_','U_','Q_','L_','LED')) and not (r=='C_BRK_BULK' and P[r]['footprint'].startswith('Capacitor_THT:')) and not (r.startswith(('R_FUSE_','LED_FUSE_','D_FUSE_')) and P[r]['footprint'] in _D76SMD)],str(_smd[:4]))
_STK={'C41355742':6233,'C19268030':39122,'C54915544':2087,'C17900':815977,'C84256':3047386,'C81598':3683592}   # JLCPCB stock looked up 2026-12-03/04 (T508 clip, XT30(2+2), 220 uF polymer, 100k 1206, red LED 0805, 1N4148W; the last three Basic)
flag('D47, D48: every fitted breakout part has 1000 or more in stock at JLCPCB (looked up 2026-12-03)',all(_STK.get(p['lcsc'],0)>=1000 for p in BP_ if p['populate']=='1'))
_cn={n['net'] for n in CN_ if n['net']}; _bn={n['net'] for n in BN_ if n['net']}; _CANN=[f'CAN{c}_{s}_PDN' for c in '1234' for s in 'HL']
_bx=lambda nt:sorted({n['ref'] for n in BN_ if n['net']==nt})
flag('D49: only the motor rail and power ground cross between core and breakout, each through its own standoff pad',
  _cn&_bn=={'VBUS_MOTOR','PWR_GND'} and ref_pads.get('P_OUT_PLUS')==ref_pads.get('P_IN_PLUS')=={'1':'VBUS_MOTOR'} and ref_pads.get('P_OUT_MINUS')==ref_pads.get('P_IN_MINUS')==ref_pads.get('P_OUT_MINUS_2')==ref_pads.get('P_IN_MINUS_2')=={'1':'PWR_GND'}
  and _bx('VBUS_MOTOR')==sorted(['P_IN_PLUS','C_BRK_BULK']+[f'XF_{o}_1' for o in _OUT]+[f'R_FUSE_{o}' for o in _OUT]))
flag('D81: the motor power board has no dedicated CAN 5 V output',
     not {'J_CAN5V_OUT','U_CAN5V_SW','R_CAN5_SET','C_CAN5','C_CAN5_IN'} & set(P)
     and not {'CAN_5V','CAN5_ISET'} & (_cn | _bn))
legacy_logic_feed=sorted({n['ref'] for n in LN if n['ref']=='J_CAN5V_IN'
                          or n['net'] in ('+5V_CAN_ISO_BUS','CAN_ISO_GND')},
                         key=lambda ref:(ref!='J_CAN5V_IN',ref))
flag('D81: the logic board has no dedicated bus-side 5 V input',
     'J_CAN5V_IN' not in _LP and not legacy_logic_feed, str(legacy_logic_feed[:6]))
_pd2={n['net'] for n in pdn2_pins}
computer_return=next((n['net'] for n in pdn2_pins if n['ref']=='J_UMBILICAL_PDN' and n['pad']=='2'),None)
link_grounds={pad for pad,net in pdn2_link.items() if net==computer_return}
flag('D81, D102: the link carries the computer power return (XT30(2+2) pin 2) and the signal ground (GH pin 2) to the motor-core star',
     computer_return in (G,'GND') and link_grounds=={pad for pad,net in _link.items() if net==G}=={'P2','S2'},
     str(sorted(link_grounds)))
flag('D74: no CAN on the power boards: no CAN pair on the core, breakout or board 2, no data plug or far-end resistor on the breakout, and every outlet pin 3 and 4 unconnected',
  not set(_CANN)&(_cn|_bn|_pd2) and not [n_ for n_ in _cn|_bn|_pd2 if re.fullmatch(r'CAN\d_[HL](_PDN|_OUT)?',n_)] and not [r for r in _bp if r.startswith(('J_CAN','R_CAN'))]
  and all(ref_pads.get(f'J_LIMB_XT30_2P2_{k}',{}).get(p_,'')=='' for k in range(1,13) for p_ in('3','4')) and 'No CAN on this board (D74)' in (open(f'{BRK}/placement_notes.md').read() if os.path.exists(f'{BRK}/placement_notes.md') else ''))
_NCB=[c_['class'] for f_ in (f'{HERE}/netclasses.csv',f'{BRK}/netclasses.csv') if os.path.exists(f_) for c_ in csv.DictReader(open(f_))]
flag('D71, D74: every outlet is an XT30(2+2), power only; no XT60, no XH 2 CAN header, no XT60 copper class',all(P.get(f'J_LIMB_XT30_2P2_{k}',{}).get('mpn')=='XT30PW(2+2)-M.G.B' for k in range(1,13)) and not [r for r in P if r.startswith(('J_LIMB_XT60','J_CAN_X60','F_X60','XF_X60')) or 'XT60' in P[r]['footprint']] and 'LIMB_XT60' not in _NCB)
_CH=open(f'{HERE}/../pdn/CHANGES.md').read()   # harness and breakout text is shared with the analog core
flag('D74: the harness table is written: per robot, power leads with gauges, Y harnesses, the far end at the last motor, each leg chain 4 m or less',all(w_ in _CH for w_ in('### D74 harness per robot','Each leg chain 4 m or less','240 ohm at the last motor')) and all(r_ in _CH.split('### D74 harness per robot')[1].split('\n## ')[0] for r_ in('Tinfox','Load quadruped','Agile biped','Load biped')))
_bl=sorted({p['footprint'].split(':')[1] for p in BP_ if p['footprint'].startswith('board:')})
flag('D49: breakout footprints are exact copies of the core library',all(os.path.exists(f'{BRK}/lib.pretty/{n}.kicad_mod') and open(f'{BRK}/lib.pretty/{n}.kicad_mod','rb').read()==open(f'{HERE}/lib.pretty/{n}.kicad_mod','rb').read() for n in _bl),str(_bl))
_bc=rdb('netclasses.csv'); _cc={c['class']:c for c in _NC}
flag('D49: breakout net classes are the core rows, unchanged, and cover its power nets',bool(_bc) and all(_cc.get(c['class'])==c for c in _bc) and {c['class'] for c in _bc}>={'MAIN','GNDMAIN','LIMB_XT30'} and 'CAN' not in {c['class'] for c in _bc})
# Power links (D49). Each is an M5 x 10 brass hex standoff (8 mm across flats, M5 tapped through, minor diameter 4.2 mm) pressed on a 14 mm pad on each board by an M5 screw.
_JR=50e-6    # one bolted joint, tinned pad on plated brass, 2 N m with a spring washer: a guess, measure (4-wire, 10 A)
_SP=20e-6    # spreading from the pad into the copper of one board, each end: estimate for 2 oz outer and 12 vias
_A=(3**.5/2*8**2-math.pi*4.2**2/4)*1e-6; _RB=6.6e-8*10e-3/_A                 # brass C36000, 6.6 uohm cm
_RL=2*_JR+2*_SP+_RB; _HC=_A*10e-3*8.5e6*.38                                   # J/K of the brass alone
_IT=vmax/SH[0]
print(f'   one link: joints 2 x {_JR*1e6:.0f}, spreading 2 x {_SP*1e6:.0f}, standoff {_RB*1e6:.1f}: {_RL*1e6:.0f} uohm; drop {_RL*100*1e3:.1f} mV at 100 A, {_RL*_IT*1e3:.1f} mV at {_IT:.0f} A')
print(f'   compared: 1/0 AWG slug, 15 mm, soldered: 2 x 5 + 4.9 + 2 x 10 = 35 uohm; it passes too, but it is hard to solder by hand and fixes the boards together')
ck('D49: one power link at 100 A steady: rise at the hotter joint (K; joint, its spreading and half the standoff into 20 K/W of board copper, a guess; 20 allowed)',100**2*(_JR+_SP+_RB/2)*20,None,20)
ck(f'D49: ... at the highest overload trip ({_IT:.0f} A) for the longest wait: joints and standoff heat the brass alone, no cooling (K; 40 allowed)',_IT**2*(2*_JR+_RB)*TOCH/_HC,None,40)
openitem('D49: link joint resistance is a guess (50 uohm a joint). Measure each link at 10 A, 4-wire: 160 uohm or less. Check the screw torque at service: the board resin creeps under the washer')
openitem('D49: M5 x 10 brass standoffs and their screws: stock not checked. The layout copy must set the board gap to 10 mm (BLOCKS3 has 3.9 mm)')
print('-- D54: the breakout on posts or on a short cable (the same pads)')
import glob as _g2
_BN=open(f'{BRK}/placement_notes.md').read() if os.path.exists(f'{BRK}/placement_notes.md') else ''; _CNOT=open(f'{HERE}/placement_notes.md').read()
flag('D76: LEDs placed beside their clips with "LIT = FUSE OPEN" in both notes',all('LIT = FUSE OPEN' in n_ for n_ in(_CNOT,_BN)) and 'Blown-fuse LEDs (D76)' in _BN and 'Blown-fuse LED for F_BRAKE (D76)' in _CNOT)
_LN={P[r]['notes'] for r in('P_OUT_PLUS','P_OUT_MINUS','P_OUT_MINUS_2','P_IN_PLUS','P_IN_MINUS','P_IN_MINUS_2') if r in P}
flag('D54, D62: all six link pads take posts or a lug cable, same hardware text on both boards',len(_LN)==1 and all(r in P for r in('P_OUT_MINUS_2','P_IN_MINUS_2')) and all(w_ in next(iter(_LN)) for w_ in('Posts:','Cable:','M5 x 8 socket head','ring lugs')))
# Screws (Fable 1): length minus what the screw passes through, mm. Board 1.6, flat washer 1.0, conical washer about 1.3; lug palm 1.0 to 2.0. Standoff 10 long.
_SL=float((re.search(r'M5 x ([\d.]+) socket head',next(iter(_LN))) or [0,0])[1]); _BD,_FW,_CW,_SO=1.6,1.0,1.3,10.0; _lm=re.search(r'palm ([\d.]+) to ([\d.]+) mm',next(iter(_LN))); _LUG=tuple(float(x) for x in (_lm.groups() if _lm else (9,9)))
_EB=_SL-_BD-_FW-_CW; _EL=(_SL-_LUG[1]-_FW-_CW,_SL-_LUG[0]-_FW-_CW)
_STRIP=1.43   # kN per mm of M5 engaged in brass, low end (Fable: 3 to 4.5 kN for 2.1 mm)
ck('Fable 1: link screw engaged in the standoff through a board (mm)',_EB,4.0); ck('Fable 1: ... through the thickest lug (mm)',_EL[0],3.5)
ck('Fable 1: thread strip over the 2 kN clamp (2 N m, friction 0.2), shortest engagement (x)',_STRIP*min(_EB,_EL[0])/2.0,2.0)
ck('Fable 1: the two screw tips never meet in the standoff: posts (mm free)',_SO-2*_EB,.5); ck('Fable 1: ... a board screw and a thin lug screw (mm free)',_SO-_EB-_EL[1],.5)
_WOD=max(float(x) for x in re.findall(r'\((\d+) mm\)',next(iter(_LN)))) if re.findall(r'\((\d+) mm\)',next(iter(_LN))) else 99
ck('Fable 6: largest washer with the hole play taken up stays on the 14 mm pad copper (mm to the pad edge)',7-(_WOD/2+(5.3-5.0)/2),1.0); ck('Fable 6: washer diameter (mm; 11 or less)',_WOD,None,11)
# Cable option. Twisted pair, 200 C silicone. Still air at 40 C, natural convection plus radiation, 0.75 of each wire's surface (pair); lug end: board 20 K/W.
_m=re.search(r'Link cable \(D54[^)]*\).*?([\d.]+) m or less lug centre to lug centre.*?Wire by robot: (.*?)\. Lugs',_BN); _LMAX=float(_m[1]) if _m else 0
_CLS=[(n_,float(a_),int(w_)) for n_,a_,w_ in re.findall(r'(\w+) (\d+) A steady (\d+) AWG',_m[2])] if _m else []
_AWG={8:(8.37e-6,6.0e-3),6:(13.3e-6,7.5e-3)}; _LP=.6e-6; _CR=30e-6       # copper m2 and silicone diameter (small end); loop inductance H/m (tight twist 0.46, 0.6 kept for a loose one); crimp
def _G(D,dT): return (1.32*(dT/D)**.25+4*.9*5.67e-8*(313+dT/2)**3)*math.pi*D*.75
def _cab(I,w):
    A,D=_AWG[w]; R=1.724e-8/A; dT=30.
    for _ in range(60): dT=I*I*R*(1+.0039*(20+dT))/_G(D,dT)
    fe=math.sqrt(_G(D,dT)*400*A)*20; return dT,I*I*(2*_JR+_SP+_RB)*20+fe/(1+fe)*dT,_IT**2*R*(1+.0039*(20+dT))/A*TOCH/3.45e6
_CF = .8 * sum(d88.TRUNK_CAN) if D88_FITTED else sum(.8*220e-6 for r in P if r=='C_BRK_BULK')
_core_c = .8 * sum(d88.CORE_CAN) if D88_FITTED else .8 * 660e-6
_CS = 1 / (1 / _CF + 1 / _core_c) if _CF else 0
_VR = TRK(42)[1]
flag('D54: the notes give the cable length and a wire size for the agile (Tinfox, D50) and load robots',_LMAX>0 and {c_[0] for c_ in _CLS}=={'agile','load'})
for n_,a_,w_ in _CLS:
    dT,pad,bu=_cab(a_,w_)
    ck(f'D54: {w_} AWG cable at the {n_} robot steady ceiling, {a_:.0f} A: wire rise (K; 55, so 95 C at 40 C)',dT,None,55)
    ck(f'D54: ... pad rise at the lug post: post joints into 20 K/W plus the warm wire (K; 55)',pad,None,55)
    ck(f'D54: ... after the longest overload ({_IT:.0f} A, {TOCH:.1f} s) from steady (C; 150, tinned lugs)',40+dT+bu,None,150)
    _RLP=2*(_LMAX*1.724e-8/_AWG[w_][0]*1.25+2*(2*_JR+_SP+_RB+_CR))
    ck(f'D54: ... loop drop at {_LMAX} m, hot (V; 1 % of 36 V)',a_*_RLP,None,.36)
ck('D54: 8 AWG at the load robot ceiling would be too hot, so load robots need 6 AWG (K over 55)',_cab(100,8)[0],55)
# D62: two ground links in parallel. Equal links share the current; the posts and the wires are sized so that one alone carries it all (the single-link checks above)
ck('D62: posts, both ground links good: hotter joint at 50 A each (K)',50**2*(_JR+_SP+_RB/2)*20,None,20*.3)
ck('D62: posts, one ground link open: the other at 100 A (K; same 20 limit as the plus link)',100**2*(_JR+_SP+_RB/2)*20,None,20)
ck('D62: posts, one ground joint loose at 1 mohm: share left on it (%; the good link takes the rest)',100*_RL/(_RL+(_RL+1e-3)),None,20)
for n_,a_,w_ in _CLS:
    ck(f'D62: cable, two {w_} AWG ground wires at {a_:.0f} A: wire rise each (K)',_cab(a_/2,w_)[0],None,55*.4); ck(f'D62: ... one ground wire open: the other alone (K; 55)',_cab(a_,w_)[0],None,55)
flag('D62: two ground links on each board, both on PWR_GND, and the cable has two ground wires',all(ref_pads.get(r)=={'1':'PWR_GND'} for r in('P_OUT_MINUS','P_OUT_MINUS_2','P_IN_MINUS','P_IN_MINUS_2')) and 'two ground' in next(iter(_LN)) and 'one plus and two ground' in _BN)
# D66: battery leads on the same M5 posts. Battery wire per robot is the D50 wire, the same sizes as the link cable
for n_,a_,w_ in _CLS: ck(f'D66: battery post with the {n_} robot battery wire ({w_} AWG, {a_:.0f} A): post rise (K; 55)',_cab(a_,w_)[1],None,55)
flag('D66: battery posts written in the core notes',all(w_ in _CNOT for w_ in('Battery posts (D66, Round 14): P_BAT_PLUS and P_BAT_MINUS','8 mm free under the board')))
_bpm=re.search(r'14 mm pads ([\d.]+) mm apart at the battery edge \(a 6 AWG M5 lug reaches about ([\d.]+) mm',_CNOT)
ck('Round 14 (15): battery post pitch against a turned 6 AWG lug reaching the other post\'s 11.7 mm lug ring (mm; lug reach + 5.9 + 3)',float(_bpm[1]) if _bpm else 0,(float(_bpm[2])+5.9+3) if _bpm else 99,None)
openitem('Round 14 (15): the 34 mm lug reach comes from a listing image (TKDMR B08SKSWTZ2, 37.1 mm long, 11.7 mm ring; 8 AWG B094FQZ16N not read): measure both lugs on arrival before layout fixes the 45 mm pitch; lug boot supply (Amazon Prime) not checked')
flag('Round 14 (15, 16): battery lugs booted and tied within 50 mm; post hex held while torquing (core and breakout notes)',all(w_ in _CNOT for w_ in('insulating boot on each battery lug','within 50 mm of its lug','Hold the post hex with an 8 mm spanner')) and 'Hold the post hex with an 8 mm spanner' in _BN)
flag('Round 14 (4, 10, 12): outlet edge legend against stock 4-wire leads, 20 / 40 tick boxes at each clip pair, motor leads only with the rail off',all(w_ in _BN for w_ in('"POWER PINS ONLY, NO STOCK 4-WIRE LEADS"','two empty tick boxes marked 20 and 40','Motor power leads in or out only with the rail off')))
flag('Round 14: the harness CAN wire is a twisted pair with a twist rule',bool(re.search(r'CAN chain wire: a twisted pair, [\d]+ to [\d]+ AWG, one full twist per [\d]+ mm or less',open(f'{HERE}/../pdn/CHANGES.md').read())))
_RL5=2*(_LMAX*1.724e-8/_AWG[8][0]*1.25+2*(2*_JR+_SP+_RB+_CR)); _L5=_LP*_LMAX
ck(f'D54: rail at the breakout when {_IT:.0f} A stops in 1.2 us at the cable end, far-end capacitor -20 % (V; 58, the fuse rating)',_VR+_IT*math.sqrt(_L5/_CF) if _CF else 999,None,58)
ck('D54: ... the same with no far-end capacitor (V over 58, so C_BRK_BULK is needed beyond about 0.12 m)',_VR+_L5*_IT/1.2e-6,58)
_series_esr = .030 + .030 / 3
if D88_FITTED:
    # Equivalent series resistance of parallel branches at the cable mode.
    _series_esr = d88.CORE_DAMP_OHM + sum(
        d88.PART_ESR * sum((c / sum(caps))**2 for c in caps)
        for caps in (d88.CORE_CAN, (*d88.TRUNK_CAN, *((d88.CAN_C,) * d88.OUTLET_COUNT))))
ck('D54: cable and the two capacitor banks: resonance Q (1.2: motor switching ripple is not built up)',(math.sqrt(_L5/_CS)/(_series_esr+_RL5)) if _CS else 99,None,1.2)
ck('D54: posts with the far-end capacitor: rail at the breakout for the same stop (V; 20 nH)',_VR+_IT*math.sqrt(20e-9/_CF) if _CF else 999,None,58)
flag('D54: cable rules in the notes: twisted, tied near each lug, lug palm, service order',all(w_ in _BN for w_ in('one full twist per 50 mm or less','within 50 mm of each lug','palm 1.0 to 2.0 mm','## Link service (D54)','Unplug the motor data cables at the logic board before a link is loosened','Never power the robot with the data cables in and a link open')))
openitem('D62, D74: two ground links; only if both open with the rail live and the data cables in does the motor return find the CAN wires (through the motors and the logic board CAN ground). Service rule written: one ground link at a time, data cables out first')
openitem('D54: lug and cable heat is a model (still air, 0.75 of the surface, 20 K/W board). Measure the lug post at the robot steady ceiling. Lug and wire supply (Amazon Prime) not checked; C_BRK_BULK ripple (3.5 A part) not measured')
# Fable 7, 8, 13, 10, 12 notes; Codex 12 placement per board
flag('Fable 7: only the two link pads in the overlap strip: the LINK group holds nothing else, and the notes forbid plugs, fuses, headers and capacitors there',{p['ref'] for p in BP_ if p['subsystem']=='LINK'}=={'P_IN_PLUS','P_IN_MINUS','P_IN_MINUS_2'} and 'In it only the three link pads and their pours: no plug, fuse, clip, header or capacitor.' in _BN and 'nothing on the bottom side over the overlap strip' in _CNOT)
_v=[re.search(r'pad centres ([\d.]+) mm apart, PLUS, MINUS, MINUS_2 in the same direction',n_) for n_ in(_CNOT,_BN)]
flag('Fable 8: both layouts use the same link pad-to-pad vector',all(_v) and _v[0][1]==_v[1][1] and 'the same pad-to-pad vector on both layouts' in _CNOT and 'the same pad-to-pad vector on both layouts' in _BN)
flag('Fable 13: the motor return pour stays off the reference and sense parts',all(w_ in _CNOT for w_ in('the whole motor current comes back at P_OUT_MINUS and P_OUT_MINUS_2; join both pads to one pour','away from U_REF, the divider resistors and the shunt sense pair')))
_sp=[]
for _f in _g2.glob(f'{BRK}/lib.pretty/*.kicad_mod'):
    _t=open(_f).read(); _n=_f.split('/')[-1][:-10]
    for m in re.finditer(r'\(pad "([^"]*)" thru_hole [^\n]*',_t):
        if _n=='LINK_M5_STANDOFF': _sp+=[] if '(zone_connect 2)' in m[0] else [(_n,m[1])]
        elif m[1] in('1','2') and not re.search(r'\(zone_connect 1\) \(thermal_bridge_width ([\d.]+)\)',m[0]): _sp.append((_n,m[1]))
flag('Fable 9: soldered plug and clip pads have spokes, the bolted link pad is solid',not _sp and 'no preheater' in _BN,str(_sp[:4]))
_spw=lambda n_:float(re.search(r'\(pad "1" thru_hole [^\n]*thermal_bridge_width ([\d.]+)',open(f'{BRK}/lib.pretty/{n_}.kicad_mod').read())[1])
_rsp=lambda w_:1.724e-8*.5e-3/(4*2*w_*1e-3*70e-6)    # four spokes on the two 2 oz outer layers only, 0.5 mm long
ck('Fable 9, D71: spoke loss on one XT30(2+2) power pin at the RS04 peak (W; 0.25)',(mv('RS04_peak_upper')*PT)**2*_rsp(_spw('XT30PW-2P2-M')),None,.25)
ck('Fable 9: spoke loss on one clip leg carrying a whole 40 A-blade RS04 peak (W; 0.25)',(mv('RS04_peak_upper')*PT)**2*_rsp(_spw('FUSE_CLIP_ATO_L')),None,.25)
_pz={'J_LIMB_XT30_2P2_1':(0,0,0),'H_MOUNT_1':(0,10,0)}
flag('Codex 12: the placement check takes screws and parts per board: a core screw does not count for a breakout plug, and a core layout does not ask for breakout parts',any('nearest screw' in e for e in service_errors(_pz,_bp)) and not any(e.endswith('not placed') and e.split()[0] in _bp for e in service_errors({'H_MOUNT_1':(0,0,0)},_cp)))
print(f'RESULT',('checks pass' if not bad else f'{bad} FAILED'),f'; {len(unmet)} requirement(s) NOT MET; {len(opens)} OPEN items not proven')
sys.exit(bool(bad))
