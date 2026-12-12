from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import sys

import numpy as np

from build_variants import HERE, ROOT, cmd, read
from views import assemble, capture

sys.path.insert(0, str(ROOT / 'checks'))
from fastcheck import Kin

HARNESS = ROOT / 'scratch/topD/port_harness'
LEG = 'FL'


def witness():
    baseline = read(HARNESS / 'ReleaseInstalled.json')['commands']
    kin = Kin(read(HARNESS.parent / 'AftScene.json'))
    poses = read(ROOT / 'scratch/sweepD/joint_range.json')['poses']
    pose = next(p for p in poses if p['motion'] == 'self-right' and p['phase'] == '1.90.10')
    deltas = kin.deltas({LEG: kin.sc_values(LEG, pose['joints_deg'][LEG])})
    ids = {name.split(':', 1)[0]: occ for occ, name in kin.occ.items()}

    thigh_recipe = read(HARNESS / 'ReleaseFLKneeModule.json')['commands']
    motor_items = [item for item in thigh_recipe
                   if item['params'].get('name') == 'KneeMotor'
                   or item['params'].get('path', '').endswith('/knee_stator_ring.sc')]
    motor = assemble('a', HERE, 'knee_motor', motor_items)
    parts = []
    for item in baseline:
        p = item['params']
        name = p.get('name', '')
        if item['command'] == 'component.insert_design' and name in (
                f'{LEG}_rollfixed', f'{LEG}_carrier', f'{LEG}_thigh'):
            item = deepcopy(item)
            local_to_body = np.eye(4)
            local_to_body[:3, :] = np.array(p['matrix']).reshape(3, 4)
            transform = deltas[ids[name]] @ local_to_body
            item['params']['matrix'] = transform[:3, :].ravel().tolist()
            if name == f'{LEG}_thigh':
                item['params']['path'] = str(motor)
            parts.append(item)
    thigh = deltas[ids[f'{LEG}_thigh']][:3, :].ravel().tolist()
    parts.append(cmd('component.insert_design', name='FrontLeftKneeCable',
                     path=str(HARNESS / 'ReleaseRoutesFL11.sc'), matrix=thigh))
    parts.append(cmd('appearance.assign', bodies=['FLPitchMovingToKneeSideExit'], color='#258da0'))
    return parts, thigh


def plug_design(thigh):
    recipe = read(HARNESS / 'ReleasePlugs.json')['commands']
    i = next(i for i, c in enumerate(recipe) if c['params'].get('name') == 'FLKneePlug2Profile')
    assert recipe[i + 3]['params']['body_name'] == 'FLKneePlug2'
    plug = assemble('a', HERE, 'knee_plug', recipe[i:i+6])
    return cmd('component.insert_design', name='FrontLeftKneePlug', path=str(plug), matrix=thigh)


def render_close(option, parts):
    folder = HERE / f'asm_lite_D_fascia_{option}'
    commands = [cmd('component.insert_design', name='Body', path=str(folder / 'body_group.sc')),
                *deepcopy(parts)]
    close = assemble(option, folder, 'front_hip', commands)
    capture(option, 'hip', close, dict(target=[264, 88, -3], yaw=-2.92, pitch=-0.55,
                                         distance=440, fov=0.255))


if __name__ == '__main__':
    parts, thigh = witness()
    parts.append(plug_design(thigh))
    with ThreadPoolExecutor(3) as pool:
        for _ in pool.map(lambda option: render_close(option, parts), 'abc'):
            pass
