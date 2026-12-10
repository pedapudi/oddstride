#!/usr/bin/env python3
"""Recompute board 1 (motor power) from parts.csv. Run: python3 verify.py  (needs KiCad's pcbnew). Exit code 1 if any check fails.

Datasheet numbers sit next to each check. A check that depends on an unmeasured value says so in its name."""
import csv, math, os, re, sys, itertools
import pcbnew
from collections import Counter
import distributed_ripple as d88
from button_timing import limits as button_limits, sink_at as button_sink_at
from soft_off import held_enable
from top_guard_limits import INPUT_CLAMP_LEAKAGE, threshold_windows
from soft_power import (ACTUATOR_IDLE_A, ARM_LIMIT_S, C_MAX, V_MAX,
                        failed_fet_pulse, fault_timer_s, power_limits, short_limits,
                        ramp_duration, regulated_current, sense_corner, ramp_limited, short_current)
from pisi_ratings import (BRAKE_RATE_MAX_HZ, GATE_CHARGE_C, TIMER_CAP_RATIO, TIMER_HOT_INSULATION_OHM, TIMER_RES_TOL,
                          timer_bounds, timer_seconds)
from hand_fit import listed as hand_listed, fitted
HERE=os.path.dirname(os.path.abspath(__file__))
HAND=hand_listed(HERE); HAND2=hand_listed(f'{HERE}/../pdn2')   # parts the owner solders (HAND-FIT.md): populate 0, but on the board
rd=lambda f:list(csv.DictReader(open(f'{HERE}/{f}')))
BRK=f'{HERE}/breakout'; rdb=lambda f:list(csv.DictReader(open(f'{BRK}/{f}'))) if os.path.exists(f'{BRK}/{f}') else []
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
def raw(ref):
    s=P[ref]['value'].replace('ohm','').replace(',','')
    m=re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?',s); x=float(m[1])
    return x*{'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'M':1e6,None:1}[m[2]]
def val(ref):
    """A leg's value: the part alone, or the part with the others of its leg (LEGS)."""
    return LEGS[ref](raw) if ref in LEGS else raw(ref)
def _par(*v): return 1/sum(1/x for x in v)
# P54: legs of two parts, values add (series R, parallel C). P62: the precise guards build each leg from the board's
# TNPW values (10k, 13.7k, 100k) in series and parallel, so few Extended types make every ratio.
LEGS={'R_CHOP_HYS':lambda v:v('R_CHOP_HYS')+v('R_CHOP_HYS_2'),'C_CB':lambda v:v('C_CB')+v('C_CB_2'),
      'R_UV_SER':lambda v:v('R_UV_SER')+_par(v('R_UV_SER2'),v('R_UV_SER3')),
      'R_UV_14S':lambda v:v('R_UV_14S')+v('R_UV_14S2')+_par(v('R_UV_14S3'),v('R_UV_14S4'),v('R_UV_14S5')),
      'R_MID_T':lambda v:v('R_MID_T')+v('R_MID_T2')+_par(v('R_MID_T3'),v('R_MID_T4'),v('R_MID_T5')),
      'R_MID_B':lambda v:_par(v('R_MID_B'),v('R_MID_B2')),
      'R_TOP_E':lambda v:v('R_TOP_E')+v('R_TOP_E2')+_par(v('R_TOP_E3'),v('R_TOP_E4'))}
R=val; C=val
TOL=0.01
# Resistor basis (P59, adopted 2026-12-09 for all boards): initial tolerance + TCR over the 65 K from 25 C to -40 or
# +85 C + the datasheet's change after soldering heat + its load-life change, added worst case. 1 % thick film,
# UNI-ROYAL 0603WAF (V.3, 12 Feb 2019, p.7): soldering heat +-(1.0 % + 0.05 ohm) (4.18), load life +-(1.0 % + 0.05 ohm)
# (4.25.1, 1000 h at rated voltage, 70 C). 0.1 % thin film, Yageo RT0603 (V.16, 6 May 2025, pp.8-9): soldering heat and
# life +-(0.5 % + 0.05 ohm) each. Neither sheet relates the life change to dissipation, and 1000 h unpowered at 155 C
# gives the same figure in both, so the life term is taken in full for every part (our assumption; typical shifts are
# far smaller). Copies: sim/circuits/revb/datasheets/. The 0.05 ohm terms are left out (under 0.001 % here).
# 0.1 % thin film, Vishay TNPW0603 e3 (doc 28758, 10-Apr-2026; P62): 25 ppm/K, soldering heat +-(0.02 % + 0.01 ohm) (11.2,
# p.14), endurance at 70 C in the general mode +-(0.1 % + 0.02 ohm) after 8000 h (7.1, p.12): 0.38 %. Life counts the robot's
# service: a hobby quadruped sees hundreds to a few thousand powered hours, and the endurance test runs each part at its
# rated 0.11 W (P70, general mode) or Umax at 70 C, 1.5 h on and 0.5 h off, while these dividers dissipate microwatts to a
# few milliwatts. 8000 h at rated load therefore covers the service life with room; the sheet's 225 000 h row (0.3 %, 25
# years at rated load) is not the service. RT0603's term is likewise its 1000 h test (coordinator, 2026-12-09).
RTK=.01+100e-6*65+.01+.01; RTN=.001+25e-6*65+.005+.005; RTW=.001+25e-6*65+.0002+.001
def RT_(ref): return RTW if P[ref]['mpn'].startswith('TNPW') else RTN if '0.1%' in P[ref]['value'] else RTK
def Rt(ref,s): return R(ref)*(1+s*RT_(ref))
from rail5 import LO5 as lo5, HI5 as hi5, RIP5   # +5V_PRI on the stability basis with the LM5017 ripple offset (R3)
def lohi(f,*rs):
    """range of f over +/-1% resistors"""
    v=[f(*[r*(1+s*TOL) for r,s in zip(rs,sg)]) for sg in itertools.product((-1,1),repeat=len(rs))]
    return min(v),max(v)
# ---------- 1 structure
THT_REFS=set()
ref_pads={}
for n in nets: ref_pads.setdefault(n['ref'],{})[n['pad']]=n['net']
for p in parts:
    lib,nm=p['footprint'].split(':'); d=f'{HERE}/lib.pretty' if lib=='board' else f'/usr/share/kicad/footprints/{lib}.pretty'
    f=pcbnew.FootprintLoad(d,nm)
    if not f: flag('footprint',False,p['ref']+' '+p['footprint']); continue
    if f.GetAttributes()&pcbnew.FP_THROUGH_HOLE: THT_REFS.add(p['ref'])
    real={q.GetNumber() for q in f.Pads()}   # '' = unplated holes or nothing else
    bad_un=[1 for q in f.Pads() if not q.GetNumber() and q.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH]
    if bad_un: flag('unnumbered pad that is not a hole',False,p['ref'])
    if ref_pads.get(p['ref'],{}).get(''): flag('hole row has a net',False,p['ref'])
    if real!=set(ref_pads.get(p['ref'],{})): flag('pads',False,f"{p['ref']} {real^set(ref_pads.get(p['ref'],{}))}")
dup=[k for k,v in Counter((n['ref'],n['pad']) for n in nets).items() if v>1]
flag('each pad listed exactly once',not dup,f'{len(parts)} parts, {len(nets)} pads {dup}')
flag('no netlist row for an unknown part',not(set(ref_pads)-set(P)))
flag('no duplicate refs',len(P)==len(parts))
_left=sorted(r for r,p in P.items() if p['lcsc'] and p['populate']!='1' and r in {q['ref'] for q in CP_})
flag('Hand fit (2026-12-07): every core part with a part number that JLC does not fit is through-hole and listed in HAND-FIT.md, and every listed part is left to the owner (owner: "I can\'t hand solder most SMD parts")',
     _left==sorted(HAND) and all(r in THT_REFS for r in HAND),str(_left))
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
print('-- undervoltage, two modes')
Vz=1; 
def loopV(rbot,vu=2.5,isrc=0):   # battery voltage at which UVLO node = vu
    r1=R('R_LOOP_1')+R('R_LOOP_2'); rw=R('R_LOOP_WET'); rs=R('R_UV_SER'); i=vu/rbot+isrc
    L=vu+i*rs; return L+(i+L/rw)*r1
def par(a,b): return a*b/(a+b)
REFT=.0055   # LM4040A at 25 C: 0.1 % plus 100 ppm/K over 45 K (the precharge window below keeps this older basis)
VR=(2.5*(1-REFT),2.5*(1+REFT)); OFFC=.009
REFB=.009; VIOB=.004; IBI=50e-9   # LM4040A +-0.9 % over -40..85 C (SNOS633N 5.8): REF_CHOP; LM2903B +-4 mV, 50 nA out of the pin (SLCS005AH 5.6)
# P62: REF25 is a REF3425 (TI ZHCSGP2A, Dec 2017, 7.5): +-0.05 % initial, 6 ppm/K max by the box method over 65 K (0.04 %),
# 30 ppm/1000 h long-term and 30 ppm hysteresis (typical; no maximum given), 15 ppm/V line over 4.5-5.5 V; +0.05 % for solder heat
# (ours: the sheet's solder-shift figure was not read). +-0.15 % in all.
REFB25=.0015 if P['U_REF']['mpn']=='REF3425IDBVR' else REFB
RB13=par(R('R_UV_BOT'),R('R_UV_14S')); RB14=par(RB13,R('R_UV_14SB')); UVR={}
# Undervoltage cutoff (U_CMP_A 1): VBAT_PROT -> R_LOOP_1 + R_LOOP_2 -> LOOP (R_LOOP_WET, R_ARM_PD, the DONE path) ->
# R_UV_SER -> HS_UVLO_NODE (R_UV_BOT, R_UV_14S when MODE14, R_UV_14SB when ID_OPEN) against REF25. Every resistor at its
# own corner on the stability basis; the running load is R_DONE + R_LATCH, the start load R_DONE.
# Running (Neon pin review R7, 2026-12-09; the model ended R_LATCH at 0 V, 0.10 V high at the pack): DONE is released and
# R_LATCH ends at LATCH_X, which D_CLR (1N4148W at about 1 uA: 0.25-0.5 V from -40 to 85 C, typical-curve estimate) holds
# above FAULT_N. FAULT_N is +5V_PRI through R_FAULT_PU into R_WIN_PU, whose far end WIN the closed precharge window holds
# low (U_CMP_A OUT2, 0-0.2 V). At start DONE is held low, so R_DONE ends near 0 V. s_[-3] takes R_ARM_PD, R_DONE and
# R_LATCH to the same corner with the LATCH_X end: all three only add current at LOOP, so the extremes are shared.
def _fault_hi(v5,s,vw): rw_,rf_=R('R_WIN_PU')*(1+s*RTK),R('R_FAULT_PU')*(1-s*RTK); return vw+(v5-vw)*rw_/(rw_+rf_)
VLX=(_fault_hi(lo5,-1,0)+.25,_fault_hi(hi5,1,.2)+.5)
def uvth(legs,load,s_,vend=(0.,0.)):
    k=1-s_[-3]*RTK; ve=vend[0] if s_[-3]>0 else vend[1]
    vr=2.5*(1+s_[0]*REFB25)+s_[1]*VIOB; r1=Rt('R_LOOP_1',s_[2])+Rt('R_LOOP_2',s_[3]); rw=par(Rt('R_LOOP_WET',s_[4]),R('R_ARM_PD')*k)
    rb=1/sum(1/Rt(x,s_[6+i]) for i,x in enumerate(legs)); i=vr/rb-(s_[-1]>0)*IBI; L=vr+i*Rt('R_UV_SER',s_[5])
    return L+(i+L/rw+max(L-ve,0)/(load*k)+(s_[-2]>0)*ZLEAK)*r1
# P62: D_LOOP's leakage at ESTOP_LOOP_A adds to the feed current: 0 to 5 uA (1SMA4744A IR at 11.4 V, 25 C; the loop sits at
# 8-11 V at the trip, under that test point; no hot figure is given, so 5 uA is the allowance, medium confidence).
ZLEAK=5e-6
# P60, P62 (2026-12-09): the main cutoff is the INA237's bus undervoltage limit (BUVL, ALERT on FAULT_N), which firmware sets
# from 2.6 to 2.8 V/cell for the battery's cell count; the windows below are judged at the lowest, 2.6 (INA_CUT). Its error: gain 0.3 % + 50 ppm/K and offset 5 mV + 100 uV/K, -40..85 C taken as
# 60 K from 25 C (SBOSA20A, May 2022, p.5); the sheet gives no long-term drift. This chain is the cutoff before firmware
# writes BUVL (it resets to 0) and if firmware stops: at or above 2.5 V/cell (Milwaukee's M18 cutoff, owner 2026-12-09,
# source pending) and below the INA237's lowest trip, so it never stops a battery first while firmware runs.
INA_CUT=2.6; INA_ERR=lambda v: v*(.003+50e-6*60)+.005+100e-6*60
INA_LO=lambda n: n*INA_CUT-INA_ERR(n*INA_CUT); INA_HI=lambda n: n*INA_CUT+INA_ERR(n*INA_CUT)
for nm,legs in (('10S',('R_UV_BOT',)),('13S',('R_UV_BOT','R_UV_14S')),('14S',('R_UV_BOT','R_UV_14S','R_UV_14SB'))):
    S_=list(itertools.product((-1,1),repeat=9+len(legs)))
    f=[uvth(legs,R('R_DONE')+R('R_LATCH'),x,VLX) for x in S_]; g=[uvth(legs,R('R_DONE'),x) for x in S_]
    UVR[nm]=(min(f),max(f),min(g),max(g)); print(f'   {nm} setting: turns off {min(f):.2f} to {max(f):.2f} V, starts from {min(g):.2f} to {max(g):.2f} V')
    # Cell floor 2.5 V/cell: the rated discharge end (an assumption for FORGE, see the open item below); the cutoff reads
    # the pack under load, so the resting cells sit above it. P59 (2026-12-09) relaxed our own 2.6 and 2.8 V/cell to it.
    if nm=='10S':
        notmet('10S cutoff while running, low end, against 2.5 V/cell (V; 25.0)',min(f),25.0,'soft: owner accepts down to 2.497 V/cell (2026-12-09, DECISIONS P62); the INA237 cutoff at 2.6 V/cell or more acts first while firmware runs')
        ck('10S cutoff while running, low end, against the owner\'s accepted 2.497 V/cell (V; 24.97)',min(f),24.97); ck('P60: 10S backstop high end, below the INA237\'s lowest 10S cutoff (V)',max(f),None,INA_LO(10)); ck('10S must start by 33 V',max(g),None,33.0)
    elif nm=='13S':
        notmet('G3: 12S/13S setting, lowest cutoff against 2.5 V/cell (V; 13S 32.5)',min(f),32.5,'soft: owner accepts down to 2.497 V/cell (2026-12-09, DECISIONS P62)')
        ck('G3: 12S/13S setting, lowest cutoff against the owner\'s accepted 2.497 V/cell (V; 13S 32.461)',min(f),2.497*13); ck('P60: 13S backstop high end, below the INA237\'s lowest 13S cutoff (V)',max(f),None,INA_LO(13))
        notmet('P60: 12S on the shared 12S/13S leg: backstop high end below the INA237\'s lowest 12S cutoff (V)',INA_LO(12)-max(f),0,'soft: 12S and 13S share one leg, so this chain can stop a 12S pack at up to %.2f V per cell, before its INA237 cutoff; the robot\'s battery is 10S'%(max(f)/12))
        notmet('G3: 12S/13S setting left on with a 14S battery (an adapter fault), firmware not running: lowest volts per cell (2.5)',min(f)/14,2.5,'soft: an adapter fault and no firmware together; with firmware the INA237 stops this pack at 2.6 V per cell (the 13S level)')
        notmet('G3: 12S battery starts by 42.0 V (3.5 V/cell, ours): margin (V)',42.0-max(g),0,'soft: a 12S pack near empty may need 3.56 V/cell to start at the worst corner')
    else:
        ck('14S cutoff while running, low end (V; 2.5 V/cell = 35.0)',min(f),35.0); ck('14S start level, low end, above a full 10S pair (42.0)',min(g),42.0)
        notmet('P60: 14S backstop high end below the INA237\'s lowest 14S cutoff (V)',INA_LO(14)-max(f),0,'soft: H6 keeps a full 10S pair from starting in 14S mode, which puts this chain\'s 14S cutoff at %.2f-%.2f V per cell, above the INA237\'s 2.6-2.8; a 14S pack loses that capacity, the cells are safe'%(min(f)/14,max(f)/14))
for n in (10,12,13,14): ck(f'P60: INA237 {n}S cutoff, lowest (V; 2.5 V/cell = {2.5*n:.1f})',INA_LO(n),2.5*n)
print(f'   INA237 main cutoff (P60): 10S {INA_LO(10):.2f}-{INA_HI(10):.2f} V, 13S {INA_LO(13):.2f}-{INA_HI(13):.2f} V, 14S {INA_LO(14):.2f}-{INA_HI(14):.2f} V; BUVL LSB 3.125 mV')
flag('P60: the INA237 reads the battery on VBAT_PROT and its ALERT pulls FAULT_N, the analog cutoff\'s line',ref_pads['U_PDN_INA238'].get('8')=='VBAT_PROT' and ref_pads['U_PDN_INA238'].get('3')=='FAULT_N' and ref_pads['U_CMP_A'].get('1')=='FAULT_N')
openitem('R7: the TPS48111 INP pin loads DONE with an internal pull-down whose current SLUSEE5E does not give; each 2 uA raises both running cutoff ends by about 0.04 V (10S high end then nearer the INA237 floor). Measure I(INP) near 6.6 V and the assembled trip in BRINGUP S4')
openitem('P60, P62: firmware must write the INA237 BUVL (2.6-2.8 V/cell x the cell count from BAT_ID), averaging near 1 s and SLOWALERT at every boot, and read it back about once a second (an INA237 reset clears it to 0 with no flag); until it does, the analog chain above is the cutoff')
L58=58.8*par(R('R_LOOP_WET'),R('R_UV_SER')+RB14)/(R('R_LOOP_1')+R('R_LOOP_2')+par(R('R_LOOP_WET'),R('R_UV_SER')+RB14))
DONE_V=lambda vb:vb*par(R('R_LOOP_WET'),par(R('R_UV_SER')+RB14,R('R_DONE')+R('R_LATCH')))/((R('R_LOOP_1')+R('R_LOOP_2'))+par(R('R_LOOP_WET'),par(R('R_UV_SER')+RB14,R('R_DONE')+R('R_LATCH'))))
flag('C1: DONE is read through an inverter: 1M into the gate, 10k pull-up to the expander supply',ref_pads.get('R_DONE_T')=={'1':'DONE','2':'DONE_G'} and ref_pads.get('Q_DONE_SNS')=={'1':'DONE_G','2':G,'3':'DONE_SNS'} and ref_pads.get('R_DONE_PU')=={'1':ref_pads['U_PDN_IO_EXP']['16'],'2':'DONE_SNS'} and sorted(q for q,d in ref_pads.items() if 'DONE_SNS' in d.values())==['Q_DONE_SNS','R_DONE_PU','U_PDN_IO_EXP'] and P['Q_DONE_SNS']['mpn']=='2N7002')
def dlev(vb,rbot,z=99.,k=1-RTK):     # DONE while on: loop voltage through 100k, with 1M (R_LATCH) to ground as the worst load
    rl=par(R('R_LOOP_WET'),par(R('R_UV_SER')+rbot,par(R('R_DONE')+R('R_LATCH'),R('R_ARM_PD')))); s=R('R_LOOP_1')+R('R_LOOP_2')
    return min(vb*rl*k/(s*(2-k)+rl*k),z)*R('R_LATCH')/(R('R_DONE')+R('R_LATCH'))
GLO=min(dlev(30,x) for x in(R('R_UV_BOT'),RB13,RB14))-1e-7*R('R_DONE_T')*(1+RTK); GHI=min(15.75,58.8*par(R('R_LOOP_WET'),R('R_UV_SER')+R('R_UV_BOT'))/(R('R_LOOP_1')+R('R_LOOP_2')+par(R('R_LOOP_WET'),R('R_UV_SER')+R('R_UV_BOT'))))
ck('C1: motors on: gate voltage at 30 V after sag, worst parts and 100 nA gate leak (V; 2N7002 turns on at 2.5 at most)',GLO,4.5); ck('C1: ... pin low level there (V; 0.3 x the lowest rail is read as low)',hi5/(R('R_DONE_PU')*(1-RTK))*13.5,None,.3*lo5)
ck('C1: heat in the pull-up while on (mW; 100 mW part)',hi5**2/(R('R_DONE_PU')*(1-RTK))*1e3,None,50)
ck('C1: motors on at 58.8 V, zener at +5 %: gate voltage (V; limit 20)',GHI,None,18)
ck('C1: motors off: pin below its supply by (V; 0.3 x the lowest rail allowed): 1 uA input and 0.25 uA transistor leak through the pull-up, gate at 0.55 V, 85 C',1.25e-6*R('R_DONE_PU')*(1+RTK),None,.3*lo5/10)
ck('C1: highest pin voltage, motors off (V; TCA9534 input absolute maximum 6.0, 5.5 recommended: see R3): the 5 V rail itself',hi5,None,6.0)
ck('C1: transistor shorted gate to drain, E-stop open: voltage it pushes onto DONE (V; switch chip reads low under 0.8)',hi5*(R('R_DONE')+R('R_LOOP_WET'))*(1+RTK)/((R('R_DONE')+R('R_LOOP_WET'))*(1+RTK)+(R('R_DONE_T')+R('R_DONE_PU'))*(1-RTK)),None,.7)
ck('LOOP node before clamp (15 V zener clamps)',L58,None,20); ck('loop resistor heat each at 58.8 V shorted (mW, 0603 limit 100)',(58.8/ (R('R_LOOP_1')+R('R_LOOP_2')))**2*R('R_LOOP_1')*1e3,None,100)
ck('contact wetting current at 30 V (mA)',30/(R('R_LOOP_1')+R('R_LOOP_2')+par(R('R_LOOP_WET'),34e3))*1e3,0.5)
print('-- weak-pack check, each 5S pack against its own threshold (P59, P62)')
# P62 (2026-12-09): the lower pack is read by the R_MID_T/R_MID_B legs (203.3k over 50k), the upper by an op-amp level
# shifter: U_TOP holds Q_TOP's source (TOP_X) at the middle wire, so R_TOP_E (70k) carries (VBAT - MID)/R_TOP_E through
# Q_TOP into R_TOP_L (13.7k): no transistor gain or VBE enters. Each output faults on its own: half 1 makes MID_OK (so a
# missing middle wire still selects MODE14) and, through Q_LWEAK with a middle wire present, FAULT_N; half 2 pulls FAULT_N.
# Limits from -40 to 85 C: resistors on the stability basis (TNPW, RTW), REF3425 +-0.15 % (REFB25), LM2903B +-4 mV and
# 50 nA out of the pin (SLCS005AH 5.6), LM358B +-4 mV and +-50 nA (ZHCSIT6AA 6.5), BSS84 IGSS 10 nA (negligible).
# Window per pack: 12.5 V (2.5 V/cell, the cells' floor) to half the INA237's lowest 10S cutoff at its lowest setting
# (INA_CUT), so two balanced packs always reach the main cutoff first, wherever firmware sets it from 2.6 V/cell up.
RMW=float((re.search(r'([\d.]+) kohm 1 % 1 W resistor inside the adapter',P['J_BAT_MID']['notes']) or [0,'0'])[1])*1e3
ck('D45: middle wire shorted to either battery wire at 21 V: heat in the adapter resistor (W; 1 W part, half allowed)',21**2/max(RMW*.99,1e-3),None,.5)
RM=R('R_MID_T')+R('R_MID_B'); IBO=50e-9
WLO,WHI=12.5,INA_LO(10)/2
# P64: the input TVS can draw 450 nA (TI SLVSED6A 7.6, 85 C).
# The gate clamp adds at most 80 nA to the BSS84's 10 nA (BAV199 §10, 150 C).
thresholds = threshold_windows(R('R_TOP_IN'), INPUT_CLAMP_LEAKAGE, 90e-9,
    middle_top=R('R_MID_T'), middle_bottom=R('R_MID_B'), sense_feed=R('R_TOP_E'),
    sense_load=R('R_TOP_L'), adapter_resistor=RMW, reference_tolerance=REFB25)
lowt, upt, stop = (thresholds[key] for key in ('lower', 'upper', 'standin'))
print(f'   lower pack weak under {min(lowt):.3f} to {max(lowt):.3f} V; upper pack weak under {min(upt):.3f} to {max(upt):.3f} V (window {WLO}-{WHI:.3f} V)')
ck('P62: weak lower pack: lowest trip (V; 2.5 V/cell = 12.5)',min(lowt),WLO)
ck('P62: weak upper pack: lowest trip (V; 12.5)',min(upt),WLO)
ck('P62: two balanced packs reach the INA237\'s lowest 10S cutoff at 2.6 V/cell before the lower stage trips: highest lower trip (V)',max(lowt),None,WHI)
ck('P62: ... before the upper stage trips: highest upper trip (V)',max(upt),None,WHI)
_cmin=.9*.85*.8   # X5R: -10 % tolerance, -15 % hot, -20 % DC bias at 2.5 V (ours)
ck('P59: weak-pack filters ride through the sags the undervoltage cutoff ignores, shorter of the two (ms; P57 filter 20.5 ms minimum)',min(C('C_MID')*_cmin*par(R('R_MID_T'),R('R_MID_B')),C('C_TOP')*_cmin*R('R_TOP_L'))*1e3,20.5)
# The op amp's supply: Q_TOPN follows R_TOP_BIAS/D_TOP. Base current at hFE 80 (onsemi MMBT5551 at 1 mA) and the LM358B's
# 0.8 mA per amplifier at 36 V (SLOS068AB 5.5). P64 changes D_TOP to BZT52C30.
IQO=2*.8e-3; VCC_DROP=.75+.25+IQO/80*R('R_TOP_BIAS')*(1+RTK)   # .25: Q_TOPS saturated (ours, 0.6 mA with 0.25 mA base drive)
# The hot zener bin and maximum possible resistor-fed zener heat, P64 report.
TOP_Z_MAX = 31.5 + .0294 * (85 - 25 + 357 * 96.8**2 / (4*Rt('R_TOP_BIAS',-1)))
ck('P64: op amp supply at most (V; LM358B 36)',TOP_Z_MAX,None,36)
ck('P64: positive mid-wire short, series feed bound (mA; SLVSED6A 7.1 TVS DC limit 12)',
    1e3 * 96.8 / Rt('R_TOP_IN',-1),None,12)
ck('P64: negative 5S lead short, amplifier input current (mA; SLOS068AB 7.3.4 limit 1)',
    1e3 * 21 / Rt('R_TOP_IN',-1),None,1)
ck('P62: op amp input range reaches the middle wire for an upper pack down to (V; below 25.0 - 21 = 4.0, the 10S cutoff stops the battery)',VCC_DROP+2.0,None,25.0-21.0)
ck('P62: op amp output reaches the gate drive: headroom at a 12.5 V upper pack (V; output within 1.48 V of V+ at 1 mA, ZHCSIT6AA 6.5)',12.5-VCC_DROP-1.48+.8,0)
ck('P62: Q_TOP gate-source with no middle wire at 58.8 V (V; BSS84 20)',58.8*R('R_TOP_L')/(R('R_TOP_E')+R('R_TOP_L')),None,20)
ck('P62: Q_LWEAK gate at most (V; 2N7002DW 20): the op amp at its rail through R_PRS_T/R_PRS_B',TOP_Z_MAX*Rt('R_PRS_B',1)/(Rt('R_PRS_T',-1)+Rt('R_PRS_B',1)),None,20)
ck('P62: TOP_SNS with no middle wire at 25 V, lowest (V; reads OK above 2.5 plus offset)',25.0*Rt('R_TOP_L',-1)/(Rt('R_TOP_E',1)+Rt('R_TOP_L',-1)),2.6)
ck('P62: heat in R_TOP_E\'s 10k parts at 58.8 V with no middle wire (mW; 0603 TNPW 110)',(58.8/(R('R_TOP_E')+R('R_TOP_L')))**2*R('R_TOP_E2')*1e3,None,55)
ck('P62: heat in R_TOP_BIAS at 58.8 V (mW; 100)',(58.8-28.5)**2/R('R_TOP_BIAS')*1e3,None,50)
ck('P62: op amp supply switch drive: Q_TOPS base current over the collector current it carries at 25 V, x hFE 50 (MMBT5401 at 1 mA)',50*(25-.75-(.75/R('R_TOPS_E'))*R('R_TOPS_B'))/R('R_TOPS_B')/((25)/R('R_TOP_BIAS')+IQO/80),5)
ck('P64: Q_TOPG collector with the master off (V; MMBT5551 160)',96.8,None,160)
ck('P64: Q_TOPG base below turn-on at 85 C with master off (V)',
    2.55e-6 * par(Rt('R_TOPG_PD',1),Rt('R_TOPG_B',1)+Rt('R_SYS_EN_PD',1)),None,.15)
# Middle-wire presence (P62). TOP_G is the middle wire less Q_TOP's VSG: VGS(th) 0.8-2.0 V at 25 C (LRC LBSS84LT1G Rev.A
# p.1), widened to 0.6-2.3 V over -40..85 C (ours, about 3 mV/K); R_PRS_T/R_PRS_B halve it onto Q_LWEAK half 1, whose
# VGS(th) is 1.0-2.0 V (Diodes DS30120 Rev. 22-2 p.2), 0.7 V hot (ours). Sure on at a 4 V gate (7.5 ohm at 5 V).
KP=R('R_PRS_B')/(R('R_PRS_T')+R('R_PRS_B'))
PRES_ON=4.0/KP+2.3; PRES_OFF=.7/KP+.6
print(f'   middle wire read present above {PRES_ON:.1f} V at most, absent below {PRES_OFF:.1f} V at least')
ck('P62: an open middle wire (MID pulled to 0 V by the lower divider, 50 nA x R_MID) or a 12S-14S pack reads absent (V of margin)',PRES_OFF-IBO*RM,1.0)
ck('P62: a lower pack the direct fault may miss (below the presence level) has the 13S cutoff stop a full upper pack: 13S lowest less 21 V less the presence level (V)',UVR['13S'][0]-21.0-PRES_ON,.5)
notmet('P62: dead upper pack below the op amp\'s reach: the 10S cutoff stops a full lower pack (V of margin)',UVR['10S'][0]-(21.0+VCC_DROP+2.0),0,'soft since the R7 model correction (2026-12-09): at the stacked lowest cutoff corner (2.497 V/cell, owner-accepted) an upper pack within about 1 mV of %.3f V (0.79 V/cell, already ruined) escapes both guards with firmware stopped; with firmware the INA237 stops the battery at 26 V or more. Coordinator to confirm'%(VCC_DROP+2.0))
# G3: a two-wire 10S battery's adapter carries a stand-in for the middle wire (CONTRACT.md): Rs1 from + and Rs2 to -,
# TNPW 0.1 % like the board's, so that loaded by the board's 253.3k divider the halves are equal. No 1k in this path. The
# stop is the battery voltage at which the first stage trips, worst corner.
print(f'   G3 stand-in: a two-wire 10S battery stops at {min(stop):.2f} to {max(stop):.2f} V')
ck('G3: two-wire 10S battery: lowest stop by the weak stages (V; 2.5 V/cell = 25.0)',min(stop),25.0)
notmet('G3: two-wire 10S battery: highest stop by the weak stages below the INA237\'s lowest 10S cutoff at 2.6 V/cell (V)',INA_LO(10)-max(stop),0,'soft: the stand-in\'s own two resistors add their ratio error, so its weak stages may stop such a battery at up to %.3f V per cell; firmware sets BUVL at %.2f V per cell or more for a two-wire battery'%(max(stop)/10,math.ceil((max(stop)+.011)/(10*(1-.006))*100)/100))
flag('P62: weak-pack wiring: lower legs and the op-amp upper stage into U_CMP_MID against REF25; lower to MID_OK, upper to FAULT_N; presence and MODE14 in series onto FAULT_N',
     ref_pads['U_CMP_MID']=={'1':'MID_OK','2':'REF25','3':'MID_SNS','4':G,'5':'TOP_SNS','6':'REF25','7':'FAULT_N','8':'+5V_PRI'}
     and ref_pads['R_MID_T']=={'1':'BAT_MID_IN','2':'MID_T_A'} and ref_pads['R_MID_T2']=={'1':'MID_T_A','2':'MID_T_B'}
     and all(ref_pads[r_]=={'1':'MID_T_B','2':'MID_SNS'} for r_ in ('R_MID_T3','R_MID_T4','R_MID_T5'))
     and all(ref_pads[r_]=={'1':'MID_SNS','2':G} for r_ in ('R_MID_B','R_MID_B2','C_MID'))
     and ref_pads['U_TOP']=={'1':'TOP_G','2':'TOP_X','3':'TOP_INP','4':G,'5':G,'6':'TOP_SPARE','7':'TOP_SPARE','8':'TOP_VCC'}
     and ref_pads['R_TOP_IN']=={'1':'BAT_MID_IN','2':'TOP_INP'} and ref_pads['Q_TOP']=={'1':'TOP_GATE','2':'TOP_X','3':'TOP_SNS'}
     and ref_pads['R_TOP_GATE']=={'1':'TOP_G','2':'TOP_GATE'}
     and ref_pads['D_TOP_GS']=={'1':'TOP_GATE','2':'','3':'TOP_X'}
     and ref_pads['D_TOP_IN']=={'1':G,'2':G,'3':G,'4':'TOP_INP','5':'TOP_INP','6':'TOP_INP','7':G}
     and P['D_TOP_IN']['lcsc']=='C523797'
     and ref_pads['R_TOP_E']=={'1':'VBAT_PROT','2':'TOP_EA'} and ref_pads['R_TOP_E2']=={'1':'TOP_EA','2':'TOP_EB'}
     and all(ref_pads[r_]=={'1':'TOP_EB','2':'TOP_X'} for r_ in ('R_TOP_E3','R_TOP_E4'))
     and ref_pads['R_TOP_L']=={'1':'TOP_SNS','2':G} and ref_pads['C_TOP']=={'1':'TOP_SNS','2':G}
     and ref_pads['Q_TOPN']=={'1':'TOP_VB','2':'TOP_VCC','3':'TOP_COL'}
     and ref_pads['D_TOP_ISO']=={'1':'TOP_COL','2':'VBAT_PROT'}
     and ref_pads['D_TOP_EB']=={'1':'TOP_VB','2':'TOP_VCC'}
     and ref_pads['D_TOPS_EB']=={'1':'VBAT_PROT','2':'TOP_SWB'}
     and ref_pads['D_TOP']=={'1':'TOP_VB','2':G} and ref_pads['C_TOP_V']=={'1':'TOP_VCC','2':G}
     and ref_pads['R_TOP_BIAS']=={'1':'TOP_SWC','2':'TOP_VB'} and ref_pads['Q_TOPS']=={'1':'TOP_SWB','2':'VBAT_PROT','3':'TOP_SWC'}
     and ref_pads['Q_TOPG']=={'1':'TOP_GB','2':G,'3':'TOP_SWD'}
     and ref_pads['R_TOPG_B']=={'1':'SYS_PWR_EN','2':'TOP_GB'} and ref_pads['R_TOPG_PD']=={'1':'TOP_GB','2':G}
     and ref_pads['R_TOPS_E']=={'1':'VBAT_PROT','2':'TOP_SWB'} and ref_pads['R_TOPS_B']=={'1':'TOP_SWB','2':'TOP_SWD'}
     and ref_pads['R_PRS_T']=={'1':'TOP_G','2':'PRS_G'} and ref_pads['R_PRS_B']=={'1':'PRS_G','2':G}
     and ref_pads['Q_LWEAK']=={'1':'LW_MID','2':'PRS_G','3':'LW_MID','4':G,'5':'MODE14','6':'FAULT_N'}
     and P['U_TOP']['mpn']=='LM358BIDR' and P['Q_TOP']['mpn']=='LBSS84LT1G' and P['D_TOP']['mpn']=='BZT52C30' and P['Q_TOPG']['mpn']=='MMBT5551' and P['Q_LWEAK']['mpn']=='2N7002DW-7-F')
openitem('P62: 2.5 V/cell is Milwaukee\'s M18 cutoff as the owner reports it (2026-12-09, source pending); the packs leave the cutoff to the tool (teardown of an older XC pack, medium confidence), so these checks are the cells\' only guard')
ck('H6: middle wire present but identity wire open: a full 10S battery (42.0 V) cannot start (V below the lowest start)',UVR['14S'][2]-42.0,0)
ck('H6: 10S battery in an adapter wired for 12S/13S (needs up to this to start; a full pack is 42.0): runs only near full, harmless',UVR['13S'][3],None,42.0)
flag('H6: cutoff wiring: 12S/13S leg on without a middle wire; 14S leg on while the identity wire is open',ref_pads['R_UV_14S2']=={'1':'HS_UVLO_NODE','2':'UV_14S_B'} and all(ref_pads[r_]=={'1':'UV_14S_B','2':'UV_14S_A'} for r_ in ('R_UV_14S3','R_UV_14S4','R_UV_14S5')) and ref_pads['R_UV_14S']=={'1':'UV_14S_A','2':'UV_14S_SW'} and ref_pads['R_UV_SER']=={'1':'LOOP_SENSE','2':'UV_SER_M'} and all(ref_pads[r_]=={'1':'UV_SER_M','2':'HS_UVLO_NODE'} for r_ in ('R_UV_SER2','R_UV_SER3')) and ref_pads['Q_UV_14S']=={'1':'MODE14','2':G,'3':'UV_14S_SW'} and ref_pads['R_UV_14SB']=={'1':'HS_UVLO_NODE','2':'UV_14SB_SW'} and ref_pads['Q_UV_14SB']=={'1':'ID_OPEN','2':G,'3':'UV_14SB_SW'})
flag('H6: the middle wire is ignored while the identity wire is open',ref_pads['Q_MID_OFF']=={'1':'ID_OPEN','2':G,'3':'MID_SNS'})
flag('H6: identity input',ref_pads['J_BAT_MID']=={'1':'BAT_MID_IN','2':'BAT_ID','3':'','4':'','MP':''} and ref_pads['R_ID_PU']=={'1':'+5V_PRI','2':'BAT_ID'} and ref_pads['R_ID_G']=={'1':'BAT_ID','2':'ID_OPEN'} and ref_pads['D_IDZ']=={'1':'ID_OPEN','2':G} and ref_pads['C_ID']=={'1':'ID_OPEN','2':G})
flag('H6: no cell-count switch a person can set wrong','SW_CELLS' not in P)
_gh=lambda r:sum(k.isdigit() for k in ref_pads[r])
flag('D104: E-stop, power button and battery leads are GH plugs; the battery socket has the most pins, so the battery lead (pin 1 about 21 V) fits neither 3-pin socket nor the 5-pin link socket',
     all('JST_GH_' in P[r]['footprint'] for r in ('J_BAT_MID','J_ESTOP','J_MASTER_PWR')) and _gh('J_BAT_MID')>_gh('J_ESTOP')==_gh('J_MASTER_PWR')==3 and _gh('J_BAT_MID')!=_gh('J_LINK_SIG')
     and ref_pads['J_ESTOP']=={'1':'ARM_LOOP_B','2':'LOOP_SENSE','3':'','MP':''})
# D104 (owner 2026-12-07: "proceed with the jst gh 3 pin"): the E-stop and button leads now fit each other's socket. Button lead:
# switch pin 1 to 3, lamp pin 2 to 3. E-stop lead: contact pin 1 to 2. In J_ESTOP the button joins ARM_LOOP_B to the open pin 3 and
# its lamp hangs from LOOP_SENSE to the open pin, so the loop stays open. In J_MASTER_PWR the E-stop contact joins MASTER_CONTACT
# (idle at the master zener) to the lamp feed, which D_BTN_LED blocks, so no press is seen.
flag('D104: cross-plugging the E-stop and button leads is harmless: button 1 contact, 2 lamp through a series diode from 5 V, 3 ground; E-stop pin 3 open',
     ref_pads['J_MASTER_PWR']=={'1':'MASTER_CONTACT','2':'BTN_LED','3':G,'MP':''} and ref_pads['R_BTN_LED']=={'1':'+5V_PRI','2':'BTN_LED_A'}
     and ref_pads['D_BTN_LED']=={'1':'BTN_LED','2':'BTN_LED_A'} and sorted(q for q,d in ref_pads.items() if 'BTN_LED' in d.values())==['D_BTN_LED','J_MASTER_PWR'])
ck('H6: identity wire open: gate (V; 2N7002 turns on at up to 2.5; zener leak 5 uA at 25 C)',4.9-5e-6*(R('R_ID_PU')+R('R_ID_G')),3.5); ck('H6: identity wire on battery + at 58.8 V: gate (V; limit 20)',15.8,None,20); ck('H6: ... current pushed into the 5 V rail (mA)',1e3*(58.8-5)/R('R_ID_PU'),None,.57); ck('H6: ... heat in the pull-up (mW; 100)',1e3*(58.8-5)**2/R('R_ID_PU'),None,60)
print('-- overvoltage')
# P59: the reference over -40..85 C (REFB25, VIOB above; P62 REF3425) and each leg on the stability basis: R_OV_TOP and R_OV_BOT are 0.1 %
# thin film (2026-12-09; with the thick-film datasheet terms the low edge would fall under the 60.1 V brake peak). The ceiling is the SMDJ60CA clamps' 66.7 V
# minimum breakdown (at 25 C; lower when cold), so a sustained over-voltage is cut off before the clamps conduct. All
# controllers on VBAT_PROT are rated well above it (INA237 85 V absolute, SBOSA20A 6.1; the 82 V plug-in peak is P08's).
def ovr(x):
    v=[(2.5*(1+s_[3]*REFB25)+s_[4]*VIOB)*(1+(Rt('R_OV_TOP',s_[0])+Rt('R_OV_T2',s_[1]))/(Rt('R_OV_BOT',s_[2])+x*(1+s_[5]*RTK)))
       for s_ in itertools.product((-1,1),repeat=6)]
    return min(v),max(v)
OV14,OV10=ovr(0),ovr(R('R_OV_10S')); print(f'   over-voltage cutoff: 12S to 14S {OV14[0]:.2f} to {OV14[1]:.2f} V, 10S {OV10[0]:.2f} to {OV10[1]:.2f} V')
flag('B1-3: the 10S limit applies only before the motors start: the dual transistor shorts R_OV_10S in 12S to 14S (MODE14) or while the motors run (DONE)',ref_pads['Q_OV_14S']=={'1':G,'2':'MODE14','3':'OV_LOW','4':G,'5':'DONE','6':'OV_LOW'} and P['Q_OV_14S']['mpn']=='2N7002DW-7-F')
flag('H4, P59, P62: cutoff main legs are 0.1 % thin film, the trim and 10S legs 1 % Basic, and REF25 is the REF3425 on +5V_PRI with its capacitors',all('0.1%' in P[x]['value'] for x in('R_OV_TOP','R_OV_BOT')) and all('1%' in P[x]['value'] and P[x]['class']=='Basic' for x in('R_OV_T2','R_OV_10S')) and P['U_REF']['mpn']=='REF3425IDBVR' and ref_pads['U_REF']=={'1':G,'2':G,'3':'+5V_PRI','4':'+5V_PRI','5':'REF25','6':'REF25'} and ref_pads['C_REF']=={'1':'REF25','2':G} and ref_pads['C_REF_IN']=={'1':'+5V_PRI','2':G} and 'R_REF' not in P)
# R2 (Neon pin review, 2026-12-09): the REF3425 is stable with 0.1-10 uF on OUT (SBAS804G 6.5; ZHCSGP2A 7.3). C_REF 1 uF X5R:
# -10 % tolerance, -15 % over temperature, and DC bias at 2.5 V on a 50 V 0603 part taken as -15 % (our estimate; the maker's
# bias curve was not read). The 100 nF X7R it replaces was 90 nF at -10 %.
ck('R2: C_REF lowest effective capacitance (uF; REF3425 0.1 to 10)',C('C_REF')*.9*.85*.85*1e6,.1,10); ck('R2: C_REF highest (uF)',C('C_REF')*1.1e6,None,10)
ovn=2.5*(R('R_OV_TOP')+R('R_OV_T2')+R('R_OV_BOT'))/R('R_OV_BOT'); ck('K2: cutoff, nominal (V)',ovn,62.0,65.0); ck('J2: cutoff, lowest, accepts a full 14S pack of 58.8 V plus 0.3 V ripple (V)',OV14[0],V14LIM+.3); ck('P59: cutoff, highest, under the SMDJ60CA 66.7 V minimum breakdown (V)',OV14[1],None,66.7)
flag('H4: cutoff divider wiring; lower trip in 10S, the extra resistor shorted in the other modes',ref_pads['R_OV_TOP']=={'1':'VBAT_PROT','2':'OV_MID'} and ref_pads['R_OV_T2']=={'1':'OV_MID','2':'OV_DIV'} and ref_pads['C_OV']=={'1':'OV_DIV','2':G} and ref_pads['R_OV_BOT']=={'1':'OV_DIV','2':'OV_LOW'} and ref_pads['R_OV_10S']=={'1':'OV_LOW','2':G})
ck('G3: 10S start test refuses a full 12S battery (50.4 V)',OV10[1],None,50.4-1)
ck('G3: 10S start test accepts a full 10S battery (42.0 V) with 1 V to spare',OV10[0],43.0)
openitem(f'H6, D1a: an adapter BUILT for 10S but joined to a 12S pack below {OV10[0]:.1f} V at start is taken for 10S, as before; its cells can then fall to the 10S cutoff ({UVR["10S"][0]/12:.2f} V per cell). Above that voltage it refuses to start. The adapter must be fixed to its battery')
openitem('P59: the SMDJ60CA breakdown falls when cold (about 0.1 %/K is typical of silicon avalanche; the maker\'s coefficient is not read here). Only a pack above 58.8 V, which D34/D96 exclude, could make the clamps conduct before the cutoff')
print('-- main switch')
flag('B1-5: short-circuit formula uses the datasheet constant (TPS4811 eq. 11: 464 ohm)','+600)' not in open(f'{HERE}/sim.py').read() and 'RISCP*(1-RTK)+464' in open(f'{HERE}/sim.py').read())
Rs=R('R_SHUNT'); ri=R('R_HS_ISCP'); vmin=13.7e-6*(ri*(1-RTK)+464); vmax=17.6e-6*(ri*(1+RTK)+464)
SH=(Rs*.99*.988,Rs*1.01*1.012)   # 1 % and 200 ppm/K over 60 K (shunt datasheet)
ck('J1: short-circuit trip, lowest (A); over the highest overload trip',vmin/SH[1],145); ck('J1: short-circuit trip, highest (A; FET pulse 1200)',vmax/SH[0],None,400)
vo=11.9*R('R_HS_SET')/R('R_HS_IWRN'); io=(vo*(1-RT_('R_HS_SET'))/(1+RT_('R_HS_IWRN'))-.002)/SH[1],(vo*(1+RT_('R_HS_SET'))/(1-RT_('R_HS_IWRN'))+.002)/SH[0]; print(f'   overload trip {io[0]:.0f} to {io[1]:.0f} A, nominal {vo/Rs:.0f} (datasheet: 25 mV level within 2 mV, resistors on the stability basis)')
ck('J1: overload trip, lowest (A): 100 A must always pass, with 10 % room',io[0],110); ck('J1: overload trip, highest (A), under the 150 A main fuse',io[1],None,150); flag('J1: one overload setting, no jumper','JP_LIMIT' not in P and 'R_HS_IWRN2' not in P and sorted(q for q,d in ref_pads.items() if 'HS_IWRN' in d.values())==['R_HS_IWRN','U_HOTSWAP'] and ref_pads['R_HS_IWRN']=={'1':'HS_IWRN','2':G})
timer_refs = [r for r in P if r == 'C_HS_TMR' or r.startswith('C_HS_TMR_')]
CT = sum(C(r) for r in timer_refs)
RTM = R('R_HS_TMR')
hot_r = par(RTM * (1 - TIMER_RES_TOL), TIMER_HOT_INSULATION_OHM)
TOCL, TOCB = timer_bounds(CT, RTM)
TOCH = timer_seconds(CT * TIMER_CAP_RATIO[1], 73e-6, 1.2, hot_r)
TOC25 = timer_seconds(CT * 1.10, 73e-6, 1.2, RTM * (1 - TIMER_RES_TOL))
# TPS48111: 73 to 91 uA; fault flag at 1.03 to 1.2 V (cuts DONE through FAULT_N); chip's own turn-off at 1.112 to 1.3 V
print(f'   D42: overload wait {TOCL:.2f} to {TOCB:.2f} s with hot leakage allowance, nominal {timer_seconds(CT,82e-6,1.1,RTM):.1f} s')
flag('F3: the specified reset resistor is across every overload capacitor',
     ref_pads.get('R_HS_TMR') == {'1': 'HS_TMR', '2': G} and abs(RTM - 39e3) < 1
     and all(ref_pads[r] == {'1': 'HS_TMR', '2': G} for r in timer_refs))
ck('F3: retry charge cannot reach the 1.112 V trip level',3.3e-6*RTM*(1+TIMER_RES_TOL),None,1.112*.5)
ck('F2, F3: lowest charge current with hot leakage still reaches the 1.3 V trip level',73e-6*hot_r,1.3*1.3)
ck('D42: overload wait, shortest (s)',TOCL,1.5)
flag('D42: the overload timer uses four specified 125 C X7R capacitors',
     len(timer_refs) == 4 and all(P[r]['mpn'] == 'CL32B476KPJNNWE' for r in timer_refs))
flag('F2: no untested substitute is named for the overload capacitor; the placement rule is in the notes','C412252' not in P['C_HS_TMR']['notes'] and 'C_HS_TMR: within 15 mm of U_HOTSWAP pin 9' in NOTES)
ck('D42: shunt heat at the highest current that can last (W; 12 W part steady)',(vmax/SH[0])**2*Rs,None,12)
# C5, F6 (corrected 2026-12-07, when the board had two transistors per stage; three since P51): busiest transistor
# for currents between the overload trip and the highest short trip, held for the longest overload wait.
# layout/pdn/overload_transient.py: tab copper, board and heatsink heat storage (the datasheet's transient impedance reaches
# 0.9 x RthJC by 0.1 s, so the package stores nothing useful on this time scale); RthJC 0.35 K/W; RDS(on) 1.5 mohm max x the
# datasheet temperature factor; each stage's three share by hot RDS(on) with a 1.3x static mismatch on the busiest; package copper 0.2 J/K (estimate);
# 60 A steady start in 40 C air. Bounds: fixed 1.3x share with no package copper, and 0.5 J/K (OVERLOAD-OPTIONS.md).
import json as _json
_OT=_json.load(open(f'{HERE}/../tools/out/pdn/overload-transient/design.json'))
_IT=sorted((float(k.split()[0]),v['t175_s'] or 99.) for k,v in _OT['cases'].items())
_t175=lambda i_:float(__import__('numpy').interp(i_,[a for a,_ in _IT],[b for _,b in _IT]))
IMX=vmax/SH[0]; _TW=max(TOCH,TOCB)
_tw=lambda t: 'not within the 7 s modelled' if t>7 else f'{t:.2f} s'
print(f'   C5: busiest transistor reaches 175 C {_tw(_t175(IMX))} at the {IMX:.0f} A highest short trip, {'not within the 7 s modelled' if _t175(vmin/SH[1])>7 else f'{_t175(vmin/SH[1]):.2f} s'} at the {vmin/SH[1]:.0f} A lowest; the longest overload wait is {_TW:.2f} s. Tj at {_TW:.2f} s: '+', '.join(f"{k} {v['tj_at_s'].get('6.18','-')} C" for k,v in _OT['cases'].items()))
_np=__import__('numpy'); _TJW=sorted((float(k.split()[0]),float(_np.interp(_TW,[t for t,_,_ in v['trace']],[h for _,h,_ in v['trace']]))) for k,v in _OT['cases'].items())
ck('C5, F6: busiest transistor junction at the highest short trip after the longest overload wait (C; limit 175 C, the HYG015N10NS1TA maximum)',float(_np.interp(IMX,[a for a,_ in _TJW],[b for _,b in _TJW])),None,175.0)
openitem('C5, F6: the overload transient rests on modelled heat capacities (FR4, copper, a 34 J/K heatsink base, 0.2 J/K package copper) and a 1.3x static current share; bench: overload at the trip with a thermocouple on the busiest tab')
openitem('F2: the sheet lets the capacitor fall to 7 Mohm x uF after 1000 h at 85 C and 9.45 V, and 3.5 after 500 h wet at 6.3 V. Ours is at 0 V except in an overload. At 7 the trip is late; at 3.5 it may not come. Test the trip at service')
ck('J1: shunt heat at 100 A (W; 12 W part)',100**2*Rs,None,6)
_SR={x['ref']:x for x in rd('switch_ratings.csv')}; ICONT=float(_SR['Q_ID_1']['i_cont_a']); IBURST=100.   # D79: 60 A continuous, 100 A for 10 s (switch_ratings.csv text)
NQ={st:sorted(int(q.rsplit('_',1)[1]) for q in P if re.fullmatch(f'Q_{st}_\\d+',q)) for st in('ID','HS')}; NQT=len(NQ['ID'])
flag('D79, P51: main path has exactly 3 transistors per stage and switch_ratings.csv says 60 A continuous and 100 A for 10 s',NQ=={'ID':[1,2,3],'HS':[1,2,3]} and all(float(_SR[f'Q_{a}_{k}']['i_cont_a'])==60 and '100 A for 10 s' in _SR[f'Q_{a}_{k}']['switches'] for a in('ID','HS') for k in(1,2,3)) and not any(q in P for q in('Q_ID_4','Q_HS_4','R_ID_G4','R_HS_G4')),str(NQ))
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
ck('boost capacitor, -20 %, and 40 % lost to its 11 V bias (guess), vs all gate charge (nF; datasheet eq. 4: main 3x211 nC + precharge FET 195 nC)',(C('C_HS_BST')+C('C_HS_BST2'))*.8*.6*1e9,3*211+195); ck('boost charge time (s; 8.1 V at 80 uA) inside the shortest re-arm wait',(C('C_HS_BST')+C('C_HS_BST2'))*1.2*8.1/80e-6,None,R('R_CW_T')*C('C_WIN')*.7*math.log(2)*.8)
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
     and ref_pads['U_PCH_LIMIT'] == {'1':'WIN','2':'PCH_REF','3':'PCH_PROG','4':'PCH_TIMER',
                                    '5':G,'6':'','7':'PCH_OUT','8':'PCH_GATE',
                                    '9':'PCH_SENSE','10':'VBAT_PROT'}
     and ref_pads['R_PCH_SENSE_TOP'] == {'1':'VBAT_PROT','2':'PCH_SENSE'}
     and ref_pads['R_PCH_SENSE'] == {'1':'PCH_DRAIN','2':'PCH_SENSE'}
     and ref_pads['R_PCH_G'] == {'1':'PCH_GATE','2':'PCH_GATE_Q'})
flag('D85: TPS2490 OUT has a local 100 V negative-transient clamp',
     P['D_PCH_OUT']['mpn'] in ('BAT46W','BAT46WS') and R('R_PCH_OUT')==560
     and ref_pads['R_PCH_OUT']=={'1':'VBUS_MOTOR','2':'PCH_OUT'}
     and ref_pads['D_PCH_OUT']=={'1':'PCH_OUT','2':G})
flag('D2, D85: a stalled ramp ends at the arm window (WIN on the TPS2490 enable) or its latching fault timer; only the timer capacitors are on TIMER and only the window parts on VCW',
     sorted(q for q,d in ref_pads.items() if 'PCH_TIMER' in d.values()) == ['C_PCH_TIMER','C_PCH_TIMER_2','U_PCH_LIMIT']
     and ref_pads['C_PCH_TIMER'] == {'1':'PCH_TIMER','2':G}
     and sorted(q for q,d in ref_pads.items() if 'VCW' in d.values()) == ['C_WIN','R_CW_DIS','R_WIN_END','U_CMP_A']
     and ref_pads['Q_WIN_END']=={'1':'DONE_G','2':G,'3':'WIN_END'} and ref_pads['R_WIN_END']=={'1':'WIN_END','2':'VCW'}
     and not {'U_SOFT_CMP','R_PCH_BIAS','R_PCH_SCORE','R_PCH_STALL_PU','Q_PCH_LATCH','C_SOFT_BYP'} & P.keys())
SEQB=all(P[u]['mpn']=='LM2903BIDR' for u in('U_CMP_MID','U_CMP_A','U_CMP_B','U_CMP_C')); IBS=50e-9 if SEQB else 400e-9; CWK=.7   # input current out of one comparator pin, over temperature (TI SLCS005AH 5.6; onsemi LM393). CWK: one capacitor minimum, -30 %
flag('S1: the four start-logic comparators are LM2903B',SEQB)
# Rev B window, 555 form: 5V_PRI - R_CW_T - CW_SW - R_CW_DIS - VCW - C_WIN. Q_ARM grounds CW_SW, so C_WIN falls from its idle
# level through R_CW_DIS alone to a fixed fraction of the same rail (R_WTH_T/R_WTH_B on U_CMP_A IN2-): the rail cancels.
# Bias (0..IBS out of each comparator pin) lifts the idle level by IBS(R_CW_T+R_CW_DIS), the floor by IBS R_CW_DIS and
# the threshold by IBS (R_WTH_T || R_WTH_B). Every resistor on its own stability basis, both rails, offset either way.
flag('Rev B: the window threshold is a divider of the rail that charges C_WIN; Q_ARM discharges C_WIN through R_CW_DIS alone',
     ref_pads['U_CMP_A']['6']=='WIN_TH' and ref_pads['R_WTH_T']=={'1':'+5V_PRI','2':'WIN_TH'} and ref_pads['R_WTH_B']=={'1':'WIN_TH','2':G}
     and ref_pads['R_CW_T']=={'1':'+5V_PRI','2':'CW_SW'} and ref_pads['R_CW_DIS']=={'1':'VCW','2':'CW_SW'} and ref_pads['Q_ARM']['3']=='CW_SW')
_WC=[(v5,ib,vio,sd,st,su,sl) for v5 in (lo5,hi5) for ib in (0,IBS) for vio in (-VIOB,VIOB) for sd,st,su,sl in itertools.product((-1,1),repeat=4)]
def _wparts(sd,st,su,sl): return Rt('R_CW_DIS',sd),Rt('R_CW_T',st),Rt('R_WTH_T',su),Rt('R_WTH_B',sl)
def _win(kc,v5,ib,vio,sd,st,su,sl):   # from the idle level down to the threshold, through R_CW_DIS
    rd,rt,ru,rl=_wparts(sd,st,su,sl); top=v5+ib*(rd+rt); floor=ib*rd; th=v5*rl/(ru+rl)+ib*ru*rl/(ru+rl)+vio
    return rd*C('C_WIN')*kc*math.log((top-floor)/(th-floor))
def _rearm(kc,v5,ib,vio,sd,st,su,sl):   # disarmed, from empty back up to the threshold through R_CW_T + R_CW_DIS
    rd,rt,ru,rl=_wparts(sd,st,su,sl); top=v5+ib*(rd+rt); th=v5*rl/(ru+rl)+ib*ru*rl/(ru+rl)+vio
    return -(rd+rt)*C('C_WIN')*kc*math.log(1-th/top)
ck('C2: wait before the window can re-open: every rail, bias, offset and resistor corner, capacitor -30 % (s)',min(_rearm(CWK,*c) for c in _WC),3)
_s=open(f'{HERE}/sim.py').read(); flag('C2: the simulation uses the same capacitor minimum and input current',"CWMIN=.7" in _s and 'IBS=' in _s and 'b>=slow*1e3' in _s)
tw_min=min(_win(CWK,*c) for c in _WC); TWMAX=max(_win(1.2,*c) for c in _WC)
_wn=dict(val=lambda r_:R(r_) if r_.startswith('R_') else C(r_),math=math,itertools=itertools,RTK=RTK,P=P,IBS=IBS,VIOB=VIOB,CWMIN=CWK,LO5=lo5,HI5=hi5); exec(re.search(r'^_rt=.*$',_s,re.M)[0],_wn); exec(re.search(r'^def winT\(.*$',_s,re.M)[0],_wn); exec(re.search(r'^win=.*$',_s,re.M)[0],_wn)
flag('Round 12 review, rev B: sim.py computes the same shortest and longest window from its own formula (capacitor -30/+20 %, all corners)',
     abs(_wn['win'][0]-tw_min)<1e-9 and abs(_wn['win'][1]-TWMAX)<1e-9)
print(f'   longest precharge window {TWMAX*1e3:.0f} ms, shortest {tw_min*1e3:.2f} ms')
sense_network = tuple(R(r) for r in ('R_PCH_CS','R_PCH_SENSE_TOP','R_PCH_SENSE'))
i_lo, i_nom, i_hi = regulated_current(*sense_network)
pch_peak, pch_energy, pch_i2t, pch_i2t_limit, pch_width = failed_fet_pulse(*sense_network)
normal_junction, hot_soa, edge_time = power_limits(i_hi, sense_network[0], C_MAX)
# Rev B: the TPS2490 limits power above about 40 V across Q_PCH (SLVS503F eq. 2; PROG on VREF); the slowest ramp takes
# its -32 % corner (VCL 17 of 25 mV, the only published accuracy) with every other part at its slow end
_cs=sense_corner('slow',*sense_network,R('R_PCH_PROG')); _cf=sense_corner('fast',*sense_network,R('R_PCH_PROG'))
slow_ramp = max(ramp_limited(v_,C_MAX,ACTUATOR_IDLE_A,_cs) for v_ in (30,42,V_MAX))
print(f'   slowest ramp {slow_ramp:.2f} s (constant-current model {ramp_duration(V_MAX,C_MAX,ACTUATOR_IDLE_A,i_lo):.2f} s); shorted rail from 48 V draws {short_current(_cs,48):.2f} A at the slow corner, {short_current(sense_corner("typ",*sense_network,R("R_PCH_PROG")),48):.2f} typical')
fault_short, fault_long = fault_timer_s(C('C_PCH_TIMER')+C('C_PCH_TIMER_2'))
t_short = min(TWMAX, fault_long)   # a shorted rail: the window or the fault timer, whichever ends first
short_soa, short_junction, short_energy = short_limits(i_hi, t_short)
print(f'   precharge current {i_lo:.3f} / {i_nom:.3f} / {i_hi:.3f} A; TPS2490 fault timer {fault_short:.2f} to {fault_long:.2f} s')
print(f'   shorted rail: Q_PCH at {i_hi:.2f} A for up to {t_short:.2f} s, {short_energy:.0f} J per try '
      f'(about {short_energy/67:.1f} K on the 67 J/K heatsink and board, layout/pdn/NOTES.md)')
ck('D85: high-current normal edge duration (s)', edge_time, None, .010)
ck(f'D85: slowest 5.32 mF ramp at 0.48 A standby, power limit at -32 % (s; our arm allowance {ARM_LIMIT_S} s, POWER-SEQUENCE.md)', slow_ramp,
   None, min(ARM_LIMIT_S,tw_min))
# About 1.2x was asked for margin over the extrapolated -32 % power-limit corner, itself uncertain by more than the 1 %
# floor below; 300k (Basic) gives 1.198, the next E24 value 330k gives 1.35x but a 4.2 s shorted-rail window
ck('D85, rev B: shortest arm window over the slowest normal ramp (x; about 1.2)', tw_min/slow_ramp, 1.19)
ck('D85: shortest TPS2490 fault time over the slowest normal ramp (x)', fault_short/slow_ramp, 1.2)
flag('D85, rev B: the timer is two 22 uF X5R in parallel on PCH_TIMER', ref_pads['C_PCH_TIMER_2']=={'1':'PCH_TIMER','2':G} and P['C_PCH_TIMER_2']['lcsc']==P['C_PCH_TIMER']['lcsc'])
# Repeated failed tries into a shorted rail: each puts up to short_energy into Q_PCH's heatsink and board (67 J/K,
# about 1.8 K/W to air; layout/pdn/NOTES.md). From the 51.4 C bay ceiling, count the tries before the heatsink reaches
# the 90 C case every SOA figure here assumes, with no cooling between them (the re-arm wait is 3 s or more).
_tries=int((90-51.4)*67/short_energy)
ck('D85, rev B: back-to-back failed tries into a shorted rail before the heatsink reaches 90 C from 51.4 C air, no cooling (count)',_tries,5)
openitem(f'D85, rev B: a person can retry a failed precharge every {TWMAX+3:.1f} s at the soonest. {_tries} back-to-back tries into a shorted rail heat the heatsink to the 90 C case the SOA figures assume; continuous retries would settle near {51.4+short_energy/(TWMAX+3)*1.8:.0f} C. Firmware: after three failed precharges, refuse to arm for 2 minutes (the heatsink time constant)')
ck('D2, D85: shorted rail, hot DC SOA margin of Q_PCH at the highest current for the whole window (x)', short_soa, 1.15)
ck('D85: normal-ramp junction upper bound (C)',normal_junction,None,150)
ck('D2, D85: shorted-rail junction upper bound, DC (C)',short_junction,None,150)
ck('D85: normal-ramp hot SOA margin',hot_soa,1.15)
flag('D85: modelled failed-short pulse applies to the selected Vishay element',
     P['R_PCH_CS']['mpn']=='PAC500001008FAC000' and sense_network==(1,47,1000))
ck('D85: failed-short Q_PCH, shunt pulse integral at 90 C (A2s)',pch_i2t,None,pch_i2t_limit)
ck('D85: failed-short divider resistor peak at full pack voltage (W)',
   V_MAX**2/(sense_network[2]*.983),None,4)
openitem('D85: bench check motor capacitance, standby draw, 90 C ramp and the shorted-rail window end. Inspect the upright resistor lead forming and body clearance.')
openitem(f'D85: each try into a shorted rail puts up to {short_energy:.0f} J into Q_PCH and its heatsink; the supervisor must not re-arm by itself after a failed precharge (POWER-SEQUENCE.md)')
openitem('FET heat figures use one FET carrying all the current and a modeled short; bench test it')
print('-- gates')
print('-- chopper')
# P59: the primary trigger senses VBUS_MOTOR - VBAT_RAW (Q_BK/Q_BKC matched pairs, Q_BK_SINK, R_BK_*); the fixed level
# (R_CB_* over REF_CHOP, now an LM4040A on VCHOP) is a backup above 60 V. Both pull CHOP_N low through U_CHOP_COMP.
# Trigger band from sim/circuits/revb (closed form 0.661-0.943 V, ngspice 0.664-0.964 V over -40..85 C, 26-58.8 V packs,
# gain and matching corners, resistors on the stability basis); release at least 0.27 V above the pack; hysteresis 0.28-0.43 V. This file checks the wiring and the arithmetic
# that sets the band's centre and the backup level.
DV_ON=(0.661,0.964); DV_OFF_MIN=0.268   # sim/circuits/revb/REPORT.md, closed form and ngspice together
VIO=.004; IBI=50e-9   # LM2903B over temperature (TI SLCS005AH 5.6)
ion=2.5/R('R_BK_L')+2.5/R('R_BK_HYS'); dvn=ion*R('R_BK_E')
print(f'   relative trigger: {ion*1e3:.2f} mA at the trip, {dvn:.3f} V across R_BK_E (nominal, before base currents and VBE terms)')
ck('P59: relative trigger centre from R_BK_E x output current (V; 0.6-0.85: room for 0.3 V of hysteresis above the 0.24 V release floor, under the 60 V rail peak)',dvn,.6,.85)
ck('P59: sink current matches the output current at the trip (ratio; 0.8-1.2 keeps the VBE term small)',(2.5-.56)/R('R_BK_S')/ion,.8,1.2)
ck('P59: hysteresis from the driver, nominal (V; 0.25 or more keeps the chopper rate near rev A, P55 heat; release stays at least 0.24 V above the pack)',14.3/R('R_BK_HYS')*R('R_BK_E'),.25,.4)
ck('P59: lowest release above the pack (V; 0.24)',DV_OFF_MIN,.24)
ck('P59: brake starts at a full 14S pack by, worst parts (V; rev A worst 59.92, P54)',V14LIM+DV_ON[1],None,59.92)
ck('P59: brake never on at a full 14S pack plus 0.3 V ripple (V above the pack)',DV_ON[0],.3)
ck('P59: cascode headroom at a 26 V pack: collector resistor drop plus 2.5 V under the pair base (V)',26-.75-.65-(2.5+ion*1.06*R('R_BK_C')*(1+RTK)),.3)
ck('P59: sink heat at 58.8 V (mW; MMBT5551 117 mW at 85 C, onsemi 225 mW less 1.8 mW/K)',58.8*(2.5-.45)/(R('R_BK_S')*(1-RTK))*1e3,None,80)
ck('P59: collector resistor heat, pack absent and brake failed at 60 V (W; 1206 0.25 W)',(60/(R('R_BK_C')+R('R_BK_L')))**2*R('R_BK_C'),None,.25)
ck('P59: BK_OUT at a 97 V clamp peak (V; LM2903B inputs 38 V, SLCS005AH 5.1)',97*R('R_BK_L')/(R('R_BK_C')+R('R_BK_L')),None,30)
flag('P59: relative trigger wiring (matched pairs, sink, input filters, blockers, holds)',
     ref_pads['Q_BK']=={'1':'BK_B','2':'BK_B','3':'BK_B','4':'BK_K','5':'BK_E2','6':'BK_E1'}
     and ref_pads['Q_BKC']=={'1':'BK_X','2':'BK_X','3':'BK_X','4':'BK_C','5':'BK_K','6':'BK_B'}
     and ref_pads['Q_BK_SINK']=={'1':'REF_CHOP','2':'BK_S','3':'BK_X'} and ref_pads['R_BK_S']=={'1':'BK_S','2':G}
     and ref_pads['R_BK_FR']=={'1':'VBAT_RAW','2':'BK_RAWF'} and ref_pads['C_BK_FR']=={'1':'BK_RAWF','2':G}
     and ref_pads['R_BK_FB']=={'1':'VBUS_MOTOR','2':'BK_BUSF'} and ref_pads['C_BK_FB']=={'1':'BK_BUSF','2':G}
     and ref_pads['D_BK_RAW']=={'1':'BK_E1','2':'BK_RAWF'} and ref_pads['D_BK_BUS']=={'1':'BK_N2','2':'BK_BUSF'}
     and ref_pads['R_BK_E']=={'1':'BK_N2','2':'BK_E2'} and ref_pads['R_BK_K1']=={'1':'BK_E1','2':'BK_B'} and ref_pads['R_BK_K2']=={'1':'BK_N2','2':'BK_B'}
     and ref_pads['R_BK_C']=={'1':'BK_C','2':'BK_OUT'} and ref_pads['R_BK_L']=={'1':'BK_OUT','2':G} and ref_pads['C_BK']=={'1':'BK_OUT','2':G}
     and ref_pads['R_BK_HYS']=={'1':'CHOP_DRV_OUT','2':'BK_OUT'} and P['Q_BK']['mpn']==P['Q_BKC']['mpn']=='DMMT5401-7-F'
     and P['D_BK_RAW']['lcsc']==P['D_BK_BUS']['lcsc'])
flag('J2: brake wiring: either comparator half pulls CHOP_N low; the driver inverts it; hysteresis comes from the driver output',{k:v for k,v in ref_pads['U_CHOP_COMP'].items()}=={'1':'CHOP_N','2':'BK_OUT','3':'REF_CHOP','4':G,'5':'REF_CHOP','6':'VBUS_SNS','7':'CHOP_N','8':'VCHOP'} and ref_pads['U_CHOP_DRV']=={'1':'VCHOP','2':G,'3':'VCHOP','4':'CHOP_N','5':'CHOP_DRV_OUT'} and ref_pads['R_CHOP_HYS_2']=={'1':'CHOP_DRV_OUT','2':'CHOP_HYS_M'} and ref_pads['R_CHOP_HYS']=={'1':'CHOP_HYS_M','2':'VBUS_SNS'} and ref_pads['R_CHOP_PULLUP']=={'1':'VCHOP','2':'CHOP_N'} and sorted(q for q,d in ref_pads.items() if 'CHOP_N' in d.values())==['R_CHOP_PULLUP','U_CHOP_COMP','U_CHOP_DRV'])
flag('J2, P59: backup level reference (LM4040A fed from VCHOP) and divider',P['U_CHOP_REF']['mpn']=='LM4040AIM3X-2.5/NOPB' and ref_pads['U_CHOP_REF']=={'1':'REF_CHOP','2':G,'3':''} and ref_pads['R_CHOP_REF']=={'1':'VCHOP','2':'REF_CHOP'} and ref_pads['C_CHOP_REF']=={'1':'REF_CHOP','2':G} and ref_pads['R_CB_T1']=={'1':'VBUS_MOTOR','2':'CB_A'} and ref_pads['R_CB_T2']=={'1':'CB_A','2':'VBUS_SNS'} and ref_pads['R_CB_B']=={'1':'VBUS_SNS','2':G})
tb=R('R_CB_T1')+R('R_CB_T2'); HB=R('R_CHOP_HYS'); bb=par(R('R_CB_B'),HB)
FX=[(2.5*(1+d*REFB)+d*VIO-(2*IBI*par(tb,bb) if d<0 else 0))*(1+(Rt('R_CB_T1',a)+Rt('R_CB_T2',b))/par(Rt('R_CB_B',c_),HB*(1+e*RTK))) for a,b,c_,d,e in itertools.product((-1,1),repeat=5)]   # R_CB_T1, R_CB_B 0.1 % thin film (2026-12-09)
FXL,FXH=min(FX),max(FX); FXN=2.5*(1+tb/bb); print(f'   backup level {FXL:.2f} to {FXH:.2f} V, nominal {FXN:.2f}')
hys_max=(15.8-.7)*(Rt('R_CB_T1',1)+Rt('R_CB_T2',1))/(HB*(1-RTK))
ck('J2, P59: backup level never on at a full 14S pack after its hysteresis (V)',FXL-hys_max,V14LIM)
ck('K2, P59: the relative trigger always starts before the cutoff at a full 14S pack, worst parts (V between)',OV14[0]-(V14LIM+DV_ON[1]),.5)
openitem(f'P59: the backup level ({FXL:.2f} to {FXH:.2f} V) and the cutoff ({OV14[0]:.2f} to {OV14[1]:.2f} V) overlap; if the relative trigger fails, either may act first. The cutoff opens Q_HS, but returned energy still reaches VBAT_PROT through its body diode, so the backup brake still ends the rise')
ck('P59: LM4040A current at VCHOP 13.1-15.8 V less the sink base current (mA; 0.065 minimum over temperature, 15 maximum)',(13.1-2.52)/(R('R_CHOP_REF')*(1+RTK))*1e3-.02,.065,15)
ck('P59: ... highest (mA)',(15.8-2.48)/(R('R_CHOP_REF')*(1-RTK))*1e3,None,15)
ck('K2: 10S: the brake starts before the 10S cutoff at a full 42 V pack (V between)',OV10[0]-(42+DV_ON[1]),.1)
flag('J2: fast brake bypass lies across the diode cathode rail after the fuse and power ground',
     all(ref_pads[f'C_BRAKE_HF_{i}']=={'1':'BRAKE_POS','2':G}
         and C(f'C_BRAKE_HF_{i}')>=4.7e-6 and '100V X7R' in P[f'C_BRAKE_HF_{i}']['value']
         for i in (1,2)) and ref_pads['D_BRAKE_FREEWHEEL']['2']=='BRAKE_POS'
     and set(ref_pads['XF_BRAKE_2'].values())=={'BRAKE_POS'})
flag('J2: brake light and expander input follow the driver output',ref_pads['Q_LED_CHOP']=={'1':'CHOP_DRV_OUT','2':G,'3':'CHOP_LED_SINK'} and sorted(q for q,d in ref_pads.items() if 'CHOP_LED_SINK' in d.values())==['LED_CHOP','Q_LED_CHOP','R_CHOP_LEDPU','U_PDN_IO_EXP'])
ck('J2: comparator sink current at 15.8 V (mA; 0.4 V is promised at 4 mA)',15.8/R('R_CHOP_PULLUP')*1e3,None,4)
openitem(f'J2: the tolerance of the motors own 60.0 V trip is not published; a motor that reads 1 % high trips at 59.4 V; our brake starts by {V14LIM+DV_ON[1]:.2f} V at a full 14S pack')
openitem(f'J2: 10S: the brake holds {42.5/2.2:.0f} A at a full 42 V pack; more returned current lifts the rail past that. The 10S cutoff ({OV10[0]:.1f} to {OV10[1]:.1f} V) is off while the motors run (B1-3), so the rail can reach the 60 V motor trip')
openitem(f"J2: the surge clamps ({P['D_TVS_IN_1']['mpn']}, 66.7 V or more) cannot act below 60 V; they protect this board only")
openitem(f'J4: the brake resistor takes {59.4/2.2:.0f} A at 59.4 V (2.2 ohm). If the motors push back more than that, the rail rises, the motors trip themselves at 60 V and the board cutoff follows. Nothing on this board limits returned current')
ck('brake current at 2.2 ohm and 60 V (A; transistor, terminal 32)',60/2.2,None,30)
ck('brake fuse 30 A x0.75 vs current at 42 V/2.2 ohm',30*.75-42/2.2,0)
Vz_=15.8; ck('chopper supply for the gate (V)',Vz_-.7,10,18)
_RVZ=('R_VZ','R_VZ2'); flag('B1-8: chopper zener feed is two 1206 resistors in series (VBUS_MOTOR, VZ_MID, VCHOP_Z)',ref_pads['R_VZ']=={'1':'VBUS_MOTOR','2':'VZ_MID'} and ref_pads['R_VZ2']=={'1':'VZ_MID','2':'VCHOP_Z'} and all(P[r_]['footprint'].endswith('1206_3216Metric') for r_ in _RVZ))
for r_ in _RVZ: ck(f'B1-8: chopper supply resistor {r_} heat at 60 V (W) as part of its 0.25 W',((60-15)/sum(R(x) for x in _RVZ))**2*R(r_)/.25,None,.6); ck(f'B1-8: {r_} voltage at 60 V (V; 200 V part)',(60-15)*R(r_)/sum(R(x) for x in _RVZ),None,200)
ck('B1-8: bleed resistor heat at 60 V, each (W; 1 W part, 0.6 W allowed)',60**2/R('R_BLEED_1'),None,.6)
# P54: BCP56-16, 80 V VCEO, 1.33 W at 25 C on SOT-223 (PZTA42 before: 300 V, 1.5 W); sim.py checks its heat at the brake rate
VCHOP_Q={'PZTA42T1G':(300,1.5),'BCP56-16':(80,1.33)}[P['Q_VCHOP']['mpn']]
ck('B1-2: chopper supply transistor VCE at the hot clamp knee, 81.1 V less 14.3 V (x VCEO; D3 margin)',VCHOP_Q[0]/(81.1-14.3),1.1)
flag('Brake margin uses the modelled switch (HYG015N10NS1TA since P55, brake_edge.py) and freewheel diode',
     P['Q_CHOP']['mpn'] == 'HYG015N10NS1TA'
     and P['D_BRAKE_FREEWHEEL']['lcsc'] == 'C3874016'
     and ref_pads['Q_CHOP'] == {'1': 'CHOPPER_GATE', '2': G, '3': 'BRAKE_DRAIN'}
     and ref_pads['D_BRAKE_FREEWHEEL'] == {'1': 'BRAKE_DRAIN', '2': 'BRAKE_POS', '3': 'BRAKE_DRAIN'})
flag('Brake: one 1206 0.25 W 20 Ω gate resistor (CHOP_DRV_OUT to CHOPPER_GATE; P55)',
     P['R_CHOP_G']['footprint'].endswith('R_1206_3216Metric') and '0.25W' in P['R_CHOP_G']['value'] and R('R_CHOP_G')==20
     and ref_pads['R_CHOP_G']=={'1':'CHOP_DRV_OUT','2':'CHOPPER_GATE'}
     and not any(r in P for r in ('R_CHOP_G_A','R_CHOP_G_B')))
# Gate drive heat: all of the gate charge energy (175 nC at 14.3 V) at the 34.3 kHz chopper bound (P35) is put in the
# external resistor, none in the driver or the internal gate resistance. Thick film 1206, 0.25 W to 70 C and to zero
# at 155 C (UNI-ROYAL), at the 108.2 C site (report-4). The 10 ohm alone (6.67 ohm with the 20 ohm pair until
# 2026-12-07) gives slower edges: lower drain peak, more switching loss; sim.py checks both against their limits.
_pg=GATE_CHARGE_C*14.3*BRAKE_RATE_MAX_HZ   # the 34.3 kHz of P35 predates D88's choke; sim.py holds the rate under BRAKE_RATE_MAX_HZ
_rate=.25*(155-108.2)/(155-70)
ck('Brake: R_CHOP_G heat at the chopper bound against its derated 0.25 W (x; D3 margin over the worst case)',_rate/_pg,1.2)
ck('Brake: gate energy per edge in R_CHOP_G (uJ; 2 was our figure for the 175 nC part; no pulse curve read for the 1206)',.5*GATE_CHARGE_C*14.3*1e6,None,5)
flag('Brake: stable sense filter capacitance and wiring',
     abs(C('C_CB') - 660e-12) < 1e-15 and all(P[r_]['mpn']=='CL10C331JB8NNNC' and set(ref_pads[r_].values())=={'VBUS_SNS',G} for r_ in ('C_CB','C_CB_2')))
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
    fitted_breakout = {p['ref']:p for p in rd('breakout6/parts.csv')}
    breakout_reservoirs = {'C_BRK_BULK': ('VBUS_MOTOR', 220), 'C_BRK_BULK_2': ('VBUS_MOTOR', 22)}
    breakout_reservoirs.update({f'C_OUT_{i}': (f'VBUS_X30_{i}', 22) for i in range(1, d88.OUTLET_COUNT + 1)})
    breakout_pads = {(r['ref'], r['pad']): r['net'] for r in rd('breakout6/netlist.csv')}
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
_simdv=re.search(r'^DV_ON=\(([\d.]+),([\d.]+),([\d.]+)\)',open(f'{HERE}/sim.py').read(),re.M)
ck('B1-2, P59: the sim uses the highest relative trigger (V difference)',abs(DV_ON[1]-float(_simdv[3])),None,.001)
# F02 (P59): a reversed battery reaches the brake stage only through D_BK_RAW, which blocks it (1N4148W 75 V; 58.8 V
# reverse, ngspice sim/circuits/revb brake-faults); no comparator input connects to VBAT_RAW any more.
flag('F02, P59: no comparator input sees VBAT_RAW; the pack side enters through the blocking diode',ref_pads['D_BK_RAW']['2']=='BK_RAWF' and not any(n_['net']=='VBAT_RAW' for n_ in nets if n_['ref'].startswith('U_CMP') or n_['ref']=='U_CHOP_COMP'))
# Neon pin review (2026-12-09). R1a: TI's D1 (LM5050-1 SNVS629F Fig. 31 p.20) from the IC ground to IN, so a reversed
# battery charges C_ID_VS (0.59 A for 10 us through R_ID_VS) and biases the IC around it, not through it; 100 V, since
# VBAT_RAW reaches the 96.8 V input clamp. R4b: Q_VCHOP's emitter-base clamp (BCP56-16 V_EBO 5 V) for a bus that falls
# faster than C_VCHOP when a loaded E-stop or trip collapses VBUS.
flag('R1a: D_ID_IN anode on the LM5050 ground (ID_GND), cathode on its IN (VBAT_RAW), 100 V Schottky',ref_pads.get('D_ID_IN')=={'1':'VBAT_RAW','2':'ID_GND'} and ref_pads['U_IDEAL_DIODE']['4']=='VBAT_RAW' and ref_pads['U_IDEAL_DIODE']['2']=='ID_GND' and P['D_ID_IN']['mpn'] in ('BAT46W','SS210'))
ck('R1a: D_ID_IN reverse voltage in use, the input clamp at 31 A (V; BAT46W 100)',96.8,None,100)
ck('R1a: reversed-battery charge pulse through D_ID_IN (A; BAT46W IFSM 0.75 at 8.3 ms, the pulse lasts 10 us)',58.8/R('R_ID_VS'),None,.75)
flag('R4b: D_VCHOP_EB anode on Q_VCHOP emitter (VCHOP), cathode on its base (VCHOP_Z)',ref_pads.get('D_VCHOP_EB')=={'1':'VCHOP_Z','2':'VCHOP'} and ref_pads['Q_VCHOP']['1']=='VCHOP_Z' and ref_pads['Q_VCHOP']['3']=='VCHOP')
ck('R4b: D_VCHOP_EB peak while C_VCHOP follows a 60 A collapse into 5.3 mF (A; 1N4148W IFSM 1 at 1 ms)',C('C_VCHOP')*60/5.3e-3,None,1.0)
print('-- local 5 V regulator and link supply')
print(f'   5 V rail (lo5, hi5 above): {lo5:.3f} to {hi5:.3f} V on the stability basis; FB ripple {RIP5[0]*1e3:.0f} to {RIP5[1]*1e3:.0f} mV p-p')
ck('R3: 5 V rail high, under the INA237 VS and TCA9534 VCC absolute maximum (V; 6.0, SBOSA20A 6.1, SCPS197D 6.1)',hi5,None,6.0)
notmet('R3: 5 V rail high, margin under the INA237 and TCA9534 recommended 5.5 V (V)',5.5-hi5,0,'soft: above 5.5 V their parametrics are not guaranteed (no damage below 6.0); reached only with every term at its limit, including the full rated-load life shift. Owner accepted 2026-12-09 (P63)')
LOCAL5=65+1e3*(hi5-1.8)/R('R_LED_5V')+.9   # local logic, 5 V indicator and battery monitor
ck('LM5017 on-time at 58.8 V (ns, min 100)',9e-11*R('R_RON')/58.8*1e9,100)
ck('LM5017 inductor peak at 0.6 A, 100 uH (A)',.6+(5.06*(1-5.06/58.8)/(100e-6*5.06/(9e-11*R('R_RON')))/2),None,1.3)
print('-- AUX feed and link to board 2')
_link={**{'P'+n['pad']:n['net'] for n in nets if n['ref']=='J_LINK_PWR'},**{'S'+n['pad']:n['net'] for n in nets if n['ref']=='J_LINK_SIG' and n['pad']!='MP'}}   # D102: P = XT30(2+2), S = GH 5
ck('F_AUX at 28 V, all 12 V loads at the 25 A supply limit, 93 %, plus the 5 V supply (A; 15 A usable on the 20 A blade, D72)',25*12/.93/28+3/28,None,.75*20)
RL5=[R(f'R_LINK5_{k}') for k in (1,2,3,4)]; R5=(RL5[0]+RL5[1])*(RL5[2]+RL5[3])/sum(RL5)
flag('5 V wire to board 2 goes through the four resistors only',all(ref_pads[f'R_LINK5_{k}']==d for k,d in ((1,{'1':'+5V_PRI','2':'LINK5_M1'}),(2,{'1':'LINK5_M1','2':'+5V_LINK'}),(3,{'1':'+5V_PRI','2':'LINK5_M2'}),(4,{'1':'LINK5_M2','2':'+5V_LINK'}))) and sorted(q for q,d in ref_pads.items() if '+5V_LINK' in d.values())==['J_LINK_SIG','R_LINK5_2','R_LINK5_4','R_PDN_PRI_SCL_PU','R_PDN_PRI_SDA_PU'])
ck('5 V wire shorted to ground: heat in each resistor (W; 0603 limit 0.1)',((hi5)/(R5*(1-RTK))/2)**2*100*1.01,None,.1)
ck('5 V link wire shorted: motor-side 5 V supply load (mA; 600 mA supply)',hi5/(R5*(1-RTK))*1e3+LOCAL5,None,600)
LINK_I=4.7e-3; PU=2*hi5/4700   # retained interface load allowance, with both bus lines held low
V5L=lo5-(LINK_I+PU)*R5*(1+RTK); ck('5 V at the board 2 interface (V; minimum 3.0)',V5L,3.0); ck('bus high level for the TCA9534 (0.7 x its supply)',(lo5-LINK_I*R5*(1+RTK))-.7*lo5,0.2)
flag('Both I2C pull-ups use the resistor-fed link 5 V',ref_pads['R_PDN_PRI_SDA_PU']['1']==ref_pads['R_PDN_PRI_SCL_PU']['1']=='+5V_LINK')
CB=.5*100+10*5+3+20; ck('I2C rise time over 0.5 m of cable (ns; 1000 at 100 kHz; not enough for 400 kHz)',.8473*4700*1.01*CB*1e-12*1e9,None,1000)
openitem('I2C to the sensors must run at 100 kHz: the cable makes 400 kHz too slow')
flag('link in the arm loop, after the zener and before the arm switch',ref_pads['SW_ONBOARD_ARM']['1']=='ESTOP_LOOP_L' and ref_pads['R_LOOP_2']['2']=='ESTOP_LOOP_A' and ref_pads['D_LOOP']['1']=='ESTOP_LOOP_A' and _link['P4']=='ESTOP_LOOP_A' and _link['P3']=='ESTOP_LOOP_L' and sorted(q for q,d in ref_pads.items() if 'ESTOP_LOOP_L' in d.values())==['J_LINK_PWR','SW_ONBOARD_ARM'])
flag('5 V lost turns the motors off (S3): pair wired gate to 5 V, pull-up from MASTER_SRC, drain on DONE',ref_pads.get('Q_V5_OK')=={'1':'+5V_PRI','2':G,'3':'V5_KILL'} and ref_pads.get('Q_V5_KILL')=={'1':'V5_KILL','2':G,'3':'DONE'} and ref_pads.get('R_V5_KILL')=={'1':'MASTER_SRC','2':'V5_KILL'})
# AUX_EN drives the high-side buck enable on board 2.
flag('D85: SYS_PWR_EN feeds the 12 V supply through the held high-side switch',ref_pads.get('Q_OFF_HOLD')=={'1':'OFF_HOLD_BASE','2':'MASTER_SRC','3':'SYS_PWR_EN'} and ref_pads.get('R_AUX_EN')=={'1':'SYS_PWR_EN','2':'AUX_EN'} and ref_pads.get('D_AUX_OFF')=={'1':'SYS_PWR_EN','2':'AUX_EN'} and _link['S1']=='AUX_EN')
flag('G6: only these parts touch AUX_EN',sorted(q for q,d in ref_pads.items() if 'AUX_EN' in d.values())==['D_AUX_OFF','J_LINK_SIG','R_AUX_EN'])
flag('G6: software can cut 12 V only while the motors are off: DONE pulls the request down',ref_pads.get('Q_PCOFF')=={'1':'PC_OFF_G','2':G,'3':'SYS_PWR_EN'} and ref_pads.get('Q_PCOFF_BLK')=={'1':'DONE','2':G,'3':'PC_OFF_G'} and ref_pads.get('R_PCOFF_S')=={'1':'PC_OFF','2':'PC_OFF_G'} and ref_pads.get('R_PCOFF_PD')=={'1':'PC_OFF_G','2':G})
ck('G6: blocked request, gate voltage (V; 2N7002 turns on at 1.0)',hi5*8/(R('R_PCOFF_S')*(1-RTK)+8),None,.5); ck('G6: allowed request, gate voltage (V; 2N7002 fully on 2.5)',lo5*R('R_PCOFF_PD')/(R('R_PCOFF_S')+R('R_PCOFF_PD')),4)
x_=ref_pads['U_PDN_IO_EXP']; flag('G6, D85: expander at 0x21 has reset inhibit on P0, latch clear on P4 and pressed-high button on P6',P['U_PDN_IO_EXP']['mpn']=='TCA9534PWR' and (x_['1'],x_['2'],x_['3'])==('+5V_PRI',G,G) and (x_['4'],x_['5'],x_['6'],x_['7'],x_['9'],x_['10'])==('PDN_SOFT_DISARM_GATE','CHOP_LED_SINK','DONE_SNS','FAULT_N','PC_OFF','MODE14') and (x_['11'],x_['12'],x_['8'],x_['16'])==('BUTTON_PRESSED',G,G,'+5V_PRI') and ref_pads['R_SOFT_DISARM_PU']=={'1':'PDN_SOFT_DISARM_GATE','2':'+5V_PRI'})
flag('D85: the 10 kΩ reset pull-up asserts the hardware FAULT_N clamp',
     R('R_SOFT_DISARM_PU')==10e3 and ref_pads['Q_SOFT_DISARM']=={'1':'PDN_SOFT_DISARM_GATE','2':G,'3':'FAULT_N'})
v5 = '+5V_PRI'
def pinout(ref, *nets):
    return ref_pads.get(ref) == {str(i):net for i,net in enumerate(nets,1)}
flag('D91: external button starts the high-side latch only on the falling edge; service OFF grounds SYS',
     ref_pads['J_MASTER_PWR']['1']=='MASTER_CONTACT' and ref_pads['J_MASTER_PWR']['3']==G
     and ref_pads['SW_ONBOARD_MASTER_PWR']=={'1':'','2':'SYS_PWR_EN','3':G,'SH':G}
     and pinout('R_OFF_RESET','MASTER_CONTACT','BUTTON_SENSE')
     and pinout('C_BTN_EDGE','BUTTON_SENSE','BUTTON_EDGE')
     and pinout('R_BTN_BIAS','MASTER_SRC','BUTTON_SENSE')
     and pinout('R_OFF_PULL','MASTER_SRC','BUTTON_EDGE')
     and pinout('R_OFF_GATE','MASTER_SRC','OFF_HOLD_BASE') and pinout('R_OFF_BASE','OFF_HOLD_BASE','OFF_HOLD_GATE')
     and pinout('D_OFF_EDGE','BUTTON_EDGE','OFF_HOLD_GATE') and pinout('D_OFF_HELD','BUTTON_HOLD_N','OFF_HOLD_GATE')
     and P['Q_OFF_HOLD']['mpn']=='MMBT5401')
flag('D91: contact level shifter and release filter drive the expander input',
     pinout('Q_OFF_SENSE',G,'BUTTON_SENSE','BUTTON_DIS',G,'BUTTON_SENSE','BUTTON_PRESSED')
     and pinout('R_OFF_P6',v5,'BUTTON_PRESSED') and pinout('C_BTN_FILTER','BUTTON_PRESSED',G))
flag('D91: long-press comparator clears the self-hold feedback; regulators and motor enable follow SYS',
     P['U_OFF_CMP']['mpn']=='LM2903BIDR' and
     pinout('U_OFF_CMP','BUTTON_FB','BUTTON_RC','OFF_REF',G,'OFF_REF','BUTTON_FB','BUTTON_HOLD_N',v5)
     and pinout('R_BTN_FB','SYS_PWR_EN','BUTTON_FB') and pinout('R_OFF_TH_HI',v5,'OFF_REF')
     and pinout('R_OFF_TH_LO','OFF_REF',G) and ref_pads['U_HOTSWAP']['1']==ref_pads['U_BUCK_5V']['3']=='SYS_PWR_EN')
flag('D91: while the button is released, the second MOSFET of Q_OFF_SENSE (gate on the contact) holds the timing capacitor discharged',
     pinout('C_BTN_TIME','BUTTON_RC',G) and pinout('R_OFF_MOTOR',v5,'BUTTON_RC')
     and pinout('R_BTN_DIS','BUTTON_RC','BUTTON_DIS') and not {'U_BTN_RESET','C_OFF_PC_BYP','D_OFF_OR'}&P.keys()
     and P['C_BTN_TIME']['mpn']=='CL31A106KBHNNNE')
nom, earliest, latest = button_limits(R('R_OFF_MOTOR'),C('C_BTN_TIME'),R('R_OFF_TH_HI'),R('R_OFF_TH_LO'))
# Upper bound 8.46 s: owner, "8.46s is fine compared to 8s." (2026-12-07, on the Basic-part timer; D91 said 4-8 s)
D91_LATEST = 8.46
ck('D91: earliest forced power-off (s)',earliest,4)
ck('D91: latest forced power-off, including gate delay (s; owner accepted 8.46)',latest,None,D91_LATEST)
_sink = button_sink_at(R('R_OFF_MOTOR'),C('C_BTN_TIME'),R('R_OFF_TH_HI'),R('R_OFF_TH_LO'),D91_LATEST)
print(f'   D91: leakage out of the timing node that still ends a press by {D91_LATEST} s: {_sink*1e9:.0f} nA (allowed for: 160 nA)')
ck('D91: reset peak through the MOSFET at the latest threshold (mA; 2N7002DW 230 mA continuous)',1e3*(5.25*.465+.005)/(R('R_BTN_DIS')*.9835),None,50)
print(f'   D91 nominal press {nom:.3f} s, bounds {earliest:.3f} to {latest:.3f} s')
openitem('D91: qualify timing, leakage, button bounce, startup and lockout with the fitted cable at −40 and 85 °C.')
power_parts = {p['ref']:p for p in rd('../pdn2/parts.csv')}
receiver = par(float(power_parts['R_BUCK_EN_PD']['value'].split('kohm')[0])*1e3,
               float(power_parts['R_VBAT_UV_H']['value'].split('kohm')[0])*1e3) * .99
series = float(power_parts['R_BUCK_EN']['value'].split('kohm')[0])*1.01e3
# Grounding the driver series resistor gives a conservative enable-load bound.
active_sys_load = par(Rt('R_SYS_EN_PD',-1),Rt('R_TOPG_B',-1))
_, receiver_load = held_enable(
    28, R('R_MSTR')*(1+RTK), active_sys_load, R('R_AUX_EN')*(1+RTK),
    R('R_LED_MB')*(1-RTK), R('R_OFF_BASE')*(1-RTK), R('R_OFF_PULL')*(1-RTK), receiver+series)   # the base path draws as R_OFF_BASE to ground would
ck('D81, D85: board 2 LM5146 enable at 28 V (V; max rising threshold 1.236)',receiver_load*receiver/(receiver+series),1.50)
ck('D85: hold transistor collector-emitter voltage at the 15 V zener high end (V; MMBT5401 150)',15.8,None,100)
# Q_OFF_HOLD drive (MMBT5401, hFE 80 min at 1 mA and 25 C; about 0.6x at -40 C): held at the lowest pack, the
# base current through R_OFF_BASE against the SYS_PWR_EN load. Base at MASTER - 0.75 V; R_OFF_BASE's far end at a
# 1N4148WS (0.75 V cold at 0.1 mA) plus the comparator's 0.4 V; R_OFF_GATE takes 0.75 V / 47 k back.
_sys28, _ = held_enable(28, R('R_MSTR')*(1+RTK), active_sys_load, R('R_AUX_EN')*(1+RTK),
    R('R_LED_MB')*(1-RTK), R('R_OFF_BASE')*(1-RTK), R('R_OFF_PULL')*(1-RTK), receiver+series)
_ib = (_sys28 - .75 - .75 - .4)/(R('R_OFF_BASE')*(1+RTK)) - .75/(R('R_OFF_GATE')*(1-RTK))
_ic = _sys28*sum(1/x for x in (active_sys_load, R('R_LED_MB')*(1-RTK), R('R_AUX_EN')*(1-RTK) + receiver + series, R('R_BTN_FB')*(1-RTK)))
ck('D91: hold transistor forced gain at 28 V (Ic/Ib; under half of the cold hFE 48)',_ic/_ib,None,24)
# Off at 85 C: collector-base leakage bound from the maker's 0.1 uA at 120 V, 25 C, scaled by the intrinsic carrier
# density (x51 to 85 C) and depletion width (x0.37 at 15.8 V); it leaves through R_OFF_GATE.
_icbo = .1e-6*51*.37
ck('D91: hold transistor base-emitter voltage when off at 85 C (V; conduction starts near 0.35 V)',_icbo*R('R_OFF_GATE')*(1+RTK),None,.15)
ck('D91: asserted software kill at full pack (SYS V)',58.8*8/(R('R_MSTR')*(1-RTK)),None,.30)
print('-- G4, G5: monitors and lights')
ina=ref_pads['U_PDN_INA238']
flag('G4, D99: one monitor (INA237 at 0x40) reads the current across the shunt through the filtered Kelvin inputs and the battery voltage on VBAT_PROT',P['U_PDN_INA238']['mpn']=='INA237AIDGSR' and ina['8']=='VBAT_PROT' and ina['10']=='INA_IN_PLUS_FILT' and ina['9']=='INA_IN_MINUS_FILT' and (ina['1'],ina['2'])==(G,G) and not {'U_BAT_MON','R_INA_VBUS','C_BATMON'}&P.keys())
ck('D99: current full scale at ADCRANGE 1, 40.96 mV across the shunt (A; covers the 100 A 10 s rating, D79)',40.96e-3/R('R_SHUNT'),100,None)
ck('D99: current step at ADCRANGE 1, 1.25 uV (A)',1.25e-6/R('R_SHUNT'),None,.01)
ck('D99: current offset before zeroing, INA237 50 uV (A; owner accepted 0.25 A, 0.4 % of 60 A)',50e-6/R('R_SHUNT'),None,.25)
ck('D99: current offset after zeroing while disarmed (no shunt current), 20 nV/K over 60 K and 1 uV/V over a 58.8 to 42 V discharge (A)',(20e-9*60+1e-6*(58.8-42))/R('R_SHUNT'),None,.25)
ck('D47: battery reading error, INA237 (V at 58.8 V; 0.3 %, 50 ppm/K over 60 K, 5 mV)',58.8*(.003+50e-6*60)+.005,None,.5)
ck('D47: the monitor carries the battery voltage on its pins (V; INA237 85)',max(81.1,58.8),None,85)
openitem('D99: INA237 has no charge accumulator; firmware integrates the current readings for state of charge. The monitor no longer reads the motor rail: the RS02 VBUS reports (0x701C) over CAN cover the precharge and live-rail checks (POWER-SEQUENCE.md)')
flag('G5: 5 V light',ref_pads['R_LED_5V']=={'1':'+5V_PRI','2':'LED_5V_A'} and ref_pads['LED_5V']=={'1':G,'2':'LED_5V_A'}); flag('G5: master light: battery through two resistors, switched by the master enable',ref_pads['R_LED_M1']=={'1':'VBAT_PROT','2':'LED_M_M'} and ref_pads['R_LED_M2']=={'1':'LED_M_M','2':'LED_M_A'} and ref_pads['LED_MASTER']=={'1':'LED_M_K','2':'LED_M_A'} and ref_pads['Q_LED_M']=={'1':'LED_M_B','2':G,'3':'LED_M_K'} and ref_pads['R_LED_MB']=={'1':'SYS_PWR_EN','2':'LED_M_B'})
ck('G5: 5 V light current (mA)',1e3*(lo5-2.2)/R('R_LED_5V'),.4); im=lambda v:1e3*(v-2.2)/(R('R_LED_M1')+R('R_LED_M2')); ck('G5: master light current at 28 V (mA)',im(28),.4); ck('G5: master light resistor heat at 58.8 V, each (mW; limit 100)',im(58.8)**2*R('R_LED_M1')/1e3,None,70); ck('G5: master light transistor, base current x 25 over its load at 58.8 V',25*1e3*(14-.7)/R('R_LED_MB')/im(58.8),1.0)
print('-- G9: stored robot, master off, 42 V')
D_=[('master source into its zener',(42-14.2)/R('R_MSTR')),('arm loop into its zener',(42-14.2)/(R('R_LOOP_1')+R('R_LOOP_2'))),('ready sense, rail empty (Q_PR saturated)',42/(R('R_PR_E')+R('R_PR_B'))),('upper pack stage (P62): sense leg only, Q_TOP fully on; Q_TOPS cuts the op amp supply with the master off',42/(R('R_TOP_E')+R('R_TOP_L'))),('over-voltage divider',42/(R('R_OV_TOP')+R('R_OV_T2')+R('R_OV_BOT')+R('R_OV_10S'))),('raw battery bleed (P59, was the tracking divider)',42/R('R_RAW_BLEED')),('middle wire (half the battery)',21/(R('R_MID_T')+R('R_MID_B'))),('5 V supply on-time resistor',42/R('R_RON')),('diode controller LM5050 (maximum allowance)',.5e-3),('LM5050 ground-to-IN Schottky D_ID_IN (BAT46W IR 1 uA at 50 V, 25 C)',1e-6),('5 V supply, switch controller, clamps (allowance)',.2e-3)]
for n_,i_ in D_: print(f'   {n_}: {i_*1e3:.2f} mA')
IST=sum(i_ for _,i_ in D_); ck('G9: board 1 drain with the master off (mA)',IST*1e3,None,5.0); print(f'   an 8 Ah pack lasts {8/IST/24:.0f} days, a 12 Ah pack {12/IST/24:.0f} days; with the 12 V supply still connected (100 mA maximum) {8/(IST+.1)/24:.1f} days')
openitem('G9: the LM5050 and controller drain figures are allowances, not measured; unplug packs for storage over a few weeks')
openitem('a 12 V supply overload of 26 to 34 A would draw up to 15.7 A at 28 V through F_AUX (20 A blade, D72: 78 %, it holds); no longer a fuse matter')
flag('G20: the link fuse sits in two clips a person can open: clips carry the nets, the fuse is loose and only bridges them',ref_pads['XF_AUX_1']=={'1':'VBAT_PROT','2':'VBAT_PROT'} and ref_pads['XF_AUX_2']=={'1':'VBAT_AUX','2':'VBAT_AUX'} and P['F_AUX']['populate']=='0' and P['F_AUX']['mpn']=='ATO-58V-20A' and 'F_AUX' not in ref_pads and {q for q,d in ref_pads.items() if 'VBAT_AUX' in d.values()}=={'XF_AUX_2','J_LINK_PWR','U_BUCK_5V','C_AUX_1','C_AUX_2','C_AUX_HF','R_RON','C_PROT_DAMP'})
ck('D45: fuse voltage rating (58 V DC) vs the highest brake start with two M18 packs (V)',58-(42+DV_ON[1]),0); openitem('D45: the fuses are 58 V parts. A full 14S pack (58.8 V) is over that and needs other fuses. With two M18 packs the rail passes 58 V when more than about 26 A comes back while braking. The rating rows are judged at 58 V')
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
                and fitted(part,HAND2)
                and pdn2_supply_pins.get(ref)=={'1':'VBAT_AUX','2':pdn2_aux_return})
link_has_damping = (
    pdn2_supply_pins.get('C_BUCK_IN')=={'1':'VBAT_AUX','2':'BUCK_DAMP_LOW'}
    and pdn2_supply_pins.get('R_BUCK_DAMP_1')=={'1':'BUCK_DAMP_LOW','2':'BUCK_DAMP_A'}
    and pdn2_supply_pins.get('R_BUCK_DAMP_2')=={'1':'BUCK_DAMP_A','2':pdn2_aux_return}
    and all(fitted(power_parts[ref],HAND2)
            for ref in ('C_BUCK_IN','R_BUCK_DAMP_1','R_BUCK_DAMP_2')))
flag('F4: the computer link has the fitted ceramic bypass and damped polymer input',
     link_caps>0 and link_has_damping)
link_reservoir = input_capacitance('C_BUCK_IN') * .8
link_damping = sum(float(power_parts[ref]['value'].split('ohm')[0])*.99
                   for ref in ('R_BUCK_DAMP_1','R_BUCK_DAMP_2'))

# C_PROT_DAMP: electrolytic damper on VBAT_AUX behind F_AUX. ESR 0.05 ohm (hot) to 0.15 ohm (20 C, 10 to 100 kHz;
# the RE sheet gives 0.11 ohm max at 100 kHz), about 0.45 ohm at -25 C (estimate, 3x); capacitance -20 % to +20 %.
DAMP_C=C('C_PROT_DAMP') if 'C_PROT_DAMP' in P and fitted(P['C_PROT_DAMP'],HAND) else 0.
DAMP_WARM=(.05,.15); DAMP_COLD=.45
TVS_RT={'5.0SMDJ60CA':.447,'SMDJ60CA':.745}[P['D_TVS_IN_1']['mpn']]   # ohm each: (96.8 V - 73.7 V) / rated clamp current (51.7 A for 5 kW, 31 A for 3 kW)
def plug_in(esr,vbr,R_=.031,L_=1.5e-6,rt=TVS_RT/2,link_c=0.,link_l=0.,link_esr=.03,dc=0.,desr=.15):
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
# INA237 absolute maximum 85 V on VBUS, IN+ and IN- (SBOSA20A Table 6.1). The wide-lead corner above (5 mohm, 2 uH) reaches 88 V;
# under 10 mohm the battery loop is stiffer than any pack this board takes: a 14S pack of 4 mohm (AC) cells needs 4P
# before its own cells fall to 14 mohm, without contacts, fuse or wire. The rule in placement_notes.md sets the floor at 15 mohm.
ck('P08: battery plugged in, loop at the 15 mohm source floor and 2 uH, damper warm or at -25 C: INA237 pins (V; absolute maximum 85)',max(plug_in(e_,vb_,R_=.015,L_=2e-6,dc=c_,desr=d_) for e_ in(.03,.015) for vb_ in(66.7,73.7,81.1) for c_,d_ in _DC),None,85)
ck('P08: ... on the 12 V supply input (100 V for 100 ms by its sheet) and the 5 V converter (100) (V)',max(VPI),None,90)
# Use the pdn2 58.8 V ceramic bias factor at the low capacitance corner.
link_cases = itertools.product((.015,.03),(.4*.85*.9,1.1*1.15),(0.,.50e-6,2.30e-6),(.010,.030))
link_peak = max(plug_in(e,81.1,R_=.02,L_=2e-6,link_c=link_caps*cap_scale,link_l=inductance,link_esr=esr,dc=c_,desr=d_)
                for e,cap_scale,inductance,esr in link_cases for c_,d_ in _DC)
ck('F4: 2 uH battery loop and mated, fused, damped computer link (INA237 peak V)',link_peak,None,85)
flag('F4: both rules are in the notes',all(w_ in NOTES for w_ in('link plugged in, with its fuse, before a 12S to 14S battery','2 uH or less')))
openitem('P08: plug-in assumes the damper ESR range (0.05 to 0.15 ohm warm, 0.45 ohm at -25 C, an estimate: the sheet gives only 0.11 ohm at 20 C, 100 kHz). Below -25 C (about 1.2 ohm at -40 C) the rule-corner peak rises to about 78 V. Scope the first plug-in cold and warm; keep the battery wires short and twisted')
ICL=(85-81.1)/(TVS_RT/2); openitem(f'P08: motor rail with the brake dead: returned current above {ICL:.0f} A (clamps fully hot) or {(85-73.7)/(TVS_RT/2):.0f} A (25 C) would lift the INA237 pins over 85 V. The motors trip at 60 V long before')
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
ck('C4: ratings rows: main transistors at the highest short trip (A), and for the longest wait (s)',min(float(rows[f'Q_{a_}_{k_}']['i_peak_a']) for a_ in('ID','HS') for k_ in NQ[a_]),vmax/SH[0]*.999); ck('C4: ...',min(float(rows[f'Q_{a_}_{k_}']['t_peak_s']) for a_ in('ID','HS') for k_ in NQ[a_]),TOCH); ck('D85: precharge transistor row: shorted-rail time (s)',float(rows['Q_PCH']['t_peak_s']),t_short)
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
_CH=open(f'{HERE}/CHANGES.md').read()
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
_LINK_OUT=('P_OUT_PLUS','P_OUT_MINUS','P_OUT_MINUS_2')
_LINK_IN=('P_IN_PLUS','P_IN_MINUS','P_IN_MINUS_2')
_LINK6={r['ref']: r['notes'] for r in csv.DictReader(open(f'{HERE}/breakout6/parts.csv'))}
_LN={P[r]['notes'] for r in (*_LINK_OUT, *_LINK_IN)} | {_LINK6[r] for r in _LINK_IN}
flag('D54, D62: all six link pads take posts or a lug cable, same hardware text on both boards',len(_LN)==1 and all(r in P for r in('P_OUT_MINUS_2','P_IN_MINUS_2')) and all(w_ in next(iter(_LN)) for w_ in('Posts:','Cable:','M5 x 8 socket head','ring lugs')))
# Screw engagement is screw length less the parts under its head, in mm.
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
_VR = 42+DV_ON[1]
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
flag('Round 14: the harness CAN wire is a twisted pair with a twist rule',bool(re.search(r'CAN chain wire: a twisted pair, [\d]+ to [\d]+ AWG, one full twist per [\d]+ mm or less',open(f'{HERE}/CHANGES.md').read())))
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
flag('D54: cable rules in the notes: twisted, tied near each lug, lug palm, service order',all(w_ in _BN for w_ in('one full twist per 50 mm or less','within 50 mm of each lug','palm 1.6 to 2.0 mm','## Link service (D54)','Unplug the motor data cables at the logic board before a link is loosened','Never power the robot with the data cables in and a link open')))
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
