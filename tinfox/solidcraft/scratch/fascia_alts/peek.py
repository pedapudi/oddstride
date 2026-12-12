from concurrent.futures import ThreadPoolExecutor
import json
from build_variants import HERE, run


def snapshot(option):
    camera = dict(target=[269, 90, 3], distance=425, yaw=-2.92, pitch=-0.66, fov=0.22)
    design = HERE / f'asm_lite_D_fascia_{option}/front_hip.sc'
    run(option, f'{option}_peek', 'snapshot', '--in', design, '--out', HERE / f'{option}_peek.png',
        '--width', 900, '--height', 580, '--no-grid', '--no-axes', '--camera', json.dumps(camera))


with ThreadPoolExecutor(2) as pool:
    list(pool.map(snapshot, 'ac'))
