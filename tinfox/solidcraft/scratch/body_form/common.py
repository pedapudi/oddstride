"""Shared helpers for the body-form study: SolidCraft runner, leg meshes, poses."""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SB = ROOT / 'scratch/sensor_bay'
REF_ASM = SB / 'scallop_two/tinfox.sc'          # today's body (N2 nose + two scallops)
ENV = {**os.environ, 'SOLIDCRAFT_GPU': 'software', 'RAYON_NUM_THREADS': '4', 'LP_NUM_THREADS': '4',
       'MESA_SHADER_CACHE_DISABLE': 'true', 'XDG_CACHE_HOME': str(HERE), 'XDG_RUNTIME_DIR': str(HERE),
       'TMPDIR': str(HERE), 'XDG_CONFIG_HOME': str(HERE), 'XDG_DATA_HOME': str(HERE), 'XDG_STATE_HOME': str(HERE)}
sys.path[:0] = [str(ROOT / 'checks')]


def cmd(command, **params):
    return dict(command=command, params=params)


def sc(log, *args, timeout=600):
    r = subprocess.run([str(ROOT / 'bin/sc'), *map(str, args)], cwd=HERE, env=ENV,
                       capture_output=True, text=True, timeout=timeout)
    (HERE / 'logs').mkdir(exist_ok=True)
    (HERE / 'logs' / f'{log}.log').write_text(r.stdout + r.stderr)
    if r.returncode:
        raise RuntimeError(log + '\n' + r.stderr[-3000:] + r.stdout[-1500:])
    return r.stdout


def run_recipe(name, commands, *extra):
    p = HERE / f'{name}.json'
    p.write_text(json.dumps(dict(commands=commands), indent=1) + '\n')
    return sc(name, 'run', p, *extra)


def read_stl(path):
    import fastcheck
    return fastcheck.read_stl(path)


def kinematics():
    """Kin + leg meshes {body: (occ, V, F)} for all four legs, exported once from REF_ASM."""
    import fastcheck
    folder = HERE / 'limbs'
    tree = folder / 'tree.json'
    if not tree.exists():
        run_recipe('limbs/tree_recipe', [cmd('component.list', compact=True, bodies=True), cmd('joint.list')],
                   '--in', REF_ASM, '--quiet', '--results', '--json-out', tree)
    comps, joints = json.loads(tree.read_text())[-2:]
    occ, grounded, names = {}, [], {}
    for part in comps['components']:
        for o in part['occurrences']:
            if o['parent']:
                continue
            occ[o['id']] = o['name']
            if o.get('grounded'):
                grounded.append(o['id'])
            if o['name'][:3] in ('FL_', 'FR_', 'RL_', 'RR_') and 'rollfixed' not in o['name']:
                for n in part['bodies']:
                    names[n] = o['id']
    S = dict(occurrences=occ, grounded=grounded, joints=[
        dict(name=j['name'], type=j['type'], a=j['a'], b=j['b'], origin=j['frame_a']['origin'],
             z=j['frame_a']['z'], origin_b=j['frame_b']['origin'], suppressed=j.get('suppressed', False),
             values=[[v['value'], v.get('limits')] for v in j['values']]) for j in joints['joints']])
    files = {n: folder / f'{i}.stl' for i, n in enumerate(sorted(names))}
    todo = [cmd('file.export', path=str(files[n]), bodies=[n], chord=.045) for n in names if not files[n].exists()]
    if todo:
        run_recipe('limbs/export', todo, '--in', REF_ASM, '--quiet')
    kin = fastcheck.Kin(S)
    meshes = {n: (o, *fastcheck.read_stl(files[n])) for n, o in names.items()}
    return kin, meshes


def poses(kin):
    """standing, both full-roll tucks, then the 698-pose sweep (SolidCraft joint values)."""
    import ast, math
    src = ROOT / 'scratch/massing/massing.py'
    tree = ast.parse(src.read_text()); tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'poses']
    ns = dict(ROOT=ROOT, LEGS=('FL', 'FR', 'RL', 'RR'), json=json); exec(compile(tree, str(src), 'exec'), ns)
    # same references as scratch/sensor_bay/map_e.states()
    rows = json.loads((ROOT / 'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']
    stand = rows[0]['joints_deg']; tuck = dict.fromkeys(kin.legs, (0, 80, -150))
    yield 'standing', {l: kin.sc_values(l, (0, stand[l][1], stand[l][2])) for l in kin.legs}
    for a in (-62, 62):
        yield f'tuck {a:+}', {l: kin.sc_values(l, (a, tuck[l][1], tuck[l][2])) for l in kin.legs}
    for i, row in enumerate(json.loads((ROOT / 'scratch/sweepD/joint_range.json').read_text())['poses']):
        yield i, {l: kin.clamp(l, kin.sc_values(l, row['joints_deg'][l]))[0] for l in kin.legs}
