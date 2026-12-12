from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from math import pi
import json
import sys

from build_variants import HERE, ROOT, cmd, read, run, write

STOCK = ROOT / 'build/asm_lite_D_match'
RENDERS = ROOT / 'renders'
VIEWS = {
    'studio': ([ -7, 0, -89], 1910, -0.57, 0.53, 0.36, 1600, 1050),
    'front': ([165, 0, 18], 12000, -pi/2, 0, 0.026, 1260, 820),
    'hip': ([262, 91, -5], 485, -2.79, -0.28, 0.245, 1260, 820),
}


def stock_recipe(name):
    return read(STOCK / 'recipes' / f'{name}-lite-D-match.json')['commands']


def assemble(option, folder, name, commands):
    script, design = (folder / f'{name}.{ext}' for ext in ('json', 'sc'))
    write(script, dict(commands=commands))
    run(option, f'{option}_{name}', 'run', script, '--quiet', '--save', design)
    return design


def capture(option, view, design, overrides=None):
    target, distance, yaw, pitch, fov, width, height = VIEWS[view]
    camera = dict(target=target, distance=distance, yaw=yaw, pitch=pitch, fov=fov)
    camera.update(overrides or {})
    out = RENDERS / f'fascia_alt_{option}_{view}.png'
    run(option, f'{option}_{view}', 'snapshot', '--in', design, '--out', out,
        '--width', width, '--height', height, '--no-grid', '--no-axes',
        '--quality', 'normal', '--camera', json.dumps(camera))


def render_full(option):
    folder = HERE / f'asm_lite_D_fascia_{option}'
    body = stock_recipe('body_group')
    part, = (c['params'] for c in body if c['params']['path'].endswith('/sensor_fascia.sc'))
    part['path'] = str(folder / 'sensor_fascia.sc')
    body_path = assemble(option, folder, 'body_group', body)
    commands = stock_recipe('tinfox')
    body_insert, = (c['params'] for c in commands if c['params'].get('path', '').endswith('/body_group.sc'))
    body_insert['path'] = str(body_path)
    assembly = assemble(option, folder, 'tinfox', commands)
    for view in ('studio', 'front'):
        capture(option, view, assembly)


if __name__ == '__main__':
    with ThreadPoolExecutor(3) as pool:
        for _ in pool.map(render_full, sys.argv[1:]):
            pass
