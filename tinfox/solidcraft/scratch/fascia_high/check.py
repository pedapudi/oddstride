from concurrent.futures import ThreadPoolExecutor
import json

from study import HERE, run


def check(option):
    assembly = HERE / option / 'tinfox.sc'
    optics = ['SensorFascia', 'SensorBezel', 'CamL', 'CamR', 'CamCentre']
    neighbors = ['HeadCradle', 'LidarPuck', 'PrintBay', 'PrintBay (2)', 'Carrier', 'Carrier (2)']
    run(f'{option}_interference', 'exec', '--in', assembly, 'inspect.interference',
        json.dumps(dict(bodies=optics, against=neighbors, budget_s=30)))
    run(f'{option}_measure', 'exec', '--in', assembly, 'inspect.measure',
        json.dumps(dict(bodies=optics + ['HeadCradle', 'LidarPuck'])))
    print(option, flush=True)
    check_result = json.loads((HERE / f'{option}_interference.log').read_text())
    print({k: check_result[k] for k in ('count', 'checked', 'unchecked')}, flush=True)
    for pair in check_result['interferences']:
        print(pair['a'], pair['b'], pair['volume_mm3'], flush=True)
    for body in json.loads((HERE / f'{option}_measure.log').read_text())['bodies']:
        print(body['name'], body['closed'], body['bbox'], flush=True)


with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(check, ('h1', 'h2')))
