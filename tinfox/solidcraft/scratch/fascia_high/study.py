from concurrent.futures import ThreadPoolExecutor
import json
from math import cos, pi, sin, sqrt
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REFERENCE = ROOT / 'scratch/fascia_alts/asm_lite_D_fascia_a'
RENDERS = ROOT / 'renders'
VIEWS = {
    'studio': ([-7, 0, -89], 1910, -0.57, 0.53, 0.36, 1600, 1050),
    'front': ([165, 0, 18], 12000, -pi / 2, 0, 0.026, 1260, 820),
    'side': ([0, 0, -66], 12000, 0, 0, 0.042, 1260, 820),
}
LIDAR_X, SEAT_Z = 165, 121.29
LAND_X, FASCIA_HH, FASCIA_HW = 205, 35, 61
CENTER_Z = {'h1': round(SEAT_Z - FASCIA_HH, 2), 'h2': round(SEAT_Z - FASCIA_HH + 6, 2)}
ENV = {
    **os.environ,
    'SOLIDCRAFT_GPU': 'software',
    'RAYON_NUM_THREADS': '2',
    'LP_NUM_THREADS': '2',
    'MESA_SHADER_CACHE_DISABLE': 'true',
    'XDG_CACHE_HOME': str(HERE),
    'XDG_RUNTIME_DIR': str(HERE),
    'TMPDIR': str(HERE),
    'PYTHONDONTWRITEBYTECODE': '1',
}


def cmd(command, **params):
    return dict(command=command, params=params)


def read(path):
    return json.loads(path.read_text())


def run(label, *args):
    with (HERE / f'{label}.log').open('w') as output:
        proc = subprocess.run([str(ROOT / 'bin/sc'), *map(str, args)], cwd=HERE, env=ENV,
                              stdout=output, stderr=output, timeout=210)
    if proc.returncode:
        raise RuntimeError((HERE / f'{label}.log').read_text()[-5000:])


def build(path, commands):
    recipe = path.with_suffix('.json')
    recipe.write_text(json.dumps(dict(commands=commands), indent=2) + '\n')
    run(path.parent.name + '_' + path.stem, 'run', recipe, '--quiet', '--save', path)
    return path


def shared_parameters():
    return [cmd('parameters.add', name=name, expression=expression)
            for name, expression in read(ROOT / 'params.json').items()
            if not name.startswith('_')]


def collar_commands():
    # The two arcs share the puck centre. Semicircular ends are tangent to
    # both arcs and keep the return ends rounded in plan.
    inner, outer = 47, 52.5
    angle = 55 * pi / 180

    def point(radius, theta):
        return [LIDAR_X + radius * cos(theta), radius * sin(theta)]

    middle = (inner + outer) / 2
    end_radius = (outer - inner) / 2
    z0 = 26
    return [
        cmd('sketch.create', plane='XY', offset=z0, name='CollarProfile'),
        cmd('sketch.arc.three_point', start=point(outer, -angle),
            through=point(outer, 0), end=point(outer, angle)),
        cmd('sketch.arc.three_point', start='a1.end',
            through=[point(middle, angle)[0] - end_radius * sin(angle),
                 point(middle, angle)[1] + end_radius * cos(angle)],
            end=point(inner, angle)),
        cmd('sketch.arc.three_point', start='a2.end',
            through=point(inner, 0), end=point(inner, -angle)),
        cmd('sketch.arc.three_point', start='a3.end',
            through=[point(middle, -angle)[0] - end_radius * sin(angle),
                 point(middle, -angle)[1] - end_radius * cos(angle)], end='a1.start'),
        cmd('sketch.finish'),
        cmd('solid.extrude', distance=FASCIA_HH - z0, operation='new',
            body_name='CollarReturn', name='CollarReturn'),
        cmd('solid.fillet', body='CollarReturn', radius=0.8,
            edges=[[LIDAR_X + outer, 0, FASCIA_HH], [LIDAR_X + outer, 0, z0]],
            name='CollarEdgeBreak'),
        cmd('solid.combine', target='SensorFascia', tools=['CollarReturn'],
            operation='join', name='JoinCollarReturn'),
        cmd('solid.cylinder', radius=inner, height=8,
            base=[LIDAR_X, 0, FASCIA_HH - 6], axis='Z', operation='cut',
            targets=['SensorFascia'], name='OpenLidarRelief'),
        cmd('browser.visibility', items=['CollarProfile'], visible=False),
    ]


def fascia(option):
    commands = read(ROOT / 'parts/sensor_fascia.json')['commands']
    replacements = {
        'hd_fx': f'{LAND_X} mm',
        'hd_sz': '28 mm' if option == 'h1' else '25 mm',
        'fs_hw': f'{FASCIA_HW} mm',
        'fs_rh': '629 mm',
        'bz_hw': '54 mm',
        'wn_hw': '48 mm',
        'cam_y': '32 mm',
    }
    for item in commands:
        params = item['params']
        name = params.get('name')
        if item['command'] == 'parameters.add' and name in replacements:
            params['expression'] = replacements[name]
        if name in ('FsPerimeterRound', 'CvRound'):
            x = LAND_X + 10
            z = FASCIA_HH
            if name == 'CvRound':
                x = LAND_X + 20 - 66.25 + sqrt((66.25 - 3)**2 - 32**2)
                z -= 3
            params['edges'] = [[x, 0, z]]
    commands = [c for c in commands if c['params'].get('name') not in ('KeyPort', 'KeyPorts')]
    if option == 'h2':
        at = next(i for i, c in enumerate(commands) if c['params'].get('name') == 'BezelSketch')
        commands[at:at] = collar_commands()
    return shared_parameters() + commands


def carrier(option):
    commands = read(ROOT / 'parts/chassis_d_optics_carrier.json')['commands']
    # Retain the pedestal and original mounting patterns. Its front face is
    # the new fascia land, with a short integral pad at the lower attachment.
    drop = {'ArmBlend', 'LegEndRound', 'FasciaLand',
            'FasciaHoleT', 'FasciaCboreT', 'FasciaHoleB', 'FasciaCboreB'}
    commands = [c for i, c in enumerate(commands)
                if not 57 <= i <= 74 and c['params'].get('name') not in drop]
    for c in commands:
        if c['command'] == 'browser.visibility':
            c['params']['items'] = ['PedestalProfile', 'MountPadProfile']
    at = next(i for i, c in enumerate(commands) if c['params'].get('name') == 'SeatBore')
    commands[at:at] = [
        cmd('sketch.create', plane='YZ', offset=197, name='MountPadProfile'),
        cmd('sketch.rectangle.rounded', p0=[-11, 49], p1=[11, 79], radius=5),
        cmd('sketch.finish'),
        cmd('solid.extrude', distance=LAND_X - 197 + 1, operation='join',
            targets=['HeadCradle'], name='LowerMountPad'),
    ]
    commands += [
        cmd('solid.box', corner=[LAND_X, -65, 40], length=30, width=130,
            height=SEAT_Z - 39, operation='cut', targets=['HeadCradle'], name='RaisedFasciaLand')
    ]
    offset = 28 if option == 'h1' else 25
    for z in (CENTER_Z[option] - offset, CENTER_Z[option] + offset):
        commands.append(cmd('solid.cylinder', diameter='m4_clear', height=15,
                            base=[193, 0, round(z, 2)], axis='X', operation='cut',
                            targets=['HeadCradle'], name='RaisedFasciaMount'))
    return shared_parameters() + commands


def capture(option, view, assembly, preview=False):
    target, distance, yaw, pitch, fov, width, height = VIEWS[view]
    camera = dict(target=target, distance=distance, yaw=yaw, pitch=pitch, fov=fov)
    output = RENDERS / f'fascia_high_{option}_{view}.png'
    if preview:
        output = HERE / f'{option}_{view}_preview.png'
        width, height = width // 2, height // 2
    run(f'{option}_{view}' + ('_preview' if preview else ''),
        'snapshot', '--in', assembly, '--out', output, '--width', width,
        '--height', height, '--no-grid', '--no-axes',
        '--quality', 'normal', '--camera', json.dumps(camera))


def build_variant(option):
    folder = HERE / option
    folder.mkdir(exist_ok=True)
    fascia_path = build(folder / 'sensor_fascia.sc', fascia(option))
    carrier_path = build(folder / 'optics_carrier.sc', carrier(option))
    body = read(REFERENCE / 'body_group.json')['commands']
    for c in body:
        p = c['params']
        if p['path'].endswith('/sensor_fascia.sc'):
            p['path'] = str(fascia_path)
            p['matrix'] = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, CENTER_Z[option]]
        elif p.get('name') == 'OpticsCarrier':
            p['path'] = str(carrier_path)
    body_path = build(folder / 'body_group.sc', body)
    assembly = read(REFERENCE / 'tinfox.json')['commands']
    assembly[0]['params']['path'] = str(body_path)
    return build(folder / 'tinfox.sc', assembly)


def process(option, stage):
    if option == 'a':
        capture(option, 'side', REFERENCE / 'tinfox.sc')
        return
    assembly = HERE / option / 'tinfox.sc'
    if stage == 'preview':
        assembly = build_variant(option)
        capture(option, 'studio', assembly, preview=True)
    else:
        for view in VIEWS:
            capture(option, view, assembly)


if __name__ == '__main__':
    stage, *options = sys.argv[1:]
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {option: pool.submit(process, option, stage) for option in options}
        failures = []
        for option, future in futures.items():
            try:
                future.result()
                print(f'{option} {stage} ready', flush=True)
            except Exception as error:
                failures.append(option)
                print(f'{option} {stage} failed\n{error}', file=sys.stderr, flush=True)
        sys.exit(bool(failures))
