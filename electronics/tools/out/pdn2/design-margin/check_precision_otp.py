"""Recheck temperature cutoffs on the numerically identical fitted power network."""
import csv
import json
from pathlib import Path
import shutil

from bay_thermal import SERVICE_CASES, brake_thresholds, hashfile, scenarios, thermal, thresholds
from protection import PRECISION_STOP_DIVIDER_TOL


ROOT = Path(__file__).resolve().parent
BEFORE = ROOT/'superseded/before-precision-otp'
RELEASE = ROOT/'release'
BOARD = 'pdn2.kicad_pcb'
DIVIDER = {'R_STOP_REF','R_STOP_GND'}


def main():
    before_pcb = BEFORE/'cad'/BOARD
    after_pcb = RELEASE/'cad'/BOARD
    before_parts = BEFORE/'parts.csv'
    after_parts = ROOT/'source/pdn2/parts.csv'
    with before_parts.open() as source:
        before = {row['ref']:row for row in csv.DictReader(source)}
    with after_parts.open() as source:
        after = {row['ref']:row for row in csv.DictReader(source)}
    assert before.keys() == after.keys()
    assert {ref for ref in before if before[ref] != after[ref]} == DIVIDER

    # The CAD files differ only in the two hidden fabrication value labels.
    permitted = {(f'\t\t(property "Value" "{before[ref]["value"]}"\n'.encode(),
                  f'\t\t(property "Value" "{after[ref]["value"]}"\n'.encode()) for ref in DIVIDER}
    labels = [(old,new) for old,new in zip(before_pcb.read_bytes().splitlines(keepends=True),
                                         after_pcb.read_bytes().splitlines(keepends=True),strict=True)
              if old != new]
    assert len(labels)==len(permitted) and set(labels)==permitted

    old_resistance = thermal.resistor_values(before_parts)
    new_resistance = thermal.resistor_values(after_parts)
    assert all(old_resistance(ref) == new_resistance(ref) for ref in DIVIDER)
    old_trips = thresholds(old_resistance) | brake_thresholds(old_resistance)
    new_trips = thresholds(new_resistance,stop_divider_tolerance=PRECISION_STOP_DIVIDER_TOL) | brake_thresholds(new_resistance)
    different = {key for key in old_trips if old_trips[key] != new_trips[key]}
    assert different == {'all_hot','all_cool','all_hysteresis_c'}
    assert scenarios(old_trips) == scenarios(new_trips)

    # The copper and temperature fields solve the same loads and geometry.
    # Only the comparison of each service case with the thermostat changes.
    checked = RELEASE/'checked'
    prior = BEFORE/'checked'
    result = json.loads((prior/'thermal.json').read_text())
    post = json.loads((prior/'post.json').read_text())
    assert result['board_sha256'] == post['board_sha256'] == hashfile(before_pcb)
    assert result['thresholds'] == json.loads(json.dumps(old_trips))
    corners = result['max_miller_charge_cases']
    result['checks']['guaranteed_branches_stay_on'] = all(
        corners[k]['ntc_c'] < new_trips['all_hot'][0] for k in SERVICE_CASES)
    result['thresholds'] = new_trips
    for report in (result,post):
        report['heat_model_basis_sha256'] = report['board_sha256']
        report['board_sha256'] = hashfile(after_pcb)
    post['board'] = str(after_pcb.relative_to(Path.cwd()))
    post['thermal']['pass'] = all(result['checks'].values())
    post['thermal']['map_png'] = str((checked/'post-thermal.png').relative_to(Path.cwd()))
    assert post['thermal']['pass'], result['checks']
    shutil.copyfile(prior/'post-thermal.png',checked/'post-thermal.png')
    for name,report in (('thermal.json',result),('post.json',post)):
        (checked/name).write_text(json.dumps(report,indent=2)+'\n')
    print('Thermostat trip',new_trips['all_hot'],'°C')
    print('Highest service sensor temperature',max(corners[k]['ntc_c'] for k in SERVICE_CASES),'°C')


if __name__ == '__main__':
    main()
