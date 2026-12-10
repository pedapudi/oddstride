#!/usr/bin/env python3
"""P64 candidate upper guard, under the same pin connections used in the fitted design."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'revb'))
import revb
import spice

TEMPS = (-40, 25, 85)
DIODE_MODEL = (HERE.parent/'vendor/BAV199.spice.txt').read_text()
BAV199 = DIODE_MODEL[DIODE_MODEL.index('.MODEL DI_BAV199'):].strip()
VECTORS = ('time', 'v(prot)', 'v(swd)', 'v(swbase)', 'v(swb)', 'v(swc)',
           'v(vb)', 'v(vcc)', 'v(inp)', 'v(tx)', 'v(tg)', 'v(tsns)', 'v(fault_n)',
           'v(mid)', 'v(five)', 'v(qc)', 'v(swrail)', 'i(vdrive)', 'i(viso)')
INPUT_FAULTS = ('peak-short', 'attach-short', 'dc-short')


def rail_loss(rate, pre=42):
    return f'PWL(0 {pre} 20m {pre} {0.02 + pre / rate:.12g} 0)'


def build(event, temp, change=True, force=None, supply_corner='nominal'):
    # P59 bounds and high C for stored charge. Fitted values are from the contract.
    high = supply_corner == 'high'
    low = supply_corner == 'low'
    rscale = 1 + revb.RTOL * (1 if low else -1 if high else 0)
    # R+O 2 mA VZ bins and p.2 temperature coefficients. Simulate fixed local
    # junction temperature per event so that ngspice's default BV coefficient
    # does not shift the same corner a second time.
    knee = ((31.5 if high else 28.5 if low else 30) + .0294 * (temp - 25)
            - (.0294 * 5 if low else 0) + (.0294 * 19 if high else 0))
    if not change:
        knee += 3
    fall = event in ('unplug', 'short', 'short-14s', 'review-drop', 'off')
    fault = event in (*INPUT_FAULTS, 'reverse', 'reverse-powered')
    battery, mid = (42, 21)
    en, five = ('5.3', '5')
    start, stop, step = .02, .03, '200n'
    if event == 'unplug':
        battery = rail_loss(100 / 176e-6)
    elif event in ('short', 'short-14s'):
        if event == 'short-14s':
            battery, mid = rail_loss(350e6, pre=58.8), 0
        else:
            battery = rail_loss(250e6)
        stop, step = .021, '100n'
    elif event == 'review-drop':
        battery = rail_loss(42 / .002)
    elif event == 'off':
        en, five = 'PWL(0 5.3 20m 5.3 20.001m 0)', 'PWL(0 5 20m 5 21m 0)'
    elif event in ('peak', 'peak-short', 'attach-short', 'insert'):
        battery = ('PWL(0 58.8 20m 58.8 20.001m 96.8 20.101m 96.8 20.102m 58.8)'
                   if event != 'insert' else 'PWL(0 0 20m 0 20.02m 82.2 20.1m 58.8)')
        en = '5.3' if event == 'peak-short' else '0'
        five = '5' if event == 'peak-short' else '0'
        mid = 'PWL(0 58.8 20m 58.8 20.001m 96.8 20.101m 96.8 20.102m 58.8)' if fault else 0
        stop, step = .0203, '100n'
        if event == 'attach-short':
            # An initially open middle contact first touches positive while the rail is at its clamp.
            # The operating point already settles the master-off circuit before this pulse.
            battery = 'PWL(0 58.8 100u 58.8 101u 96.8 201u 96.8 202u 58.8)'
            mid = 'PWL(0 0 120u 0 120.01u 96.8 201u 96.8 202u 58.8)'
            start, stop, step = .0001, .0003, '100n'
    elif event == 'dc-short':
        battery, mid = (58.8, 58.8)
    elif event in ('reverse', 'reverse-powered'):
        mid = -21
        if event == 'reverse':
            battery, en, five = (0, '0', '0')
    elif event in ('startup', 'low', 'low-upper', 'trip'):
        battery, mid = (25, 12.5) if event == 'low' else (33.5, 21)
        en = 'PWL(0 0 20m 0 20.005m 5.3)'
        five = 'PWL(0 0 20m 0 23m 5)'
        stop, step = .35, '10u'
        if event == 'startup':
            battery = 42
        if event == 'trip':
            en, five = '5.3', '5'
            battery = 'PWL(0 42 200m 42 201m 32)'
            stop = .34

    # Outside operating common-mode/output behavior is not a guarantee from
    # the TI macromodel. Drive both rail-end states independently for stress.
    if force is not None:
        drive = f'BOUT op 0 V={force}\nRout op amp 30\nBiq vcc 0 I=1.6m*max(0,min(v(vcc)/3,1))'
    elif event in ('startup', 'low', 'low-upper'):
        drive = ('Bamp amp 0 V=min(max(1000*(v(inp)-v(tx)),0),max(v(vcc)-1.61,0))\n'
                 'Biq vcc 0 I=1.6m*max(0,min(v(vcc)/3,1))')
    else:
        drive = ('XU inp tx vcc 0 amp LMX58B_LM2904B\n'
                 'Bspare vcc 0 I=0.8m*max(0,min(v(vcc)/3,1))')
    # The zener models represent tabulated knees, not maker SPICE files.
    # TI SLVSED6A §7.6. The TVS2700 SPICE model is encrypted. Bound its
    # upper knee by the 125 C 35 V clamp, even at milliamps. The lower
    # knee uses the 1 mA minimum and the nominal knee uses the typical.
    tvs_knee = 35 if high else 29.3 if low else 31.2
    # The catch diode is in the collector branch so C_TOP_V cannot dump into
    # a hard short through the follower's forward-biased base-collector junction.
    circuit = (
        'VISO prot dsrc 0\nXiso dsrc qc 1N4148WT\nXeb vcc vb 1N4148WT\nXpnp_eb swb swrail 1N4148WT\n'
        f'Rdrive en swbase {100e3*rscale}\nRshunt swbase 0 {47e3*rscale}\n'
        'Qdrive swd swbase 0 Qmmbt5551lt1\n'
        f'Dinp 0 inp TVSin\nCin inp 0 {100 if event == "attach-short" else 450}p\n'
        'Dgate tg tx DI_BAV199\nRg amp tg 10k\n'
        if change else
        'VISO prot qc 0\nRgb en swbase 0.01\nMdrive swd swbase 0 0 N7002\nRg amp tg .01\n'
    )
    # The current source tests the base leakage independently of the onsemi model.
    if change and temp == 85 and event in ('insert', 'peak'):
        circuit += 'Ileak swd swbase 2.55u\n'
    if change and temp == 85:
        circuit += 'Binput_leak inp 0 I=450n*min(1,max(v(inp),0))\n'
    if fault and event not in ('reverse', 'reverse-powered'):
        rmid = .01
    else:
        rmid = 990
    body = f"""Upper guard {event} at {temp} C ({'P64' if change else 'fitted'})
{revb.weak_models(1 if low else 0)}
VP prot 0 {battery}
Vmid midsrc 0 {mid}
Rmid midsrc mid {rmid}
Vdrive en 0 {en}
Vfive five 0 {five}
Bref ref 0 V=min(2.5,v(five))
{circuit}
Vswrail prot swrail 0
Qswitch swc swb swrail Qmmbt5401lt1
Rpull swrail swb {100e3*rscale}
Rsink swb swd {100e3*rscale}
Rbias swc vb {47e3*rscale}
Dz 0 vb Zsupply
Qfeed qc vb vcc Qmmbt5551lt1
Csupply vcc 0 {126.5e-9 if fall or low else 100e-9}
Rtopin mid inp {(39e3 if change else 10e3)*rscale}
{drive}
Rprs amp 0 200k
Rmidtop mid msns 203.333333k
Rmidbot msns 0 50k
Cmid msns 0 1u
Rfeed prot tx 70k
Mlevel tsns tg tx tx BSS84
Cgs tg tx 25p
Cgd tg tsns 5p
Cds tx tsns 5p
Cstray tx 0 10p
Rload tsns 0 13.7k
Cfilter tsns 0 {5.95e-6 if fall else 4.7e-6}
Bcomp fault_n 0 V=v(five)>4.51 && v(tsns)>v(ref)?v(five):0.08*min(v(five)/3,1)
Rfault five fault_n 4.7k
Cfault fault_n 0 100p
.model Zsupply D(IS=1e-12 BV={knee} IBV=2m RS=80)
.model TVSin D(IS=4e-13 N=1.25 BV={tvs_knee} IBV=1m RS=1)
{BAV199}
.model BSS84 PMOS(LEVEL=1 VTO={-2.3 if temp==-40 else -0.8 if temp==85 else -1.4} KP=.02 IS=1e-12 TNOM={temp})
.model N7002 NMOS(LEVEL=1 VTO=2.5 KP=.1)
.temp {temp}
.options method=gear reltol=0.001
.tran {step} {stop} {start-.00001} {step}
.save {' '.join(VECTORS[1:])}
.end
"""
    return body, start, stop


def simulate(event, temp, change=True, force=None, supply_corner='nominal'):
    body, start, stop = build(event, temp, change, force, supply_corner)
    name = f"{event}_{temp}_{'fix' if change else 'fitted'}"
    if force is not None:
        name += ('_falling_gate' if 'time' in force else
                 '_high_gate' if force != '0' else '_low_gate')
    path = HERE / 'decks' / f'{name}.cir'
    # The saved deck is portable when invoked from its own directory.
    path.write_text(body.replace(str(spice.VENDOR) + '/', '../../vendor/'))
    data = spice.robust(body, VECTORS)
    assert data['time'][-1] >= stop * .9999, name
    mask = data['time'] >= start
    v = lambda net: data[f'v({net})'][mask]
    t = data['time'][mask]
    answer = {'case': name, 'solver': spice.used[-1]}
    for key, values in {
        'prot': v('prot'), 'swd': v('swd'), 'pnp_veb': v('swrail')-v('swb'),
        'follower_veb': v('vcc')-v('vb'), 'follower_vec': v('vcc')-v('qc'),
        'inp': v('inp'), 'tx': v('tx'), 'tg': v('tg'), 'qtop_vgs': v('tg')-v('tx'),
        'drive_vbe': v('swbase'), 'vcc': v('vcc'), 'tsns': v('tsns'), 'fault_n': v('fault_n'),
        'base_drive_uA': -data['i(vdrive)'][mask]*1e6,
        'iso_mA': data['i(viso)'][mask]*1e3
    }.items():
        answer[key] = [round(float(values.min()), 7), round(float(values.max()), 7)]
    if event in ('startup', 'low', 'low-upper'):
        answer['final_common_mode_margin_v'] = round(float(v('vcc')[-1] - 2 - max(v('inp')[-1], v('tx')[-1])), 5)
        normal = (v('vcc') >= np.maximum(v('inp'), v('tx')) + 2)
        if np.any(normal):
            answer['valid_at_ms'] = round(float((t[np.flatnonzero(normal)[0]] - start)*1e3), 5)
        release = (v('fault_n') > 4)
        if np.any(release):
            answer['release_at_ms'] = round(float((t[np.flatnonzero(release)[0]] - start)*1e3), 5)
    if event == 'trip':
        cutoff = (t >= .2) & (v('fault_n') < .8)
        if np.any(cutoff):
            answer['trip_after_ms'] = round(float((t[np.flatnonzero(cutoff)[0]] - .2)*1e3), 5)
    return answer


def main():
    (HERE / 'decks').mkdir(exist_ok=True)
    cases = []
    for temp in TEMPS:
        corner = 'low' if temp == -40 else 'high' if temp == 85 else 'nominal'
        for event in ('startup', 'low', 'low-upper', 'trip', 'unplug', 'short', 'short-14s', 'off', 'peak',
                      'insert', *INPUT_FAULTS, 'reverse', 'reverse-powered'):
            gates = (None,) if event in ('startup', 'low', 'low-upper', 'trip') else ('0', 'max(v(vcc),0)')
            for gate in gates:
                cases.append((event, temp, True, gate, corner))
        cases.append(('short', temp, True, 'time<20m?max(v(vcc),0):0', corner))
    cases.extend((e, 25, False, force, 'nominal') for e, force in (
        ('peak', '0'), ('dc-short', 'max(v(vcc),0)'), ('review-drop', 'max(v(vcc),0)'),
        ('insert', '0')))
    if len(sys.argv) > 1:
        cases = [c for c in cases if c[0] in sys.argv[1:]]
    results = []
    for args in cases:
        results.append(simulate(*args))
        print(json.dumps(results[-1]), flush=True)
    for case in (row for row in results if '_fix' in row['case']):
        assert case['swd'][1] < 160 and case['drive_vbe'][0] > -6, case
        assert case['follower_veb'][1] < 6 and case['pnp_veb'][0] > -5, case
        assert max(map(abs, case['qtop_vgs'])) < 20, case
        assert case['vcc'][1] < 36 and case['tx'][1] < 40 and case['inp'][1] < 40, case
        if 'final_common_mode_margin_v' in case:
            assert case['final_common_mode_margin_v'] > 0, case
    (HERE / 'results.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
