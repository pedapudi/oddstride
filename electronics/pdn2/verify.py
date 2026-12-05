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
print('-- USB-C and the 12 V budget')
flag('the 24 V supply and its net are gone',not any('24V' in x['net'] or 'ISO24' in x['ref'] for x in nets))
for k in '12':
    pd=ref_pads[f'U_PDN_PD_{k}']; jc=ref_pads[f'J_PDN_USBC_PD_{k}']
    o='2' if k=='1' else '1'; od=ref_pads[f'U_PDN_PD_{o}']
    flag(f'USB-C port {k}: power-share input is driven by the other port attach output, with one pull-up to this chip VCC',pd['20']==f'PDN_PD{k}_PS'==od['8'] and ref_pads[f'R_PD{k}_PS']=={'1':pd['18'],'2':pd['20']} and sorted(q for q,d in ref_pads.items() if f'PDN_PD{k}_PS' in d.values())==sorted(['U_PDN_PD_1','U_PDN_PD_2',f'R_PD{k}_PS']))
    flag(f'USB-C port {k}: power return and shell use the board ground',pd['1']=='+12V_USBC' and pd['2']==LG and pd['17']==LG and jc['S1']==jc['A1']==jc['B1']==jc['A12']==jc['B12']==LG)
    flag(f'F05: USB-C port {k}: the shunt is on the positive wire and drives the chip sense pins through the amplifier; no shunt in any ground',ref_pads[f'R_PD{k}_CS']=={'1':pd['3'],'2':jc['A4'],'3':f'PDN_PD{k}_SP','4':f'PDN_PD{k}_SN'} and ref_pads[f'U_PD{k}_AMP']=={'1':'','2':f'PDN_PD{k}_SP','3':f'PDN_PD{k}_SN','4':LG,'5':pd['18'],'6':LG,'7':LG,'8':f'PDN_PD{k}_AMP'} and pd['22']==f'PDN_PD{k}_ISP' and pd['21']==f'PDN_PD{k}_ISN' and ref_pads[f'R_PD{k}_AT']=={'1':f'PDN_PD{k}_AMP','2':pd['22']} and ref_pads[f'R_PD{k}_AB']=={'1':pd['22'],'2':LG} and ref_pads[f'R_PD{k}_AN']=={'1':pd['21'],'2':LG} and pd['18'] in ref_pads[f'C_PD{k}_AMP'].values() and all(ref_pads[f'R_PD{k}_CS'][q]!=LG for q in'12'))
ck('USB-C chip input (V; 4.8 to 36)',12*1.1,4.8,36)
flag('USB-C temperature comparators can independently pull down the fast-charge enable',
     P['U_USB_TEMP']['mpn']=='LM2903BIDR'
     and ref_pads['U_USB_TEMP']=={'1':'USB_TEMP_OK_1','2':'USB_TEMP_TRIP',
                                '3':'USB_TEMP_1','4':G,'5':'USB_TEMP_2',
                                '6':'USB_TEMP_TRIP','7':'USB_TEMP_OK_2','8':'PROT_5V'}
     and ref_pads['D_USB_TEMP']=={'1':'USB_TEMP_OK_1','2':'USB_TEMP_OK_2','3':'USBC_EN'})
flag('USB-C temperature comparators have a shared trip reference',
     ref_pads['R_USB_TEMP_REF_T']=={'1':'CUT_REF','2':'USB_TEMP_TRIP'}
     and ref_pads['R_USB_TEMP_REF_B']=={'1':'USB_TEMP_TRIP','2':G})
usb_temp_supply=2.5
usb_temp_trip=usb_temp_supply*R('R_USB_TEMP_REF_B')/(R('R_USB_TEMP_REF_B')+R('R_USB_TEMP_REF_T'))
for k in (1,2):
    sense,ok=f'USB_TEMP_{k}',f'USB_TEMP_OK_{k}'
    flag(f'USB-C port {k}: NTC to ground and positive feedback on its own channel',
         ref_pads[f'RT_USB_{k}']=={'1':sense,'2':G}
         and ref_pads[f'R_USB_TEMP_T_{k}']=={'1':'CUT_REF','2':sense}
         and ref_pads[f'R_USB_TEMP_H_{k}']=={'1':ok,'2':sense}
         and ref_pads[f'R_USB_TEMP_PU_{k}']=={'1':'CUT_REF','2':ok})
    # Murata gives B25/85 = 3434 K. Use the pull-up resistor in
    # series with the feedback resistor when the collector is open.
    source=(usb_temp_supply-usb_temp_trip)/R(f'R_USB_TEMP_T_{k}')
    heat_res=usb_temp_trip/(source+(usb_temp_supply-usb_temp_trip)/(R(f'R_USB_TEMP_H_{k}')+R(f'R_USB_TEMP_PU_{k}')))
    cool_res=usb_temp_trip/(source+(.1-usb_temp_trip)/R(f'R_USB_TEMP_H_{k}'))
    def ntc_temp(resistance):
        return 1/(1/298.15+math.log(resistance/R(f'RT_USB_{k}'))/3434)-273.15
    ck(f'USB-C port {k}: nominal thermistor trip (C)',ntc_temp(heat_res),94,96)
    ck(f'USB-C port {k}: nominal thermistor hysteresis (C)',ntc_temp(heat_res)-ntc_temp(cool_res),3,5)
openitem('measure each USB-C thermistor response against converter junction temperature on the installed plate')
import re as _re
LCH=open(f'{HERE}/../logic/CHANGES.md').read(); _m=[_re.search(p,LCH) for p in (r'12 V for logic, worst case \| ([\d.]+) A',r'12 V for the Jetson \| ([\d.]+) A')]
_t=_re.search(r'<!-- 12V-BUDGET START -->(.*?)<!-- 12V-BUDGET END -->',LCH,_re.S); _r=[float(l.split('|')[2]) for l in _t[1].strip().split('\n')[2:4]] if _t else []
flag('logic board amps found in its own file',len(_r)==2 or all(_m)); ILOG=sum(_r) if len(_r)==2 else sum(float(x[1]) for x in _m) if all(_m) else 99.0; print(f'   logic board maximum: {ILOG:.2f} A')
# TPS259827 current limit from its two parallel ILM resistors.
logic_ilm=1/(1/R('R_LOGIC_ILM')+1/R('R_LOGIC_ILM_B'))
logic_limit_nominal=1460/logic_ilm+.11
ILO,IHI=logic_limit_nominal*.8735*.99,logic_limit_nominal*1.087*1.01
# D84 rates the supply at 240 W and both independent fan feeds at 2 A.
IBR = 20.0
FAN_RATING = 2.0
guaranteed = ILOG + 2*FAN_RATING
flag('D81: 100 V synchronous controller and MOSFETs',
     P['U_BUCK']['mpn']=='LM5146QRGYRQ1' and all('100V' in P[r]['value'] for r in ('Q_BUCK_HS','Q_BUCK_LS','Q_OVP_FWD')))
kelvin='3' in ref_pads['R_BUCK_CS']
if kelvin:
    flag('Each Kelvin pickup terminates on its shunt and the intended sense input',
         ref_pads['R_BUCK_CS']['3']==ref_pads['R_BUCK_ILIM']['2']=='BUCK_ILIM_K'
         and ref_pads['R_BUCK_CS']['4']==ref_pads['U_BUCK']['12']==ref_pads['C_BUCK_VCC']['2']=='BUCK_PGND_K'
         and ref_pads['R_OVP_CS']['3']==ref_pads['U_OVP']['9']=='OVP_SENSE_K'
         and cnt['BUCK_ILIM_K']==cnt['OVP_SENSE_K']==2 and cnt['BUCK_PGND_K']==3)
flag('D81: high-side switch feeds the inductor and the return remains bonded',
     ref_pads['Q_BUCK_HS']['5']=='VBAT_AUX'
     and ref_pads['Q_BUCK_HS']['1']==ref_pads['L_BUCK']['1']=='BUCK_SW'
     and ref_pads['R_BUCK_CS']['2']==G and (kelvin or ref_pads['U_BUCK']['12']==G)
     and ref_pads['Q_BUCK_LS']['1']==ref_pads['R_BUCK_CS']['1']=='BUCK_LS_SOURCE')
flag('D81: the 12 V loads are downstream of the overvoltage disconnect and its shunt',
     ref_pads['L_BUCK']['2']==ref_pads['U_OVP']['1']==ref_pads['Q_OVP_FWD']['5']=='BUCK_RAW'
     and ref_pads['Q_OVP']['5']==ref_pads['R_OVP_CS']['1']=='OVP_SENSE'
     and (kelvin or ref_pads['U_OVP']['9']=='OVP_SENSE')
     and all(ref_pads[ref][pad]=='OVP_COMMON' for ref in ('Q_OVP','Q_OVP_FWD') for pad in '123')
     and ref_pads['R_OVP_CS']['2']==ref_pads['U_OVP']['8']==SUP12
     and ref_pads['U_OVP']['3']=='OVP_OV' and ref_pads['U_OVP']['10']==ref_pads['Q_OVP']['4']==ref_pads['Q_OVP_FWD']['4']=='OVP_GATE')
buck_voltage = .8*(1+R('R_BUCK_FB_T')/R('R_BUCK_FB_B'))
switch_hz = 1e10/R('R_BUCK_RT')
ck('D81: nominal 12 V raw setpoint (V)', buck_voltage, 11.99, 12.01)
from buck_analysis import (TIMING_OHMS, FSW_LO_RATIO, FSW_HI_RATIO, L_TYP, L_TOL,
                           L_SATURATION_A, GATE_BIAS_V, GATE_SERIES_OHM, BUCK_SHUNT_OHM, limited_peak)
ck('Bay switching frequency stays above the controller minimum (kHz)',FSW_LO_RATIO*switch_hz/1e3,100)
flag('Bay loss model uses the installed buck timing resistor',R('R_BUCK_RT')==TIMING_OHMS)
flag('Coilcraft mounting tab has no net',ref_pads['L_BUCK']['3']=='')
# LP2951C full-range reference and 0603 resistance including temperature.
bias_error = .01+100e-6*100
bias_regulation = .004
bias_divider_ratio = R('R_GATE_BIAS_TOP')/R('R_GATE_BIAS_BOTTOM')
bias_low = 1.185*(1+bias_divider_ratio*(1-bias_error)/(1+bias_error))*(1-bias_regulation)-.60
bias_low -= 40e-9*R('R_GATE_BIAS_TOP')
bias_high = 1.285*(1+bias_divider_ratio*(1+bias_error)/(1-bias_error))*(1+bias_regulation)
bias_high += 40e-9*R('R_GATE_BIAS_TOP')
ck('Bay LM5146 external VCC lower bound (V)',bias_low,GATE_BIAS_V)
flag('Bay switching loss uses the fitted high-side gate resistance',R('R_BUCK_HG')==GATE_SERIES_OHM)
ck('Bay LM5146 external VCC upper bound (V)',bias_high,None,13.)
ck('Bay bias regulator preload at its minimum reference (mA)',
   1e3*1.185/(R('R_GATE_BIAS_BOTTOM')*(1+bias_error)),1.)
flag('External bias only from the protected rail and cannot re-energize battery feed',
     ref_pads['D_BUCK_VIN']=={'1':'BUCK_VIN_BIAS','2':'VBAT_AUX'}
     and ref_pads['D_GATE_BIAS']=={'1':'BUCK_VCC','2':'GATE_BIAS_OUT'}
     and ref_pads['U_GATE_BIAS']['8']==SUP12 and ref_pads['U_GATE_BIAS']['1']=='GATE_BIAS_OUT')
flag('Protected-side reverse switch has margin above the external rail clamp',
     P['Q_OVP']['mpn']=='BSC010N04LS' and 40>26.4)
from buck_loop import phase_margins
flag('Mixed raw bank matches the temperature-corner model',
     P['C_RAW_1']['lcsc']=='C443153' and
     all(P[f'C_RAW_{n}']['lcsc']=='C54915544' for n in (2,3,4)))
ck('D81: raw bank capacitance at initial minimum tolerance (uF)',
   1e6*.8*sum(C(f'C_RAW_{n}') for n in (1,2,3,4)),771.)
for temperature,states in phase_margins(R,C).items():
    condition = f'{temperature} C' if isinstance(temperature,int) else temperature
    for switch,result in states.items():
        ck(f'Buck phase margin at {condition} with disconnect {switch} (degrees)',
           result['phase_margin_deg'],45.)
        flag(f'Buck single unity crossing at {condition} with disconnect {switch}',
             result['ambiguous_corners']==0)
        ck(f'Buck crossover at {condition} with disconnect {switch} (kHz)',
           result['crossover_hz'][1]/1e3,None,switch_hz/8e3)
openitem('Mounted inductor: measure winding temperature at 42 V and 20 A on the real bay plate')
openitem('Confirm the high-side turn-off transient after the gate-drive and hot-loop changes')
# RT0603B initial tolerance, drift to 125 °C and datasheet load-life change.
flag('Bay current-limit calculation uses the specified thin-film resistor',
     P['R_BUCK_ILIM']['lcsc']=='C861607')
ilim_tolerance = .001 + 25e-6 * (125 - 25) + .005 + .05/R('R_BUCK_ILIM')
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
ck('D81: worst-case minimum average current limit at 30 V (A)',
   (R('R_BUCK_ILIM')*(1-ilim_tolerance)*90e-6-ilim_trip_max)/(R('R_BUCK_CS')*(1+shunt_tolerance))
   + reg_min*(1-reg_min/30)/(2*L_TYP*(1+L_TOL)*switch_hz*FSW_HI_RATIO), IBR)
valley_max=(R('R_BUCK_ILIM')*(1+ilim_tolerance)*110e-6-ilim_trip_min)/(R('R_BUCK_CS')*(1-shunt_tolerance))
def regulated_on_volt_seconds(vin):
    return reg_max*(1-reg_max/vin)/(FSW_LO_RATIO*switch_hz)

ck('D1a: inductor peak at 58.8 V with regulated pulse width (A)',
   limited_peak(valley_max,regulated_on_volt_seconds(58.8)),None,L_SATURATION_A)
ck('D81: inductor peak with the steady-duty 80 V screening assumption (A)',
   limited_peak(valley_max,regulated_on_volt_seconds(80)),None,L_SATURATION_A)
ck('D81 coincident 112.05 uVs first-pulse peak in the 25 C inductor model (A)',
   limited_peak(valley_max,112.05e-6),None,L_SATURATION_A)
openitem('Confirm the minimum hot inductance integral through the new 112.05 uVs first-pulse envelope')
# C861097 and C23046 initial tolerance plus TCR to the 100 °C board ceiling.
ov_top_tolerance = .001 + 25e-6 * (100 - 25)
ov_bottom_tolerance = .01 + 100e-6 * (100 - 25)
ov_ratio = R('R_OVP_OV_T') / R('R_OVP_OV_B')
ov_min = .4925 * (1 + ov_ratio * (1-ov_top_tolerance) / (1+ov_bottom_tolerance))
ov_max = .5075 * (1 + ov_ratio * (1+ov_top_tolerance) / (1-ov_bottom_tolerance))
ck('D81: minimum OV threshold above modeled regulation and ripple (V)',ov_min,12.35)
pp_max = 12*(1-12/58.8)/(L_TYP*(1-L_TOL)*.9*switch_hz*FSW_LO_RATIO)
# Credit only the three polymers. Use 150% of their initial 100 kHz ESR.
raw_ripple_peak = pp_max/2*(.045/3 + 1/(8*FSW_LO_RATIO*switch_hz*3*220e-6*.8))
ck('D84: buck feedback and raw rail ripple below OV trip (V)',reg_max+raw_ripple_peak,None,ov_min)
# Full rated load through the two hot pass FETs and OVP shunt.
# LP2951C line regulation is specified from nominal output plus 1 V.
bias_input_min = reg_min - raw_ripple_peak - IBR*.00655
ck('LP2951 minimum input-to-output headroom at rated load (V)',bias_input_min-bias_high,1.)
ck('D81: maximum OV threshold (V)',ov_max,None,13.40)
ck('D81: output-disconnect shunt trip lower bound (A)',.040/(R('R_OVP_CS')*1.015),IBR)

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
flag('D16: fan limits are fed straight from the 12 V supply, not from the USB-C branch',all(x[1]==SUP12 for x in FL),str([x[1] for x in FL]))
flag('USB-C has its own limit, fed straight from the 12 V supply',bool(UL[0]) and UL[1]==SUP12,str(UL))
en=lambda r: ref_pads[r]['1'] if r else None
flag('fan and USB-C limits have separate on/off pins',en(UL[0])not in [en(x[0]) for x in FL])
for k,x in enumerate(FL,1):
    ck(f'D84: fan {k} current-limit low corner (A)',x[2],FAN_RATING)
    ck(f'D84: fan {k} current-limit high corner (A)',x[3],None,3)
ck('D84: guaranteed computers and fans (A)',guaranteed,None,IBR)
ck('D84: two fan limit high corners and computers after USB-C shed (A)',ILOG+sum(x[3] for x in FL),None,IBR)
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
flag('expander on logic ground, logic-board 3.3 V and the telemetry I2C',iox['8']==LG and iox['16']=='+3V3_TELEM' and (iox['14'],iox['15'])==('PDN_I2C_SCL','PDN_I2C_SDA') and all(iox[x]==LG for x in '123') and iox['4']=='USB_HB' and iox['5']=='PDN_PD2_EN')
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
    flag(f'USB-C port {k}: I2C reaches the chip only through its own pass transistors, gated by its own supply',all(ref_pads[f'Q_PD{k}_{x}']=={'1':v,'2':pd[p],'3':f'PDN_I2C_{x}'} for x,p in (('SDA','9'),('SCL','10'))) and all(d=={'1':pd[p],'2':LG} and R(f'R_PD{k}_{x}')>=47e3 for x,p in (('SDA','9'),('SCL','10')) for d in [ref_pads[f'R_PD{k}_{x}']]))
    flag(f'USB-C port {k}: old-charger wires are open, so no fast-charge request can raise the voltage',not any(jc[x] for x in('A6','B6','A7','B7')) and not pd['5'] and not pd['6'])
flag('chip 2 starts disabled and only the expander can enable it; chip 1 is always enabled but has no CC',ref_pads['U_PDN_PD_2']['13']=='PDN_PD2_EN' and ref_pads['R_PD2_EN']=={'1':'PDN_PD2_EN','2':LG} and ref_pads['U_PDN_PD_1']['13']=='' and sorted(q for q,d in ref_pads.items() if 'PDN_PD2_EN' in d.values())==['R_PD2_EN','U_PDN_PD_2','U_USB_IOX'])
ck('chip 2 enable held low at power-up by 10k against the chip pull-up, 9 uA (V; turns on at 1.25)',9e-6*R('R_PD2_EN'),None,1.2)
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
openitem('D47: MPQ4242B stock is 100 (2026-12-05). See the parts availability audit for the sourcing constraints')
# Standard-mode I2C, split by the translator. The pull-ups are on the two adjacent boards.
bus=lambda net: {q for q,d in ref_pads.items() if net in d.values()}
flag('D81: translator pinout, two supplies and common ground',
     ref_pads['U_LINK_I2C']=={'1':'+3V3_TELEM','2':'PDN_I2C_SCL','3':'PDN_I2C_SDA','4':G,
                             '5':'+5V_LINK','6':'PDN_PRI_I2C_SDA','7':'PDN_PRI_I2C_SCL','8':'+5V_LINK'})
for signal in ('SDA','SCL'):
    flag(f'D81: {signal} local bus reaches the supervisor, fan controller, expander and USB-C gates',
         bus(f'PDN_I2C_{signal}')=={'U_LINK_I2C','J_PDN_TELEM_QWIIC','U_PDN_FAN_CTRL','U_USB_IOX',
                                 f'Q_PD1_{signal}',f'Q_PD2_{signal}'})
    flag(f'D81: {signal} link-side bus reaches only the translator and link on pdn2',
         bus(f'PDN_PRI_I2C_{signal}')=={'U_LINK_I2C','J_LINK'})
def remote_resistor(which, ref):
    with open(f'{HERE}/../{which}/parts.csv') as stream:
        value = next(row['value'] for row in csv.DictReader(stream) if row['ref']==ref)
    return float(re.match(r'([\d.]+)k',value)[1])*1e3
for board, prefix, cap_pf, volts in [('logic','R_SUP_I2C_',250,3.6),('pdn','R_PDN_PRI_',225,5.35)]:
    for signal in ('SDA','SCL'):
        resistance=remote_resistor(board,f'{prefix}{signal}_PU')
        ck(f'D81: {board} {signal} 30–70% rise at 100 kHz (ns)',.8473*resistance*1.01*cap_pf/1000,None,1000)
        ck(f'D81: {board} {signal} pull-up current at 0.4 V (mA)',(volts-.4)/(resistance*.99)*1e3,None,3)
openitem('D81: scope both I2C segments at 100 kHz and confirm motor-side low during ACK contention')
states={'A alone at its largest, B set to 1.5 A by software':ALONE+7.5,'A at 37 W, B plain Type-C 3 A':37+15,'both shared, PPS error':2*PSW*LIMERR,'A shared, B 3 A plain Type-C':PSW*LIMERR+15,'both plain Type-C 3 A':30.0}
for n_,w_ in states.items(): ck(f'G14: {n_} (W) fits what the branch always delivers',w_,None,SURE)
flag('X-1: a plain Type-C device gets 5 V 3 A at startup (register 0x16)',REG.get(0x16,1)&1==0)
openitem(f'X-1: software must write 1.5 A to an empty port when the other holds more than 37 W; a late write lets the draw reach {ALONE+15:.0f} W against {SURE:.1f} W and the branch limiter restarts both ports (no damage). Whether the chip re-advertises Rp on a live port is a bench test')
openitem(f'second port plugged in: until the first steps down, offers can reach {ALONE+PSW:.1f} W against {SURE:.1f} W; the fuse limits and both ports may restart; not simulated')
ck('USB-C limit, highest (A); part rating',UL[3],None,UL[4])
for r in sorted({x[0] for x in FL+[UL] if x[0]}):
    e=ref_pads[r]['1']; t=next((q for q,d in ref_pads.items() if d.get('2')==e and d.get('1')==SUP12),None); b=next((q for q,d in ref_pads.items() if d.get('1')==e and d.get('2')==LG and q.startswith('R_')),None)
    flag(f'{r} has an on/off divider',bool(t and b))
    if t and b: ck(f'{r} on/off pin at 12 V (V; 1.2 turns on, 6.5 max)',12*R(b)/(R(t)+R(b)),1.3,6); ck(f'{r} turns off below (V)',1.183*.97*(R(t)+R(b))/R(b),None,9)
BT=lambda f:(lambda m:[l for l in m[1].strip().split('\n')] if m else [])(_re.search(r'<!-- 12V-BUDGET START -->(.*?)<!-- 12V-BUDGET END -->',open(f).read(),_re.S))
B2,BL=BT(f'{HERE}/CHANGES.md'),BT(f'{HERE}/../logic/CHANGES.md')
flag('F5: computer budget rows match the read-only logic board table',bool(B2) and bool(BL) and B2[2:4]==BL[2:4])
if B2 != BL:
    openitem('D84: logic-board coordinator to copy the revised fans, total and USB-C budget rows')
_n=[float(l.split('|')[2]) for l in B2[2:]]
ck('D84: table guaranteed load matches computers and fans (A)',abs(_n[3]-guaranteed),None,.005)
ck('D84: table USB-C headroom matches guaranteed load (A)',abs(_n[4]+guaranteed-IBR),None,.005)
ck('D84: table supply rating (A)',_n[5],IBR,IBR)
COUT=[C(q) for q,d in ref_pads.items() if d.get('1')=='+12V_SUP' and d.get('2')==LG and q.startswith('C_') and C(q)>=200e-6]
ck('supply output capacitance, -20 % (uF; needs 470)',sum(COUT)*.8*1e6,470)
openitem('D81: confirm that the branch limiters coordinate with the buck hiccup protection during overload')
openitem('electronic-fuse heat, USB-C chip heat at 45 W (about 3 to 4 W, a guess) and power-share timing are not simulated; bench test')
openitem('right-angle plug pads: XT60PW-F has no maker board layout; XT30 CAN hole order (H or L) is not verified; check the first parts')
# D47: MAX31790 (19-6540 rev 3). Open-drain pins, 0.4 V at 3 mA; pins take VCC + 0.3 V, 5 mA; addresses 0x20 to 0x2F; start pins at VCC: 100 %, 25 kHz, 30 s watchdog
_mx=ref_pads['U_PDN_FAN_CTRL']; _V='+3V3_TELEM'
flag('D47: fan chip is MAX31790: address 0x2E (ADD1 at VCC, ADD0 at SDA), full speed at start, 25 kHz, 30 s watchdog, full-speed pin off, supply, ground and crystal pins',P['U_PDN_FAN_CTRL']['mpn']=='MAX31790ATI+T' and all(_mx[p]==_V for p in('1','2','3','5','21','25','26','27')) and _mx['4']==_mx['22']=='PDN_I2C_SDA' and _mx['23']=='PDN_I2C_SCL' and all(_mx[p]==LG for p in('7','8','9','11','13','15','29')) and not any(_mx.get(p) for p in('6','10','12','14','16','24','28')))
flag('D47: each fan has its own PWM and speed input, and full speed when the chip is off or its pin is high (two transistors, so the sense is not inverted)',all(_mx[a_]==f'FAN{k}_DRV' and _mx[b_]==f'FAN{k}_TACH_IC' and ref_pads[f'R_FAN_PU_{k}']=={'1':_V,'2':f'FAN{k}_DRV'} and ref_pads[f'Q_FAN_I_{k}']=={'1':f'FAN{k}_DRV','2':LG,'3':f'FAN{k}_B'} and ref_pads[f'R_FAN_B_{k}']=={'1':_V,'2':f'FAN{k}_B'} and ref_pads[f'R_FAN_BPD_{k}']=={'1':f'FAN{k}_B','2':LG} and ref_pads[f'Q_FAN_{k}']=={'1':f'FAN{k}_B','2':LG,'3':f'NOCTUA_FAN{k}_PWM'} and ref_pads[f'Q_FAN_T_{k}']=={'1':_V,'2':f'FAN{k}_TACH_IC','3':f'NOCTUA_FAN{k}_TACH'} and P[f'Q_FAN_T_{k}']['mpn']=='BSS138' and ref_pads[f'R_FAN_TACH_PU_{k}']=={'1':_V,'2':f'FAN{k}_TACH_IC'} and ref_pads[f'J_PDN_NOCTUA_FAN_{k}']['3']==f'NOCTUA_FAN{k}_TACH' and ref_pads[f'J_PDN_NOCTUA_FAN_{k}']['4']==f'NOCTUA_FAN{k}_PWM' for k,a_,b_ in(('1','20','19'),('2','18','17'))))
for k in '12':
    # C2145: 1 V maximum VBE(sat). Use a forced gain of 25 for these loads.
    ck(f'D47: fan {k}: first transistor can sink the second transistor base drive (mA)',(3.0-1)/(R(f'R_FAN_PU_{k}')*1.01)*25*1e3,3.6/(R(f'R_FAN_B_{k}')*.99)*1e3)
    fan_base_min = (3.0-1)/(R(f'R_FAN_B_{k}')*1.01) - 1/(R(f'R_FAN_BPD_{k}')*.99)
    ck(f'D47: fan {k}: second transistor can sink the fan PWM pull-up (mA)',fan_base_min*25*1e3,5)
    ck(f'D47: fan {k}: chip pin sinks its pull-up (mA; 3 at 0.4 V, and 0.4 V is under a transistor turn-on)',3.6/(R(f'R_FAN_PU_{k}')*.99)*1e3,None,3)
    ck(f'Round 13: fan {k}: highest voltage the transistor can pass to the speed pin (V over the chip supply; 0.3 allowed): gate minus lowest threshold, 5.5 V speed signal',(0 if ref_pads[f'Q_FAN_T_{k}']['1']==_mx['21'] else 5.5)-VTHLO,None,0.3); ck(f'Round 13: fan {k}: ... supply off, 5 uA leak (guess, hot) into the pull-up (V; 0.3 allowed)',5e-6*R(f'R_FAN_TACH_PU_{k}')*1.01,None,.3)
    ck(f'Round 13: fan {k}: speed signal low at the chip (V; fan 0.4 V plus 0.36 mA in the transistor, 10 ohm guess), read low under 0.9 V',.4+3.6/(R(f'R_FAN_TACH_PU_{k}')*.99)*10,None,.9); ck(f'Round 13: fan {k}: the transistor is on (V gate drive over its highest threshold; lowest supply 3.0 V)',3.0-.4-VTHHI,.5)
_ep=[float(m) for m in re.findall(r'\(pad "29" smd rect\s+\(at 0 0\)\s+\(size ([\d.]+) ',open(f'{HERE}/lib.pretty/QFN-28-1EP_4x4mm_P0.4mm_MAX31790.kicad_mod').read())]
flag('Round 12 review: fan chip middle pad is inside the maker outline for T2844-1 (2.5 to 2.7 mm)',len(_ep)==1 and 2.5<=_ep[0]<=2.7,str(_ep))
openitem('D47: the MAX31790 pad drawing (21-0139) was not opened (outline numbers come from a maker sheet that copies the T2844-1 table); check the pads against the first part. Transistor switching at 25 kHz moves the fan setting a few percent (guess)')
_j={n['pad']:n['net'] for n in nets if n['ref']=='J_LINK'}
flag('link pins as agreed',[_j[str(k)] for k in range(1,17)]==['VBAT_AUX']*3+[G,'+5V_LINK','PDN_PRI_I2C_SDA',G,'LINK_LOOP']+['VBAT_AUX']*2+[G]*2+['PDN_PRI_I2C_SCL','AUX_EN',G,'LINK_LOOP'])
flag('the arm loop is only joined at the link plug (one wire on this board)',sorted(q for q,d in ref_pads.items() if 'LINK_LOOP' in d.values())==['J_LINK'])
flag('D81: AUX_EN controls both high-side stages',
     ref_pads['R_BUCK_EN']=={'1':'AUX_EN','2':'BUCK_EN'}
     and ref_pads['R_BUCK_EN_PD']=={'1':'BUCK_EN','2':G}
     and ref_pads['U_BUCK']['1']==ref_pads['U_OVP']['6']=='BUCK_EN'
     and ref_pads['Q_OTP']=={'1':'OTP_OFF','2':G,'3':'BUCK_EN'})
ck('D81: minimum LM5146 enable with 8 V and 114 kΩ motor-core source (V)',
   8*R('R_BUCK_EN_PD')*.99/(114e3+R('R_BUCK_EN')*1.01+R('R_BUCK_EN_PD')*.99), 1.236)
from power_sequence import soft_start, undervoltage
voltage_uvlo = undervoltage(R)
flag('D85: the spare comparator senses the battery and inhibits the buck',
     ref_pads['U_OTP']['5']=='VBAT_UV_SENSE'
     and ref_pads['U_OTP']['6']=='THERM_STOP_THRESHOLD'
     and ref_pads['U_OTP']['7']=='BUCK_EN'
     and ref_pads['R_VBAT_UV_T']=={'1':'VBAT_AUX','2':'VBAT_UV_SENSE'}
     and ref_pads['R_VBAT_UV_B']=={'1':'VBAT_UV_SENSE','2':G}
     and ref_pads['R_VBAT_UV_H']=={'1':'BUCK_EN','2':'VBAT_UV_SENSE'})
ck('D85: buck disabled with AUX_EN floating even at 80 V (V)',voltage_uvlo['en_open_max'],None,1.164)
ck('D85: maximum battery UVLO re-enable (V)',voltage_uvlo['rising'][1],None,30)
ck('D85: battery UVLO opens before output dropout at 12 V (V)',voltage_uvlo['falling'][0],15)
ck('D85: guaranteed battery UVLO hysteresis (V)',voltage_uvlo['hysteresis'][0],.4)
print('   battery UVLO nominal on, off, hysteresis:', tuple(round(v,2) for v in voltage_uvlo['nominal']))
uv_gain = 1+R('R_OVP_UV_T')/R('R_OVP_UV_B')
raw_min_average = .792*(1+R('R_BUCK_FB_T')/R('R_BUCK_FB_B')*(1-fb_tolerance)/(1+fb_tolerance))
ck('D85: raw UVLO recovery threshold below the settled buck output (V)',
   (.5075+.032)*uv_gain*1.036,None,raw_min_average)
ck('D85: raw UVLO falling threshold below minimum regulated voltage and ripple (V)',
   .5075*uv_gain*1.036,None,raw_min_average-raw_ripple_peak)
ck('D85: minimum raw UVLO hysteresis (V)',.020*uv_gain/1.036,.39)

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
orin_dvdt = float(logic_parts['C_ORIN_DVDT'].split('nF',1)[0])*1e-9
logic_c = logic_caps('+12V_LOGIC','+12V_ORIN_IN')
ss, i_raw, stages, gate_full, cutoff, (delay,delay_min) = soft_start(
    R,C,capacitance_on('BUCK_RAW'),capacitance_on(SUP12),logic_c,capacitance_on('+12V_USBC'),
    [capacitance_on(net) for net in fans],orin_dvdt,logic_caps('+12V_ORIN_OUT'))
ck('D85: raw buck charging current (A)',i_raw,None,IBR)
print(f'   buck SS nominal {1e3*ss[1]:.1f} ms, range {1e3*ss[0]:.2f}–{1e3*ss[2]:.2f} ms')
ck('D85: group-enable delay starts the logic and fans after the pass gate ramps (ms)',
   1e3*delay_min,1e3*gate_full)
flag('D85: passive startup delay and eFuse slew capacitors are wired',
     ref_pads['C_FAN_EN']=={'1':'FAN_EN','2':G}
     and ref_pads['U_LOGIC_EFUSE']['6']=='FAN_EN'
     and all(ref_pads[f'U_FAN_EFUSE_{k}']['7']==ref_pads[f'C_FAN_DVDT_{k}']['1']==f'FAN{k}_DVDT'
             and ref_pads[f'C_FAN_DVDT_{k}']['2']==G for k in (1,2)))
# Same TPS25981 1.102 kΩ characterization used by logic/verify.py.
orin_ilm = sum(float(re.match(r'[0-9.]+', logic_parts[ref])[0])
              * (1000 if 'k ' in logic_parts[ref] else 1)
              for ref in ('R_ORIN_ILM','R_ORIN_ILM_B'))
orin_min = (6585/orin_ilm)*5.43/5.98/1.01
limits = {'output switch':IBR, 'fan 1':FL[0][2]-FAN_RATING, 'fan 2':FL[1][2]-FAN_RATING,
          'logic':ILO-ILOG, 'USB-C':UL[2], 'Orin':orin_min}
for stage, values in stages.items():
    description = f'{stage}, {values["cap_uf"]:.1f} µF at {values["max_v_ms"]:.3f} V/ms'
    ck(f'D85: charging current (A) for {description}',values['inrush_a'],None,limits[stage])
    print(f'   {stage}: nominal {values["nominal_v_ms"]:.3f} V/ms')
ck('D85: overlapping main-rail and USB-C capacitor charging (A)',
   sum(stages[s]['inrush_a'] for s in ('output switch','USB-C')),None,IBR)
ck('D85: fans and logic after the main ramp, including their capacitor currents (A)',
   guaranteed+sum(stages[s]['inrush_a'] for s in ('fan 1','fan 2','logic','USB-C')),None,IBR)
print(f'   gate fast-off charge estimate {1e6*cutoff:.2f} µs at the specified gate-charge test point')
flag('D85: expander P2 can disable USB-C without dropping the buck or fans',
     ref_pads['U_USB_IOX']['6']=='USB_SEQUENCE_OFF'
     and ref_pads['Q_USB_SEQUENCE_OFF']=={'1':'USB_SEQUENCE_OFF','2':G,'3':'USBC_EN'}
     and ref_pads['R_USB_SEQUENCE_PD']=={'1':'USB_SEQUENCE_OFF','2':G}
     and ref_pads['U_USBC_EFUSE']['1']=='USBC_EN')
openitem('D85: scope the loaded ramps, pass MOSFET turn-off and branch release. Measure the connected fan and Orin capacitance and confirm the gate capacitor bias allowance')
openitem('D85: confirm early heartbeat stop and the upstream hold of AUX_EN, VBAT_AUX and +5V_LINK through supervisor release or the motor-core timeout')
openitem('D81: short the high-side switch on a current-limited fixture to measure peak protected voltage and disconnect timing')
flag('X-1: 12 V light on the supply output',ref_pads.get('R_LED_12V')=={'1':'+12V_SUP','2':'LED_12V_A'} and ref_pads.get('LED_12V')=={'1':LG,'2':'LED_12V_A'} and P['LED_12V']['mpn']=='KT-0603R')
ck('X-1: 12 V light current (mA; part 20)',(12-2)/R('R_LED_12V')*1e3,1,10)
print('-- G18: limiter between the 12 V supply and the logic outlet')
u=ref_pads['U_LOGIC_EFUSE']
flag('G18: supply output and the plug are different nets joined only by the limiter',u['1']==u['2']==u['3']==u['16']==u['25']=='+12V_SUP' and {k for k,n in u.items() if n=='+12V_LOGIC'}=={str(k) for k in range(17,25)} and {q for q,d in ref_pads.items() if '+12V_LOGIC' in d.values()}=={'U_LOGIC_EFUSE','J_UMBILICAL_PDN_XT60','TP_12V_LOGIC','D_LOGIC_OUT'})
flag('G18: limit resistors, retry, slew, supervisor-free enable',ref_pads['R_LOGIC_ILM']==ref_pads['R_LOGIC_ILM_B']=={'1':'LOGIC_ILM','2':LG} and u['6']=='FAN_EN' and u['8']=='LOGIC_ILM' and u['10']=='LOGIC_RTRY' and u['11']==LG)
print(f'   limit {ILO:.2f} .. {IHI:.2f} A, nominal {logic_limit_nominal:.2f}')
ck('G18: lowest limit vs the shared table, logic + Jetson (A)',ILO,ILOG+.0); ck('G18: highest limit vs the limiter rating (A; 24 A fault-current)',IHI,None,24)
import fnmatch as _fn
NC=list(csv.DictReader(open(f'{HERE}/netclasses.csv')))
def ncur(net):
    m=[c for c in NC if any(_fn.fnmatchcase(net,p) for p in c['nets'].split())]; s=[c for c in m if c['nets']!='*'] or m
    return float(s[0]['current_a'])
NEED={'+12V_SUP':IBR,G:IBR,'+12V_LOGIC':IHI,'+12V_USBC':UL[3],'FAN1_12V':FL[0][3],'FAN2_12V':FL[1][3],'PDN_PD1_VBUS':3*1.0833*1.03,'PDN_PD1_VOUT':3*1.0833*1.03,'PDN_PD1_SW1':UL[3],'PDN_PD1_SW2':UL[3]}
for n_,a_ in NEED.items(): ck(f'F06: declared current of {n_} against its load (A)',ncur(n_),a_*.999)
from protection import PRECISION_STOP_DIVIDER_TOL, brake_thresholds, parallel, thresholds
print('-- D84: total output-current shedding and hardware temperature cutoffs')
flag('D84: current monitor senses across the shunt before all branch splits',
     ref_pads['U_OUT_SENSE']=={'1':G,'2':G,'3':'PROT_5V','4':'OVP_SENSE','5':SUP12,'6':'TOTAL_MONITOR'}
     and ref_pads['R_IMON_S']=={'1':'TOTAL_MONITOR','2':'TOTAL_FILTER'} and not u['9'])
flag('D84: both cut signals reach the USB-C branch enable through Schottky diodes',
     ref_pads['U_USB_CUT']=={'1':'CURRENT_OK','2':'TOTAL_FILTER','3':'CURRENT_THRESHOLD','4':G,
                           '5':'THERM_SHED_THRESHOLD','6':'THERM_SENSE','7':'TEMP_OK','8':'PROT_5V'}
     and ref_pads['D_USB_SHED']=={'1':'CURRENT_OK','2':'TEMP_OK','3':'USBC_EN'}
     and ref_pads['U_USBC_EFUSE']['1']=='USBC_EN')
flag('D84: the thermostat stays powered when the buck is off and drops both enable pins',
     ref_pads['RT_BUCK']=={'1':'CUT_REF','2':'THERM_SENSE'}
     and ref_pads['R_PROT_FEED']=={'1':'+5V_LINK','2':'PROT_5V'}
     and ref_pads['R_CUT_REF']=={'1':'PROT_5V','2':'CUT_REF'}
     and ref_pads['U_OTP']['8']=='PROT_5V' and ref_pads['U_OTP']['1']=='OTP_OFF'
     and ref_pads['U_OVP']['6']==ref_pads['U_BUCK']['1']==ref_pads['Q_OTP']['3']=='BUCK_EN')
flag('D84: whole-output thermostat uses the precision divider',
     P['R_STOP_REF']['lcsc']=='C2828650' and P['R_STOP_GND']['lcsc']=='C473256')
trip = thresholds(R,stop_divider_tolerance=PRECISION_STOP_DIVIDER_TOL)
ck('D84: total current trip low corner including protected gate bias (A)',trip['trip_a'][0],guaranteed+.033)
ck('D84: total current trip high corner (A)',trip['trip_a'][1],None,IBR)
ck('D84: hysteresis exceeds the USB-C branch limit (A)',trip['min_hysteresis_a'],UL[3])
brake = brake_thresholds(R)
ck('Bay USB-C returns at full normal battery voltage (V)',brake['brake_fall_v'][0],42.)
ck('Bay USB-C is shed before the braking envelope (V)',brake['brake_rise_v'][1],None,58.8)
ck('Bay minimum brake-shed hysteresis (V)',brake['brake_hysteresis_min_v'],0.)
ck('Bay LM2903B low at hot corner against USB-C eFuse UVLO (V)',.55,None,1.076)
# LM2903B requires one input within its common-mode range. The battery
# input can reach VCC. Bound the reference with the enable node at VCC.
brake_ref_high=(2.5*1.007/(R('R_BRAKE_RT')*.997125)+5.35/(R('R_BRAKE_H')*.9825))/(
    1/(R('R_BRAKE_RT')*.997125)+1/(R('R_BRAKE_RB')*1.002875)+1/(R('R_BRAKE_H')*.9825))
ck('Bay LM2903B brake reference stays within common-mode range (V)',
   brake_ref_high,0.,4.15-2.)
brake_bottom=parallel(R('R_BRAKE_B'),R('R_BRAKE_B_HI'))*1.002875
ck('Bay comparator maximum battery-sense voltage at 80 V (V)',
   80*brake_bottom/(R('R_BRAKE_T')*.9825+brake_bottom),None,4.15)
flag('Brake voltage comparator pulls down only the USB-C enable',
     P['U_BRAKE_SHED']['mpn']=='LM2903BIDR'
     and ref_pads['U_BRAKE_SHED']=={'1':'USBC_EN','2':'BRAKE_SENSE','3':'BRAKE_REF','4':G,
                                  '5':G,'6':'CUT_REF','7':'','8':'PROT_5V'}
     and ref_pads['R_BRAKE_T']=={'1':'VBAT_AUX','2':'BRAKE_SENSE'}
     and all(ref_pads[ref]=={'1':'BRAKE_SENSE','2':G} for ref in ('R_BRAKE_B','R_BRAKE_B_HI')))
flag('LTC4368 FAULT goes to telemetry expander P3 with its own pull-up',
     ref_pads['U_OVP']['7']==ref_pads['U_USB_IOX']['7']=='OVP_FAULT_N'
     and ref_pads['R_OVP_FAULT_PU']=={'1':'+3V3_TELEM','2':'OVP_FAULT_N'}
     and cnt['OVP_FAULT_N']==3)
ck('Maximum fault sink current (mA, LTC4368 low-level test limit)',
   1e3*3.3*1.05/(R('R_OVP_FAULT_PU')*.99),None,.5)
openitem('Bay: measure the brake comparator and eFuse release and cutoff delays while switching at rated load')
ck('D84: lowest whole-output trip above highest USB-C thermal trip (°C)',
   trip['all_hot'][0]-trip['usb_hot'][1],0)
ck('D84: USB-C minimum thermal hysteresis (°C)',trip['usb_hysteresis_c'],0)
ck('D84: whole-output minimum thermal hysteresis (°C)',trip['all_hysteresis_c'],0)
ck('Logic limiter carries logic plus Jetson if its fast limit fails (A)',ILO,13.65)
openitem('D84: measure current cutoff timing at a full load step and substrate-to-thermistor tracking on the clamped board')

flag('D81: raw capacitors return to the common plane',
     all(ref_pads[f'C_RAW_{k}']=={'1':'BUCK_RAW','2':G} for k in range(1,5)))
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
       max(switching(v,i)['polymer_a'] for v,i in ((30.,20.),(42.,20.),(58.8,20.))),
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
     and (tl['1'],tl['2'],tl['3'],tl['4'])==('LOGIC_GND','XIAO_SUP_3V3_LOCAL','SUP_I2C_SDA','SUP_I2C_SCL'))
umb=[x for x in LN if x['ref']=='J_UMBILICAL_LOGIC_XT60' and x['pad']=='1'][0]['net']; flag('12 V plug pin 1 is +12 V on both',umb=='+12V_LOGIC' and [x['net'] for x in nets if x['ref']=='J_UMBILICAL_PDN_XT60' and x['pad']=='1']==['+12V_LOGIC'])
openitem('link plug: 5 A per contact (about 11 A over 5) is a guess; the maker gives 9 A for one contact. Measure temperature')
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
flag('F10: every part over 5 mm is treated as an obstacle, with the converter',all(TALL.search(x) for x in(P['L_BUCK']['footprint'],P['C_BUCK_IN']['footprint'],P['J_UMBILICAL_PDN_XT60']['footprint'])))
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
PADW={'VBAT_AUX': 1.75, '+12V_SUP': 0.24, '+12V_LOGIC': 0.24, '+12V_USBC': 0.3, 'PDN_PD1_SW1': 0.3, 'PDN_PD1_VBUS': 0.6, 'PDN_PD1_VOUT': 0.4, 'FAN1_12V': 0.3, G: 0.24}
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
