#!/usr/bin/env python3
"""Rev B (decision P59) sense stages of the motor core, proven in ngspice beside a closed-form bound.

The stages replace ratio thresholds that divided two large voltages (resistor error x 60 V swamped a small difference)
with stages that sense the small difference directly. Circuit values are read from electronics/pdn/parts.csv and the
wiring follows electronics/pdn/netlist.csv. Each stage has a closed-form bound (our arithmetic over datasheet limits)
and an ngspice run with makers' models, run unchanged:
  TI LM2903B (SLCJ011, lm2903b.lib; validated in ../validate_vendor.py), onsemi MMBT5401LT1 and MMBT5551LT1 (MODPEX
  fits; the 5401 stands in for both halves of the Diodes DMMT5401, whose own model the maker's site did not serve),
  onsemi 1N4148WT. The LM4040A references are ideal sources at their datasheet corners. The gate driver is an ideal
  inverter: only its logic level matters to these thresholds. (TI's UCC27517 and LM5050-1 models hold TABLE sources;
  branch sim7 converts them to *_pwl.LIB files. Neither is needed here. lm2903b.lib has no TABLE sources and runs as shipped.)

Stages (P59 numbering):
  2  brake relative trigger: VBUS_MOTOR - VBAT_RAW through the matched pair Q_BK, the level shift and cascode Q_BKC
     and the sink Q_BK_SINK; on 0.70-0.93 V above the pack, release at least 0.30 V above it (0.24 V floor), 26-58.8 V packs.
  3  precharge-ready: VBAT_PROT - VBUS_MOTOR through Q_PR; ready 1.5-3.6 V below the pack (1.5: over twice the rail's
     0.5-0.7 V standby drop through R_PCH_CS; 3.6: the switch-on peak stays about 10 % under the lowest short trip).
  4  weak-pack check: lower pack by divider, upper pack by Q_TOP; each trips between 12.5 V (2.5 V/cell) and the
     level that lets a balanced or stand-in 10S pack run at 30 V.
  1  and the brake backup are plain dividers; verify.py bounds them, this script repeats the numbers.

Run (from this directory, venv of ../README.md): python revb.py [all|brake|edges|ready|weak|inputs]
Writes revb-inputs.csv, results/*.json, plots/*.png in this folder.
"""
import csv, hashlib, itertools, json, math, sys, urllib.request
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import spice  # noqa: E402
from refs import REFS  # noqa: E402

E = HERE.parents[2]
PARTS = {p['ref']: p for p in csv.DictReader(open(E / 'pdn/parts.csv'))}
NETS = {}
for n in csv.DictReader(open(E / 'pdn/netlist.csv')):
    NETS.setdefault(n['ref'], {})[n['pad']] = n['net']
(HERE / 'results').mkdir(exist_ok=True); (HERE / 'plots').mkdir(exist_ok=True)

# ---------------------------------------------------------------- sources
REFS.update({
    'DMMT': ('Diodes Inc. DMMT5401 datasheet DS30437 Rev. 9-2, March 2024',
             'https://www.lcsc.com/datasheet/lcsc_datasheet_1810261910_Diodes-Incorporated-DMMT5401-7-F_C154733.pdf '
             '(read: https://www.diodes.com/assets/Datasheets/DMMT5401.pdf)',
             '9f6a6294ac8d8f71fa2798d76a9f5504ffc8df01a7c26208197846d83ebdfca8'),
    'LM4040': ('TI LM4040-N datasheet SNOS633N, rev. N, August 2025', 'https://www.ti.com/lit/ds/symlink/lm4040-n.pdf',
               'c06c6337438bd950ee514ddd863070ab505f5d90e2dabf9ffc4c4a0843058ff6'),
    'MMBT5401': ('onsemi MMBT5401L datasheet MMBT5401LT1/D Rev. 16, November 2026',
                 'https://www.onsemi.com/pub/Collateral/MMBT5401LT1-D.PDF',
                 '07053cd7494ae62946e0ec3a95d3cb86b60cb4614e81437bbf556b6420cb6f06'),
    'CJ5401': ('Changjiang MMBT5401 (RANGE 200-300) datasheet, the fitted C8326',
               'https://www.lcsc.com/datasheet/lcsc_datasheet_1809140241_Jiangsu-Changjing-Electronics-Technology-Co---Ltd--MMBT5401-RANGE-200-300_C8326.pdf', ''),
    '1N4148W': ('ST-Semtech 1N4148W datasheet, the fitted C81598 (75 V, 1 uA at 75 V)',
                'https://www.lcsc.com/datasheet/lcsc_datasheet_1811061725_ST-Semtech-1N4148W_C81598.pdf', ''),
    'Q5401LIB': ('onsemi MMBT5401LT1.LIB (MODPEX, 2003; VAF=10)', 'https://www.onsemi.com/pub/Collateral/MMBT5401LT1.LIB',
                 '50770a74b8f840a6e7d9ae47bc09364e5c9db2e72f3487a3784ff9800e2271fd'),
    'Q5551LIB': ('onsemi MMBT5551LT1.LIB (MODPEX, 2003)', 'https://www.onsemi.com/pub/Collateral/MMBT5551LT1.LIB',
                 '6c2ecc752bccb8ef92bfdd75836d340d2f50586da74e4550f1ac58316ebd7c42'),
    'D4148LIB': ('onsemi 1N4148WT PSpice model (2024)', 'https://www.onsemi.com/pub/Collateral/1N4148.LIB',
                 'f96cb71a2bb9de8848f4069cd9f14754b5182ffb39a5c4f05a25d5113784e68c'),
    'UNIROYAL': ('UNI-ROYAL 0603WAF thick-film chip resistor, V.3 (12 Feb 2019) p.7: 1 %, +-100 ppm/K, soldering heat and load life +-1 % each',
                 'LCSC C25803 datasheet link (https://www.lcsc.com/product-detail/C25803.html); local copy datasheets/uniroyal-0603WAF.pdf, not committed', '11cd644d5d8a34a6d12775afb80bf58d8fc11f0c3b700dbd0f7a59942ceaa5ef'),
    'YAGEO_RT': ('Yageo RT series thin-film chip resistor, V.16 (6 May 2025) pp.8-9: 0.1 %, +-25 ppm/K, soldering heat and load life +-0.5 % each',
                 'LCSC C122538 datasheet link (https://www.lcsc.com/product-detail/C122538.html); local copy datasheets/yageo-RT0603.pdf, not committed', '0a729d144519a7021c82a0ef242b064e467c70d44afcf9eabd6c7ffdc4b673a3'),
    'INA237': ('TI INA237 power monitor, SBOSA20A (May 2022) p.5: VBUS gain error 0.3 %, drift 50 ppm/K, offset 5 mV, 100 uV/K',
               'https://www.ti.com/lit/ds/symlink/ina237.pdf', 'a8d114728e982774256de1c80abf46925ca6fc6427e875acdc6effd2e10a6109'),
})


def cite(key, where=''):
    doc, url, _ = REFS[key]
    return f"{doc}{', ' + where if where else ''}{'; ' + url if url else ''}"


VENDOR = {'MMBT5401LT1.LIB': 'Q5401LIB', 'MMBT5551LT1.LIB': 'Q5551LIB', '1N4148.LIB': 'D4148LIB'}


def fetch():
    for name, key in VENDOR.items():
        dst = spice.VENDOR / name
        if not dst.exists():
            url = REFS[key][1]
            dst.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())
        h = hashlib.sha256(dst.read_bytes()).hexdigest()
        if h != REFS[key][2]:
            sys.exit(f'{name}: sha256 {h} differs from {REFS[key][2]}')


def val(ref):
    s = PARTS[ref]['value'].replace('ohm', '').split()[0].rstrip('FH')
    mult = {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'M': 1e6}
    return float(s[:-1]) * mult[s[-1]] if s[-1] in mult else float(s)


def model_text(vaf=None, bf5401=None, bf5551=None):
    q5 = (spice.VENDOR / 'MMBT5401LT1.LIB').read_text()
    q6 = (spice.VENDOR / 'MMBT5551LT1.LIB').read_text()
    if vaf: q5 = q5.replace('VAF=10', f'VAF={vaf}')
    if bf5401: q5 = q5.replace('BF=200.269', f'BF={bf5401}')
    if bf5551: q6 = q6.replace('BF=350.458', f'BF={bf5551}')
    return q5 + '\n' + q6 + f"\n.include {spice.lib('1N4148.LIB')}\n.include {spice.lib('lm2903b.lib')}\n"


# ---------------------------------------------------------------- datasheet limits and our limits
# Resistor basis (P59, adopted 2026-12-09 for all boards): initial tolerance + TCR over the 65 K from 25 C to -40 or
# +85 C + the datasheet's change after soldering heat + its load-life change, added worst case.
#   1 % thick film, UNI-ROYAL 0603WAF (V.3, 12 Feb 2019, p.7): soldering heat +-(1.0 % + 0.05 ohm) (4.18, 260 C 10 s);
#   load life +-(1.0 % + 0.05 ohm) (4.25.1, 1000 h at rated voltage, 70 C). The sheet gives one test at rated power and
#   no curve against dissipation, and 1000 h unpowered at 155 C (4.23.2) is also +-1 %, so the life term is taken in
#   full whatever the part dissipates (our assumption; typical shifts are far smaller).
#   0.1 % thin film, Yageo RT0603 (V.16, 6 May 2025, pp.8-9): soldering heat +-(0.5 % + 0.05 ohm) (IEC 60115-1 4.18);
#   life +-(0.5 % + 0.05 ohm) (4.25.1, 1000 h at 70 C, rated voltage), and 1000 h unpowered at 155 C also +-0.5 %;
#   taken in full the same way. The 0.05 ohm terms are under 0.001 % at these values and are left out.
RTOL = .01 + 100e-6 * 65 + .01 + .01      # 1 % thick film: 3.65 %
RTOL_THIN = .001 + 25e-6 * 65 + .005 + .005   # 0.1 % thin film: 1.26 %
REFTOL = (19e-3 + 1.2e-3 + 2.3e-3) / 2.5   # LM4040A: +-19 mV over temp at 100 uA (SNOS633N 5.8 p.12), +1.2 mV to 1.33 mA,
                                            # 0.08 % thermal hysteresis + 120 ppm/1000 h: +-0.9 %
VIO, IIB = 4e-3, 50e-9            # LM2903B over -40..85 C (SLCS005AH 5.5/5.6): +-4 mV, -50 nA (out of the pin)
DQ = 0.020                        # DMMT5401 halves: VBE(sat) matched within 2 % max (DS30437 note 9) -> 2 % of 1 V max
DD = 0.010                        # two 1N4148W from one reel: OUR ASSUMPTION (no maker states a match)
QABS = 0.030                      # one transistor's VBE about the onsemi model: OUR ASSUMPTION for part-to-part spread
VCHOP = (13.1, 15.3)              # 1SMA4744A 13.8-15.8 V (parts.csv D_VCHOP notes) less one VBE of Q_VCHOP, 0.5-0.75 V
TEMPS = (-40, 25, 85)
# Current gain. The datasheets give hFE >= 50 at 1 mA and 25 C (DMMT5401 DS30437 p.2; onsemi MMBT5401L p.2) and typical
# curves only at 1 mA and above (DMMT5401 fig. 2). Below 1 mA and over temperature we take the SHAPE of the onsemi model
# (typical part, table below from ngspice at VCE 5 V) and scale it so that it meets the datasheet minimum at 1 mA, 25 C:
# beta_min(I, T) = 50/99.1 x beta_model(I, T). Highest gain: 300 (the fitted C8326 is graded 200-300; DMMT5401 max 240).
BTAB_I = (25e-6, 50e-6, 100e-6, 500e-6, 1e-3, 10e-3)
BTAB = {-40: (17.1, 21.9, 27.9, 46.9, 57.4, 91.6), 25: (35.0, 43.8, 54.3, 84.5, 99.1, 134.6), 85: (54.0, 66.0, 79.7, 116.3, 132.4, 163.2)}
BMIN_SCALE, BMAX = 50 / 99.1, 300
SPICE_BF = {-1: 600, 0: 200.269, 1: 60}   # model BF for the high / typical / low corners: hFE(10 mA) 234, (1 mA) 99 and 51


def beta_typ(i, T):
    return float(np.interp(math.log(i), [math.log(x) for x in BTAB_I], BTAB[T]))


def beta_cf(i, T, sign):
    return BMAX if sign < 0 else beta_typ(i, T) * (BMIN_SCALE if sign > 0 else 1)


INPUTS = [
    ('Circuit values', 'pdn/parts.csv', '', cite('NETLIST'), 'datasheet', 'high'),
    ('Resistor limit, 1 % thick film (stability basis)', f'+-{RTOL*100:.2f}', '%', cite('UNIROYAL', '1 % + 100 ppm/K x 65 K + soldering 1 % + life 1 % (life not scaled to dissipation: ours)'), 'datasheet', 'high'),
    ('Resistor limit, 0.1 % thin film (stability basis)', f'+-{RTOL_THIN*100:.2f}', '%', cite('YAGEO_RT', '0.1 % + 25 ppm/K x 65 K + soldering 0.5 % + life 0.5 %'), 'datasheet', 'high'),
    ('LM4040A over temperature', f'+-{REFTOL*100:.2f}', '%', cite('LM4040', '5.8 p.12: +-19 mV at 100 uA; 1 mV to 1 mA; 0.08 % hysteresis; 120 ppm'), 'datasheet', 'high'),
    ('LM2903B offset, bias', '+-4 mV, -50 nA', '', cite('LM2903B', '5.5 p.6, -40..85 C'), 'datasheet', 'high'),
    ('LM2903B model', 'lm2903b.lib', '', cite('LM2903BLIB'), 'vendor-model', 'validated in ../validate_vendor.py'),
    ('PNP model', 'Qmmbt5401lt1 (VAF 10 and 100)', '', cite('Q5401LIB'), 'vendor-model',
     'medium: a 2003 fit; VAF=10 is low for a 150 V part, so 100 is run too; stands in for DMMT5401 (VBE agrees with DMMT5401 fig. 4 within 20 mV at 0.1-1 mA)'),
    ('NPN model', 'Qmmbt5551lt1', '', cite('Q5551LIB'), 'vendor-model', 'medium'),
    ('Diode model', '1N4148WT', '', cite('D4148LIB'), 'vendor-model', 'medium'),
    ('Matched pair VBE', f'+-{DQ*1e3:.0f}', 'mV', cite('DMMT', 'p.2 note 9: 2 % max on VBE(sat), adjacent die'), 'datasheet',
     'medium: matching is specified at 10 mA; the pair runs near 1 mA'),
    ('Blocking diode match', f'+-{DD*1e3:.0f}', 'mV', 'Ours: two 1N4148W from one reel at equal current', 'our-estimate', 'low; bench item'),
    ('Single transistor VBE spread', f'+-{QABS*1e3:.0f}', 'mV', 'Ours: about the onsemi model', 'our-estimate', 'low; the windows are wide'),
    ('Current gain, lowest', '50 at 1 mA, 25 C, scaled by the model shape', '', cite('DMMT', 'p.2 hFE >= 50 at 1 mA') + '; ' + cite('MMBT5401', 'hFE >= 50 at 1 mA'), 'datasheet',
     'medium: below 1 mA and over temperature the shape is the onsemi model\'s'),
    ('Current gain, highest', BMAX, '', cite('CJ5401', 'hFE 200-300'), 'datasheet', 'high'),
    ('Model gain corners (BF)', '60 / 200.269 / 600', '', 'Ours: BF giving hFE 51 at 1 mA (datasheet minimum), the vendor value, and 234 at 10 mA', 'our-limit', 'medium'),
    ('VCHOP', f'{VCHOP[0]}-{VCHOP[1]}', 'V', 'Ours: 1SMA4744A 13.8-15.8 V (D_VCHOP notes) less a VBE of 0.5-0.75 V', 'datasheet', 'high'),
    ('Temperature', '-40, 25, 85', 'C', "Parts' rated range (P59)", 'our-limit', 'high'),
    ('Brake trigger window', 'release >= 0.24, hysteresis >= 0.29, nominal rail peak <= 60 at 58.8', 'V', cite('DEC', 'P59') + '; pdn/sim.py (rate and peak)', 'our-limit', 'medium; P59 first named 0.45-0.62 V on, which leaves too little hysteresis for the chopper rate (REPORT.md section 2)'),
    ('Precharge-ready window', '1.5-3.6', 'V below the pack', 'Ours (2026-12-09): 1.5 = over twice the 0.5-0.7 V the rail settles below the pack at the 0.48 A standby load through R_PCH_CS 1 ohm; 3.6 keeps the switch-on peak (step / loop resistance, pdn/sim.py) about 10 % under the 160 A lowest short trip', 'our-limit', 'medium'),
    ('Weak-pack window', f'12.5 to {(28.0-(28.0*.006+.011))/2:.2f}', 'V per 5S pack', 'Owner 2026-12-09: 2.5 V/cell is Milwaukee\'s M18 cutoff (source pending); the top is half the INA237\'s lowest 10S cutoff (P60: 2.8 V/cell), so two balanced packs reach that cutoff first; ' + cite('INA237', 'VBUS'), 'owner', 'medium'),
    ('Edge amplitude on VBUS_MOTOR', '0.5-5', 'V', 'Ours: swept, no layout extraction', 'our-estimate', 'low; bench item'),
]


def write_inputs():
    with open(HERE / 'revb-inputs.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'value', 'unit', 'source', 'kind', 'confidence']); w.writerows(INPUTS)


k_B = 1.380649e-23 / 1.602176634e-19
VT = lambda T: k_B * (T + 273.15)
tol = lambda v, s: v * (1 + s * RTOL)                 # the transistor stages use 1 % thick film only
rtol = lambda ref: RTOL_THIN if '0.1%' in PARTS[ref]['value'] else RTOL
tolr = lambda ref, s: val(ref) * (1 + s * rtol(ref))


def sim_tran(body, T, tstep, tstop, vectors, models):
    net = f"{body.splitlines()[0]}\n{models}\n" + '\n'.join(body.splitlines()[1:]) + \
          f"\n.temp {T}\n.options tnom=27\n.tran {tstep} {tstop} 0 {tstep}\n.save {' '.join(v for v in vectors if v != 'time')}\n.end"
    return spice.robust(net, vectors)


# ================================================================= stage 2: brake relative trigger
B = dict(RE=val('R_BK_E'), RS=val('R_BK_S'), RL=val('R_BK_L'), RH=val('R_BK_HYS'), RC=val('R_BK_C'), C=val('C_BK'),
         RK=val('R_BK_K2'), RF=val('R_BK_FB'), CF=val('C_BK_FB'))
FACTORS = ('RE', 'RS', 'RL', 'RH', 'ref', 'vio', 'dQ', 'dD', 'beta', 'vbn')


def brake_cf(Vb, T, s, vdrv, nD=2.0):
    """Closed form, independent of the SPICE models except for the gain shape. s: sign per factor (+1/-1/0).
    Loop: VBUS - VD2(IE2) - IE2*RE - VEB2(IE2) = VBAT_RAW - VD1(I1) - VEB1(I1); the cascode holds both collector-base
    voltages near 0 V, so no Early term. The 22 ohm input filters add R x (IE2 - I1). The output (Q_BKC half 2 collector) carries alpha^2 * IE2; the sink current
    I_S = (REF_CHOP - VBE)/R_BK_S is shared by Q1 and the base currents of Q2 and the cascode.
    Returns (trigger, release) in volts above the pack."""
    vt = VT(T)
    re, rs, rl, rh = tol(B['RE'], s['RE']), tol(B['RS'], s['RS']), tol(B['RL'], s['RL']), tol(B['RH'], s['RH'])
    vref = 2.5 * (1 + s['ref'] * REFTOL)
    vbe_n = 0.558 - 1.65e-3 * (T - 25) + s['vbn'] * QABS        # MMBT5551 at 1 mA (onsemi model)
    i_s = (vref - vbe_n) / rs
    rlp = rl * rh / (rl + rh); out = []
    for drv in (0.0, vdrv):
        iout = (vref + s['vio'] * VIO) / rlp - drv / rh - IIB
        beta = beta_cf(iout, T, s['beta']); a = beta / (beta + 1)
        ie2 = iout / (a * a)
        i1 = i_s - ie2 / (beta + 1) - ie2 * a / (beta + 1)
        out.append(ie2 * re + (1.11 + nD) * vt * math.log(ie2 / i1) + s['dQ'] * DQ + s['dD'] * DD + B['RF'] * (ie2 - i1))
    return out


def brake_bounds():
    rows = []
    for Vb, T, vd, nD in itertools.product((26, 58.8), TEMPS, VCHOP, (1.8, 2.5)):
        for sg in itertools.product((-1, 1), repeat=len(FACTORS)):
            s = dict(zip(FACTORS, sg)); on, off = brake_cf(Vb, T, s, vd, nD)
            rows.append((on, off, on - off, Vb, T, vd, sg))
    lo = min(rows, key=lambda r: r[0]); hi = max(rows, key=lambda r: r[0]); rl = min(rows, key=lambda r: r[1])
    return dict(on_min=lo[0], on_max=hi[0], off_min=rl[1], off_max=max(r[1] for r in rows),
                hys_min=min(r[2] for r in rows), hys_max=max(r[2] for r in rows),
                corner_on_min=lo[6], corner_on_max=hi[6], corner_off_min=rl[6], corner_off_min_vdrv=rl[5],
                T_on_min=lo[4], T_on_max=hi[4], T_off_min=rl[4])


def brake_net(T, s, vaf, vdrv, wave, extra=''):
    """Netlist from netlist.csv nodes (b = BK_B, x = BK_X, k = BK_K, c = BK_C, out = BK_OUT, e1/e2/n2 = BK_E1/E2/N2).
    wave: sources for VBAT_RAW (node raw) and VBUS_MOTOR (node bus)."""
    re, rs, rl, rh = tol(B['RE'], s['RE']), tol(B['RS'], s['RS']), tol(B['RL'], s['RL']), tol(B['RH'], s['RH'])
    vref = 2.5 * (1 + s['ref'] * REFTOL)
    return f"""brake relative trigger
{wave}
RFR raw rawf {B['RF']}
CFR rawf 0 {B['CF']}
RFB bus busf {B['RF']}
CFB busf 0 {B['CF']}
VCH vchop 0 {vdrv}
VREF refc 0 {vref}
VOS refp refc {s['vio'] * VIO}
XD1 rawf e1 1N4148WT
RK1 e1 b {B['RK']}
Q1 b b e1 Qmmbt5401lt1
Q6 x x b Qmmbt5401lt1
VSB refc qsb {s['vbn'] * QABS}
QS x qsb sn Qmmbt5551lt1
RS sn 0 {rs}
VDM busf busd {s['dD'] * DD}
XD2 busd n2 1N4148WT
RK2 n2 b {B['RK']}
RE n2 e2 {re}
VQM bq2 b {s['dQ'] * DQ}
Q2 k bq2 e2 Qmmbt5401lt1
Q5 c x k Qmmbt5401lt1
RC c out {B['RC']}
RL out 0 {rl}
CBK out 0 {B['C']}
RH drv out {rh}
IBX 0 out {IIB}
XCMP refp out vchop 0 chopn LM2903B
RPU vchop chopn 10k
BDRV d0 0 V={vdrv}*0.5*(1-tanh(20*(V(chopn)-{vdrv / 2})))
RDRV d0 drv 1
CDRV drv 0 20p
{extra}"""


def brake_models(s, vaf):
    return model_text(vaf=vaf, bf5401=SPICE_BF[s['beta']])


def brake_threshold(Vb, T, s, vaf, vdrv):
    """Slow ramp of VBUS from 0.3 V below the pack to 1.0 V above and back: trigger and release in volts."""
    t1 = 4e-3
    wave = f"VBAT raw 0 {Vb}\nVBUS bus 0 PWL(0 {Vb - .3} 0.2m {Vb - .3} {t1} {Vb + 1.0} {2 * t1 - .2e-3} {Vb - .3})"
    r = sim_tran(brake_net(T, s, vaf, vdrv, wave), T, '0.2u', 2 * t1, ['time', 'v(bus)', 'v(chopn)'], brake_models(s, vaf))
    t, vb, cn = r['time'], r['v(bus)'], r['v(chopn)']
    lo = cn < vdrv / 2
    k_on = np.where(lo & (t < t1))[0]
    k_off = np.where((~lo) & (t > t1))[0]
    on = vb[k_on[0]] - Vb if len(k_on) else float('nan')
    off = vb[k_off[0]] - Vb if len(k_off) and len(k_on) else float('nan')
    edges = int(np.sum(np.diff(lo.astype(int)) != 0))
    return on, off, edges


def _brake_job(args):
    Vb, T, sg, vaf, vdrv, tag = args
    s = dict(zip(FACTORS, sg))
    try:
        on, off, edges = brake_threshold(Vb, T, s, vaf, vdrv)
    except RuntimeError as e:
        return dict(Vb=Vb, T=T, vaf=vaf, vdrv=vdrv, corner=tag, error=str(e)[:200])
    cf = brake_cf(Vb, T, s, vdrv)
    return dict(Vb=Vb, T=T, vaf=vaf, vdrv=vdrv, corner=tag, on=on, off=off, edges=edges, cf_on=cf[0], cf_off=cf[1])


def run_brake():
    import multiprocessing as mp
    bd = brake_bounds()
    nom = tuple(0 for _ in FACTORS)
    corners = {'nominal': nom, 'on_min': bd['corner_on_min'], 'on_max': bd['corner_on_max'], 'off_min': bd['corner_off_min']}
    jobs = []
    for Vb, T, vaf in itertools.product((26, 30, 42, 58.8), TEMPS, (10, 100)):
        for tag, sg in corners.items():
            for vd in ((VCHOP[0], VCHOP[1]) if tag in ('nominal', 'off_min') else (14.3,)):
                jobs.append((Vb, T, sg, vaf, vd, tag))
    with mp.get_context('spawn').Pool(4) as pool:
        res = pool.map(_brake_job, jobs)
    ok = [r for r in res if 'on' in r]
    summary = dict(closed_form=dict((k, v) for k, v in bd.items() if not k.startswith('corner')),
                   spice=dict(on_min=min(r['on'] for r in ok), on_max=max(r['on'] for r in ok),
                              off_min=min(r['off'] for r in ok), off_max=max(r['off'] for r in ok),
                              hys_min=min(r['on'] - r['off'] for r in ok), hys_max=max(r['on'] - r['off'] for r in ok),
                              extra_edges=sum(r['edges'] != 2 for r in ok), runs=len(res), failed=len(res) - len(ok)),
                   corners={k: dict(zip(FACTORS, v)) for k, v in corners.items()}, runs=res)
    json.dump(summary, open(HERE / 'results/brake-thresholds.json', 'w'), indent=1)
    return summary


# ---------------------------------------------------------------- brake: faults and edges
def brake_faults():
    """DC states that must hold, at the hot corner (diode leakage highest) and 25 C: pack absent (brake on once VCHOP
    is up), precharge and robot off (off, emitter-base junctions not reversed beyond 1 V), reversed pack (off), and the
    heat in R_BK_C and the voltage on BK_OUT at a 97 V clamp peak with the pack absent."""
    s0 = {f: 0 for f in FACTORS}; out = {}; RBL = val('R_RAW_BLEED')
    cases = {
        'pack absent, rail 20 V, 40 uA Q_ID leak into VBAT_RAW (R_RAW_BLEED 330k)': (f'VBAT raw 0 0\nRBLEED raw 0 {RBL}\nIL 0 raw 40u\nVBUS bus 0 20', 14.3),
        'pack absent, rail 60 V (brake failed)': (f'VBAT raw 0 0\nRBLEED raw 0 {RBL}\nIL 0 raw 40u\nVBUS bus 0 60', 14.3),
        'precharge start, 58.8 V pack, rail 0 V (VCHOP absent)': ('VBAT raw 0 58.8\nVBUS bus 0 0.001', 0.001),
        'precharge, 58.8 V pack, rail 20 V': ('VBAT raw 0 58.8\nVBUS bus 0 20', 14.3),
        'running, 58.8 V pack, rail 0.5 V below (motoring)': ('VBAT raw 0 58.8\nVBUS bus 0 58.3', 14.3),
        'reversed pack -58.8 V, rail 0 V': ('VBAT raw 0 -58.8\nVBUS bus 0 0.001', 0.001),
        'clamp peak: pack absent, rail 97 V': (f'VBAT raw 0 0\nRBLEED raw 0 {RBL}\nVBUS bus 0 97', 15.3),
    }
    for T in (25, 85):
        for name, (wave, vd) in cases.items():
            net = brake_net(T, s0, 100, vd, wave, extra='ILK2 n2 busd 2u\nILK1 e1 rawf 2u' if T == 85 else '')
            vec = ['v(chopn)', 'v(out)', 'v(b)', 'v(e1)', 'v(e2)', 'v(n2)', 'v(raw)', 'v(bus)', 'v(k)', 'v(c)', 'v(x)', 'v(sn)']
            r = sim_tran(net, T, '1u', 2e-3, vec, brake_models(s0, 100))
            g = {k: float(v[-1]) for k, v in r.items()}
            ie = (g['v(n2)'] - g['v(e2)']) / B['RE']; irc = (g['v(c)'] - g['v(out)']) / B['RC']
            out[f'{name}, {T} C'] = dict(brake_on=bool(vd > 1 and g['v(chopn)'] < vd / 2), bk_out=g['v(out)'],
                                        veb1_reverse=g['v(b)'] - g['v(e1)'], veb2_reverse=g['v(b)'] - g['v(e2)'],
                                        d_bus_reverse=g['v(n2)'] - g['v(bus)'], d_raw_reverse=g['v(e1)'] - g['v(raw)'],
                                        p_RE_mW=ie ** 2 * B['RE'] * 1e3, p_RC_mW=irc ** 2 * B['RC'] * 1e3,
                                        p_sink_mW=(g['v(x)'] - g['v(sn)']) * g['v(sn)'] / B['RS'] * 1e3, vbat_raw=g['v(raw)'])
    json.dump(out, open(HERE / 'results/brake-faults.json', 'w'), indent=1)
    return out


def brake_edges():
    """Fast edges at 25 C, typical parts, 42 V pack.
    (a) Q_ID snap-off and load steps: VBAT_RAW steps by 5 or 20 V in 100 ns for 2 us with the rail held between the
        release and the trigger (0.38 V above). Reported: how long the brake is on, and comparator edges.
    (b) Chopper edges: every driver edge rings VBUS_MOTOR (10 MHz, 0.2 us decay, peak amp) differentially, and with
        both rails together (common mode), while the rail ramps slowly through the trigger and back. Two comparator
        edges = clean; more = chatter caused by the ringing."""
    s0 = {f: 0 for f in FACTORS}; res = {}; Vb = 42.0; mdl = brake_models(s0, 100)
    for amp in (5, 20):
        for sign in (-1, 1):
            wave = (f"VBAT raw 0 PWL(0 {Vb} 1m {Vb} {1e-3 + 1e-7} {Vb + sign * amp} 1.002m {Vb + sign * amp} 1.0021m {Vb} 3m {Vb})"
                    f"\nVBUS bus 0 {Vb + 0.38}")
            r = sim_tran(brake_net(25, s0, 100, 14.3, wave), 25, '20n', 3e-3, ['time', 'v(chopn)', 'v(out)'], mdl)
            lo = r['v(chopn)'] < 7.15
            res[f'VBAT_RAW {"dip" if sign < 0 else "rise"} {amp} V for 2 us, rail 0.38 V above'] = dict(
                brake_on_us=float(np.sum(np.diff(r['time'])[lo[1:]]) * 1e6), edges=int(np.sum(np.diff(lo.astype(int)) != 0)))
    t1 = 2e-3
    for amp, cm in [(a, 0) for a in (0.5, 1, 2, 5)] + [(1, c) for c in (2, 5, 10, 20)]:
        # series RLC (10 MHz, tau 0.2 us) driven by the driver step; its resistor voltage is the ring, scaled to 'amp'
        tank = (f"BST st 0 V=V(drv)/14.3\nLR st rl 2.53u\nCR rl rm 100p\nRR rm 0 25.3\n"
                f"BRING ring 0 V={amp / 0.157}*V(rm)\n")
        wave = (f"VBASE bb 0 PWL(0 {Vb + .2} {t1} {Vb + .9} {2 * t1} {Vb + .2})\nBBUS bus 0 V=V(bb)+V(ring)\n"
                f"BRAW raw 0 V={Vb}+{cm / amp}*V(ring)\n" + tank)
        try:
            r = sim_tran(brake_net(25, s0, 100, 14.3, wave), 25, '5n', 2 * t1, ['time', 'v(chopn)', 'v(ring)'], mdl)
        except RuntimeError as e:
            res[f'ring {amp} V diff, {cm} V common'] = dict(error=str(e)[:200]); continue
        lo = r['v(chopn)'] < 7.15
        res[f'ring {amp} V on the rail, {cm} V on both'] = dict(edges=int(np.sum(np.diff(lo.astype(int)) != 0)),
                                                              ring_peak=float(np.max(np.abs(r['v(ring)']))))
    json.dump(res, open(HERE / 'results/brake-edges.json', 'w'), indent=1)
    return res


# ================================================================= stage 3: precharge-ready
PR = dict(RE=val('R_PR_E'), RB=val('R_PR_B'), RC=val('R_PR_C'), RL=val('R_PR_L'), C=val('C_PR'))
RFACT = ('RE', 'RL', 'ref', 'vio', 'q', 'beta')


def ready_cf(Vb, T, s):
    """Ready (RUN_B released) when the collector current falls to (REF25+VIO)/R_PR_L:
    dV = VEB + IE*R_PR_E + IB*R_PR_B, IE = IC/alpha."""
    re, rl = tol(PR['RE'], s['RE']), tol(PR['RL'], s['RL'])
    ic = ((2.5 * (1 + s['ref'] * REFTOL) + s['vio'] * VIO) / rl + IIB)
    beta = beta_cf(ic, T, s['beta']); ie = ic * (beta + 1) / beta
    veb = 0.504 + 1.11 * VT(T) * math.log(ie / 25e-6) - 2.2e-3 * (T - 25) + s['q'] * QABS   # model: 0.504 V at 25 uA, 25 C
    vce = Vb - 3.5 - 2.5 - ic * PR['RC']     # Q_PR collector-emitter voltage at the trip
    early = -VT(T) * math.log(1 + vce / 10) if s.get('early') else 0.0   # VAF 10 (onsemi model) as the bound
    return veb + ie * re + ie / (beta + 1) * tol(PR['RB'], s['beta']) + early


def ready_bounds():
    v = [ready_cf(Vb, T, dict(zip(RFACT, sg), early=e)) for Vb, T, e in itertools.product((26, 58.8), TEMPS, (0, 1))
         for sg in itertools.product((-1, 1), repeat=len(RFACT))]
    return min(v), max(v)


def _ready_job(args):
    Vb, T, sg = args; s = dict(zip(RFACT, sg))
    re, rl = tol(PR['RE'], s['RE']), tol(PR['RL'], s['RL'])
    body = f"""precharge ready
VPROT prot 0 {Vb}
VBUS bus 0 PWL(0 {Vb - 8} 160m {Vb})
VREF ref 0 {2.5 * (1 + s['ref'] * REFTOL)}
VOS refp ref {s['vio'] * VIO}
V5 v5 0 5
RE prot pe {re}
VQ pe pe2 {s['q'] * QABS}
Q1 pc pb pe2 Qmmbt5401lt1
RB bus pb {tol(PR['RB'], s['beta'])}
RC pc sns {PR['RC']}
RL sns 0 {rl}
CPR sns 0 {PR['C']}
IBX 0 sns {IIB}
XCMP refp sns v5 0 runb LM2903B
RPU v5 runb 100k"""
    r = sim_tran(body, T, '20u', 160e-3, ['time', 'v(bus)', 'v(runb)', 'v(sns)'], model_text(bf5401=SPICE_BF[s['beta']]))
    # TI's model releases its output while an input is above VCC - 2 V (3 V here); the datasheet (SLCS005AH 5.6 note 1)
    # promises the proper output as long as the other input is in range, so the trip is the LAST low-to-high edge,
    # which happens with PR_SNS at 2.5 V, inside the range.
    lo = r['v(runb)'] < 2.5
    k = [i + 1 for i in np.where(lo[:-1] & ~lo[1:])[0]]
    dv = Vb - r['v(bus)'][k[-1]] if k else float('nan')
    return dict(Vb=Vb, T=T, signs=list(sg), dv=float(dv), cf=ready_cf(Vb, T, s),
                sns_start=float(r['v(sns)'][np.searchsorted(r['time'], 5e-3)]))


def run_ready():
    import multiprocessing as mp
    lo, hi = ready_bounds()
    sets = ((-1,) * 6, (1,) * 6, (0,) * 6, (-1, 1, -1, -1, -1, -1), (1, -1, 1, 1, 1, 1))
    jobs = [(Vb, T, sg) for Vb, T in itertools.product((26, 30, 42, 58.8), TEMPS) for sg in sets]
    with mp.get_context('spawn').Pool(4) as pool:
        res = pool.map(_ready_job, jobs)
    faults = {}
    for vp in (58.8, 80.0):
        body = f"""ready fault
VPROT prot 0 {vp}
VBUS bus 0 0
RE prot pe {PR['RE']}
Q1 pc pb pe Qmmbt5401lt1
RB bus pb {PR['RB']}
RC pc sns {PR['RC']}
RL sns 0 {PR['RL']}"""
        r = sim_tran(body, 25, '1u', 10e-6, ['v(sns)', 'v(pe)'], model_text())
        ie = (vp - r['v(pe)'][-1]) / PR['RE']
        faults[f'VBAT_PROT {vp} V, rail empty'] = dict(pr_sns=float(r['v(sns)'][-1]), p_RE_mW=float(ie ** 2 * PR['RE'] * 1e3))
    summary = dict(closed_form=dict(min=lo, max=hi), spice=dict(min=min(r['dv'] for r in res), max=max(r['dv'] for r in res)),
                   faults=faults, runs=res)
    json.dump(summary, open(HERE / 'results/ready.json', 'w'), indent=1)
    return summary


# ================================================================= stage 4: weak-pack check
W = dict(MT=val('R_MID_T'), MB=val('R_MID_B'), E=val('R_TOP_E') + val('R_TOP_E2'), L=val('R_TOP_L'), BI=val('R_TOP_BIAS'))
W_REF = dict(MT=('R_MID_T',), MB=('R_MID_B',), E=('R_TOP_E', 'R_TOP_E2'), L=('R_TOP_L',))
wt = lambda k, s: sum(tolr(r, s) for r in W_REF[k])    # each leg by its parts' own basis
RMW = 1e3      # D45: 1 kohm in series with the middle wire inside the adapter
STANDIN = (49.9e3, 73.2e3)   # G3 two-wire 10S adapter (P60): 49.9k from + (rev A 47k) and 73.2k to - (0.1 %); see REPORT.md
V_MAIN_HI = 28.0 * 1.006 + 0.011   # P60: the INA237's highest 10S cutoff (2.8 V per cell, gain 0.3 % + 50 ppm/K x 60 K, offset 5 mV + 100 uV/K x 60 K; SBOSA20A p.5); a two-wire 10S battery must run down to it
STANDIN_TOL = RTOL_THIN      # the adapter's resistors are 0.1 % (CONTRACT.md), taken on the RT0603 basis
WFACT = ('MT', 'MB', 'E', 'L', 'ref', 'vio', 'qp', 'qn', 'beta')


def upper_trip(T, s, vmid, early):
    """Upper-pack trip, measured from VBAT_PROT to the middle NODE at the board: the PNP's emitter sits
    VBE(Q_TOPN) - VEB(Q_TOP) above the node, so trip = VEB - VBE + IE x R_E with IE = IC/alpha, IC = (REF25+VIO)/R_TOP_L.
    Returns (trip, buffer base current)."""
    re, rl = wt('E', s['E']), wt('L', s['L'])
    ic = (2.5 * (1 + s['ref'] * REFTOL) + s['vio'] * VIO) / rl + IIB
    beta = beta_cf(ic, T, s['beta']); ie = ic * (beta + 1) / beta; ib = ie - ic
    i_n = (vmid - 0.55) / W['BI'] - ib                    # buffer emitter current
    veb = 0.593 + 1.11 * VT(T) * math.log(ie / 0.53e-3) - 1.95e-3 * (T - 25) + s['qp'] * QABS     # onsemi 5401 at 0.53 mA
    vbe = 0.558 + VT(T) * math.log(i_n / 1e-3) - 1.65e-3 * (T - 25) + s['qn'] * QABS             # onsemi 5551 at 1 mA
    vce = vmid - 2.5
    e = -VT(T) * math.log(1 + vce / 10) if early else 0.0          # Early term with VAF 10 (onsemi model) as the bound
    bn = 80 if s['beta'] > 0 else 300                               # MMBT5551 hFE >= 80 at 1 mA (onsemi); C2145 200-300
    return veb - vbe + ie * re + e, (i_n + ib) / (bn + 1)


def weak_cf():
    """Lower pack trips at (REF25 + VIO) x (R_MID_T + R_MID_B)/R_MID_B, read through the adapter's 1k.
    Upper pack: upper_trip() at the node, which sits (V_lower/122k + buffer base current) x 1k below the pack's
    middle, so the upper pack is read high by that much. G3 stand-in at the INA237's highest 10S cutoff (V_MAIN_HI): the upper share must be above the
    highest upper trip and the lower share above the highest lower trip."""
    lows, tops, si = [], [], []
    for sg in itertools.product((-1, 1), repeat=4):
        mt, mb = wt('MT', sg[0]), wt('MB', sg[1])
        v = (2.5 * (1 + sg[2] * REFTOL) + sg[3] * VIO) * (mt + mb) / mb
        lows += [v, v + RMW * v / (mt + mb)]
    for sg in itertools.product((-1, 1), repeat=len(WFACT)):
        s = dict(zip(WFACT, sg))
        for T, vmid, early in itertools.product(TEMPS, (12.5, 21.0), (0, 1)):
            v, ibn = upper_trip(T, s, vmid, early)
            tops.append(v - RMW * (vmid / (W['MT'] + W['MB']) - ibn))
            # stand-in: the node is the stand-in's divider with R_MID below and the buffer's base current
            for a, b in itertools.product((-1, 1), repeat=2):
                rt, rb = STANDIN[0] * (1 + STANDIN_TOL * a), 1 / (1 / (STANDIN[1] * (1 + STANDIN_TOL * b)) + 1 / (wt('MT', sg[0]) + wt('MB', sg[1])))
                k, ib = rb / (rt + rb), (ibn if vmid == 12.5 else 0) * rt * rb / (rt + rb)   # the buffer's base current loads the node
                mid = V_MAIN_HI * k - ib
                thr = (2.5 * (1 + sg[4] * REFTOL) + sg[5] * VIO) * (wt('MT', sg[0]) + wt('MB', sg[1])) / wt('MB', sg[1])
                # stop: the pack voltage at which the first of the two stages trips on the stand-in
                si.append((V_MAIN_HI - mid - v, (mid - thr) * wt('MB', sg[1]) / (wt('MT', sg[0]) + wt('MB', sg[1])),
                           max((v - ib) / (1 - k), (thr + ib) / k)))
    return dict(lower=(min(lows), max(lows)), upper=(min(tops), max(tops)),
                standin_main_upper_margin=min(x[0] for x in si), standin_main_lower_margin_at_MID_SNS=min(x[1] for x in si),
                standin_stop=(min(x[2] for x in si), max(x[2] for x in si)))


def weak_body(top, bot, T, s, mid='wire'):
    """s: signs in WFACT order; the gain sign picks the model BF in the caller. The trips are DC levels, so the two
    filter capacitors are 1 uF here (the board's C_MID 2.2 uF and C_TOP 10 uF set only the 40-47 ms ride-through) to
    let each 0.1 s run settle."""
    s = dict(zip(WFACT, s))
    mt, mb = wt('MT', s['MT']), wt('MB', s['MB'])
    re, rl = wt('E', s['E']), wt('L', s['L'])
    src = {'wire': f"VB0 midsrc 0 {bot}\nRMW midsrc mid {RMW}\nVTOP2 prot midsrc {top}",
           'open': f"VTOT prot 0 {top + bot}",
           'standin': f"VTOT prot 0 {top + bot}\nRS1 prot mid {STANDIN[0]}\nRS2 mid 0 {STANDIN[1]}",
           'nolead': f"VB0 midsrc 0 {bot}\nRMW midsrc mid {RMW}\nRPROT prot 0 10k"}[mid]
    return f"""weak pack
{src}
VREF ref 0 {2.5 * (1 + s['ref'] * REFTOL)}
VOS refp ref {s['vio'] * VIO}
V5 v5 0 5
RMT mid msns {mt}
RMB msns 0 {mb}
CM msns 0 1u
XDC prot tc 1N4148WT
VQN mid qnb {s['qn'] * QABS}
QN tc qnb tb Qmmbt5551lt1
RBI tb 0 {W['BI']}
RE prot te {re}
VQ te te2 {s['qp'] * QABS}
Q1 tsns tb te2 Qmmbt5401lt1
XDT tb te 1N4148WT
XDB tb mid 1N4148WT
RL tsns 0 {rl}
CT tsns 0 1u
XC1 msns refp v5 0 ok LM2903B
XC2 tsns refp v5 0 ok LM2903B
RPU v5 ok 10k"""


def _weak_job(args):
    kind, T, s = args
    lo, hi = 11.0, 16.0
    mdl = model_text(bf5401=SPICE_BF[s[8]])
    other = 21.0 if kind == 'upper' and s[2] == -1 else 15.0     # the low corner with a full lower pack (most load)
    def ok_at(v):
        top, bot = (v, other) if kind == 'upper' else (15.0, v)
        r = sim_tran(weak_body(top, bot, T, s), T, '0.5m', 0.1, ['v(ok)'], mdl)
        return r['v(ok)'][-1] > 2.5
    for _ in range(12):  # bisection on the pack voltage at which MID_OK rises
        m = (lo + hi) / 2
        lo, hi = (lo, m) if ok_at(m) else (m, hi)
    return dict(kind=kind, T=T, signs=list(s), trip=(lo + hi) / 2)


def run_weak():
    import multiprocessing as mp
    # signs in WFACT order: R_MID_T, R_MID_B, R_TOP_E, R_TOP_L, ref, VIO, VEB(Q_TOP), VBE(Q_TOPN), gain (+1 = lowest)
    sets = ((1, -1, 1, -1, 1, 1, 1, -1, 1), (-1, 1, -1, 1, -1, -1, -1, 1, -1), (0,) * 9)
    jobs = [(kind, T, s) for T in TEMPS for s in sets for kind in ('upper', 'lower')]
    with mp.get_context('spawn').Pool(4) as pool:
        res = pool.map(_weak_job, jobs)
    faults = {}; s0 = (0,) * 9
    for name, (top, bot, mid) in {'open middle wire, 12S at 50.4 V': (50.4, 0, 'open'),
                                  'open middle wire, 13S at 54.6 V': (54.6, 0, 'open'),
                                  'open middle wire, 12S at 36 V': (36.0, 0, 'open'),
                                  'G3 stand-in, 10S at 30.0 V': (15.0, 15.0, 'standin'),
                                  'G3 stand-in, 10S at 42.0 V': (21.0, 21.0, 'standin'),
                                  'two 5S packs at 15.0 V each': (15.0, 15.0, 'wire'),
                                  'middle wire live (21 V), main lead absent': (0, 21.0, 'nolead')}.items():
        for T, bs in itertools.product(TEMPS, (-1, 1)):
            r = sim_tran(weak_body(top, bot, T, s0, mid), T, '0.5m', 0.1, ['v(ok)', 'v(msns)', 'v(tsns)', 'v(mid)', 'v(te)', 'v(tb)', 'v(prot)'],
                         model_text(bf5401=SPICE_BF[bs]))
            g = {k: float(v[-1]) for k, v in r.items()}
            faults.setdefault(name, []).append(dict(T=T, gain='low' if bs > 0 else 'high', mid_ok=g['v(ok)'] > 2.5,
                                                     mid_sns=g['v(msns)'], top_sns=g['v(tsns)'], q_top_veb_reverse=g['v(tb)'] - g['v(te)'],
                                                     buffer_veb_reverse=g['v(tb)'] - g['v(mid)'], vbat_prot=g['v(prot)']))
    summary = dict(closed_form=weak_cf(),
                   spice=dict(upper=(min(r['trip'] for r in res if r['kind'] == 'upper'), max(r['trip'] for r in res if r['kind'] == 'upper')),
                              lower=(min(r['trip'] for r in res if r['kind'] == 'lower'), max(r['trip'] for r in res if r['kind'] == 'lower'))),
                   faults=faults, runs=res)
    json.dump(summary, open(HERE / 'results/weak.json', 'w'), indent=1)
    return summary


# ================================================================= stage 1 and the brake backup (dividers)
def dividers():
    def rng(top, bot):
        v = [(2.5 * (1 + sr * REFTOL) + sv * VIO) * (1 + sum(tolr(t, a) for t, a in zip(top, sg)) / sum(tolr(b, a) for b, a in zip(bot, sg[len(top):])))
             for sr, sv in itertools.product((-1, 1), repeat=2) for sg in itertools.product((-1, 1), repeat=len(top) + len(bot))]
        return min(v), max(v)
    top_ov, top_cb = ('R_OV_TOP', 'R_OV_T2'), ('R_CB_T1', 'R_CB_T2')
    rh = val('R_CHOP_HYS') + val('R_CHOP_HYS_2')
    hys = [vd * (tolr('R_CB_T1', a) + tolr('R_CB_T2', a)) / tol(rh, -a) for vd in VCHOP for a in (-1, 1)]
    return dict(ov_14s=rng(top_ov, ('R_OV_BOT',)), ov_10s=rng(top_ov, ('R_OV_BOT', 'R_OV_10S')),
                backup=rng(top_cb, ('R_CB_B',)), backup_hys=(min(hys), max(hys)))


def plot(br, rd, wk):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
    ok = [r for r in br['runs'] if 'on' in r]
    for tag, m in (('nominal', 'o'), ('on_min', 'v'), ('on_max', '^'), ('off_min', 's')):
        x = [r['Vb'] + (r['T'] / 40) for r in ok if r['corner'] == tag]
        ax[0].scatter(x, [r['on'] for r in ok if r['corner'] == tag], marker=m, s=14, label=f'trigger, {tag}')
        ax[0].scatter(x, [r['off'] for r in ok if r['corner'] == tag], marker=m, s=14, facecolors='none', edgecolors='k')
    for y, c in ((.24, 'r'),):
        ax[0].axhline(y, color=c, lw=.8, ls='--')
    cf = br['closed_form']
    ax[0].axhspan(cf['on_min'], cf['on_max'], color='b', alpha=.08, label='closed-form trigger range')
    ax[0].axhline(cf['off_min'], color='b', lw=.8, label='closed-form lowest release')
    ax[0].set(xlabel='pack V (offset by temperature)', ylabel='V above the pack', title='Brake trigger (filled) and release (open)')
    ax[0].legend(fontsize=6)
    ax[1].scatter([r['Vb'] + r['T'] / 40 for r in rd['runs']], [r['dv'] for r in rd['runs']], s=12)
    ax[1].axhspan(rd['closed_form']['min'], rd['closed_form']['max'], color='b', alpha=.08, label='closed form')
    ax[1].axhline(1.5, color='r', ls='--'); ax[1].axhline(3.6, color='r', ls='--')
    ax[1].set(xlabel='pack V', ylabel='V below the pack', title='Precharge ready (RUN_B release)'); ax[1].legend(fontsize=7)
    for kind, c in (('upper', 'C0'), ('lower', 'C1')):
        ax[2].scatter([r['T'] + (3 if kind == 'lower' else 0) for r in wk['runs'] if r['kind'] == kind],
                      [r['trip'] for r in wk['runs'] if r['kind'] == kind], s=12, c=c, label=f'{kind} pack, SPICE')
        ax[2].axhspan(*wk['closed_form'][kind], color=c, alpha=.08)
    ax[2].axhline(12.5, color='r', ls='--'); ax[2].axhline((28.0-(28.0*.006+.011))/2, color='r', ls='--')
    ax[2].set(xlabel='temperature C', ylabel='pack V', title='Weak-pack trip (MID_OK rises above)'); ax[2].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(HERE / 'plots/revb.png', dpi=110)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    fetch(); write_inputs()
    if what == 'inputs': sys.exit()
    out = {}
    if what in ('all', 'brake'): out['brake'] = {k: v for k, v in run_brake().items() if k in ('closed_form', 'spice')}
    if what in ('all', 'faults'): out['faults'] = brake_faults()
    if what in ('all', 'edges'): out['edges'] = brake_edges()
    if what in ('all', 'ready'): out['ready'] = {k: v for k, v in run_ready().items() if k != 'runs'}
    if what in ('all', 'weak'): out['weak'] = {k: v for k, v in run_weak().items() if k != 'runs'}
    if what in ('all', 'dividers'): out['dividers'] = dividers(); json.dump(out['dividers'], open(HERE / 'results/dividers.json', 'w'), indent=1)
    if what in ('all', 'plot'):
        plot(json.load(open(HERE / 'results/brake-thresholds.json')), json.load(open(HERE / 'results/ready.json')),
             json.load(open(HERE / 'results/weak.json')))
    print(json.dumps(out, indent=1, default=str)[:8000])
