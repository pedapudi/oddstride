from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

from geometry import COLOR, FRONT, HERE

ROOT = HERE.parents[1]
REFERENCE = ROOT / 'scratch/fascia_high'
RENDERS = ROOT / 'renders'
OPTIONS = ('s1', 's2')
ref = importlib.util.spec_from_file_location('fascia_high_study', REFERENCE / 'study.py')
h2 = importlib.util.module_from_spec(ref)
ref.loader.exec_module(h2)
ENV = {**h2.ENV, 'XDG_CACHE_HOME': str(HERE), 'XDG_RUNTIME_DIR': str(HERE), 'TMPDIR': str(HERE),
       'XDG_CONFIG_HOME': str(HERE), 'XDG_DATA_HOME': str(HERE), 'XDG_STATE_HOME': str(HERE)}


def run(log, *args):
    result = subprocess.run([str(ROOT / 'bin/sc'), *map(str, args)], cwd=HERE,
                            env=ENV, capture_output=True, text=True, timeout=180)
    (HERE / f'{log}.log').write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(log + '\n' + result.stderr[-4000:] + result.stdout[-1000:])
    return result.stdout


def build(folder, name, commands):
    recipe, output = (folder / f'{name}.{ext}' for ext in ('json', 'sc'))
    recipe.write_text(json.dumps(dict(commands=commands), indent=2) + '\n')
    run(f'{folder.name}_{name}', 'run', recipe, '--quiet', '--save', output)
    return output


def read(path):
    return json.loads(path.read_text())['commands']


def build_variant(option):
    folder = HERE / option
    cmd = h2.cmd
    sensor = []
    for name, color in COLOR.items():
        sensor += [cmd('file.insert_step', path=str(folder / f'{name}.step'),
                       name=name, flatten=True, link=False),
                   cmd('appearance.assign', bodies=[name], color=color)]
    sensor += [cmd('appearance.assign', faces=[{'body':'Shell', 'point':[FRONT, 64, 97]}],
                   color='#e9e2d0')]
    sensor_path = build(folder, 'sensor_module', sensor)
    body = [c for c in read(REFERENCE / 'h2/body_group.json')
            if c['params'].get('name') not in ('BayLid','OpticsCarrier')
            and not c['params']['path'].endswith('/sensor_fascia.sc')]
    body.append(cmd('component.insert_design', path=str(sensor_path), name='SensorBay'))
    body_path = build(folder, 'body_group', body)
    assembly = read(REFERENCE / 'h2/tinfox.json')
    assembly[0]['params']['path'] = str(body_path)
    return build(folder, 'tinfox', assembly)


def capture(option, view, preview=False):
    target, distance, yaw, pitch, fov, width, height = h2.VIEWS[view]
    camera = dict(target=target, distance=distance, yaw=yaw, pitch=pitch, fov=fov)
    output = RENDERS / f'sensor_bay_{option}_{view}.png'
    if preview:
        output = HERE / f'{option}_{view}_preview.png'
        width, height = width//2, height//2
    run(f'{option}_{view}', 'snapshot', '--in', HERE / option / 'tinfox.sc', '--out', output,
        '--width', width, '--height', height, '--no-grid', '--no-axes',
        '--quality', 'normal', '--camera', json.dumps(camera))


def sheet():
    columns = [('H2 · Collar around the base', 'fascia_high_h2'),
               ('S1 · Flush front', 'sensor_bay_s1'), ('S2 · Tapered prow', 'sensor_bay_s2')]
    rows = [('studio', 'Three-quarter studio'), ('front', 'Straight front'), ('side', 'Side')]
    w, h = 760, 499
    margin, gutter, row_header, header = 28, 12, 38, 55
    canvas = Image.new('RGB', (2*margin+3*w+2*gutter,
                              2*margin+header+3*(h+row_header)+2*gutter), '#f3f6f7')
    draw = ImageDraw.Draw(canvas)
    bold = 'DejaVuSans-Bold.ttf'
    for col,(title, _) in enumerate(columns):
        draw.text((margin+col*(w+gutter),margin),title,font=ImageFont.truetype(bold,30),fill='#202d34')
    for row,(view,title) in enumerate(rows):
        y = margin+header+row*(h+row_header+gutter)
        draw.text((margin,y+3),title,font=ImageFont.truetype(bold,23),fill='#202d34')
        for col,(_,prefix) in enumerate(columns):
            with Image.open(RENDERS / f'{prefix}_{view}.png') as source:
                panel = ImageOps.contain(source.convert('RGB'),(w,h),Image.Resampling.LANCZOS)
                canvas.paste(panel, (margin+col*(w+gutter)+(w-panel.width)//2,
                                     y+row_header+(h-panel.height)//2))
    canvas.save(RENDERS / 'sensor_bay_compare.png')


def preview(option):
    build_variant(option)
    capture(option, 'studio', True)


if __name__ == '__main__':
    action = sys.argv[1]
    with ThreadPoolExecutor(3) as pool:
        if action == 'preview':
            list(pool.map(preview, OPTIONS))
        elif action == 'final':
            jobs = [(option,view) for option in OPTIONS for view in h2.VIEWS]
            list(pool.map(lambda pair: capture(*pair), jobs))
            sheet()
