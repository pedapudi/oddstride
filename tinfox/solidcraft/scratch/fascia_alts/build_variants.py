from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SC = ROOT / 'bin/sc'


def read(path):
    return json.loads(path.read_text())


def cmd(command, **params):
    return dict(command=command, params=params)


def write(path, doc):
    path.write_text(json.dumps(doc, indent=2) + '\n')


def run(option, log, *args):
    env = {**os.environ, 'TINFOX_ASM_TAG': f'fascia_{option}',
           'SOLIDCRAFT_GPU': 'software', 'RAYON_NUM_THREADS': '2',
           'MESA_SHADER_CACHE_DISABLE': 'true', 'PYTHONDONTWRITEBYTECODE': '1',
           'XDG_CACHE_HOME': str(HERE), 'TMPDIR': str(HERE)}
    with (HERE / f'{log}.log').open('w') as output:
        proc = subprocess.run([str(SC), *map(str, args)], cwd=HERE, env=env,
                              stdout=output, stderr=output, timeout=210)
    if proc.returncode:
        raise RuntimeError((HERE / f'{log}.log').read_text()[-4000:])


def part(option):
    src = read(ROOT / 'parts/sensor_fascia.json')
    if option == 'b':
        changes = {'fs_hw': '83 mm', 'fs_rh': '629 mm',
                   'bz_hw': '79 mm', 'wn_hw': '74 mm'}
        for item in src['commands']:
            p = item['params']
            if item['command'] == 'parameters.add' and p['name'] in changes:
                p['expression'] = changes[p['name']]
    if option == 'c':
        from relief import relief_commands
        commands = src['commands']
        commands[52:52] = relief_commands()
    return src


def build_part(option):
    folder = HERE / f'asm_lite_D_fascia_{option}'
    folder.mkdir(exist_ok=True)
    src = part(option)
    write(folder / 'sensor_fascia.json', src)
    shared = [cmd('parameters.add', name=key, expression=value)
              for key, value in read(ROOT / 'params.json').items()
              if not key.startswith('_')]
    script = folder / 'part_build.json'
    write(script, dict(commands=shared + src['commands']))
    path = folder / 'sensor_fascia.sc'
    run(option, f'part_{option}', 'run', script, '--quiet', '--save', path)
    return path


if __name__ == '__main__':
    with ThreadPoolExecutor(3) as pool:
        for out in pool.map(build_part, sys.argv[1:]):
            print(out, flush=True)
