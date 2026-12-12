"""Render variants from the saved designs: cooling cutaway (hood removed + flow arrows) and exploded assembly order."""
import json
B = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/'
def cmd(c, **p): return dict(command=c, params=p)
def save(name, cmds): json.dump(dict(commands=cmds), open(B + name + '.json', 'w'), indent=1)
# flow arrows: intake at +Y grille -> fan -> across pdn2 plate / logic -> exhaust at -Y grille (X = fan centre)
arrows = []
for i, (x, z) in enumerate(((6, 61), (6, 45), (6, 77), (-14, 61), (26, 61))):
    arrows += [cmd('solid.cylinder', radius=2.2, height=190, base=[x, 125, z], axis=[0, -1, 0]),
               cmd('body.rename', body='Body', name=f'Flow{i}') if False else None]
arrows = [a for a in arrows if a]
cones = [cmd('solid.cone', radius=6, height=14, base=[x, -65, z], axis=[0, -1, 0]) for x, z in ((6, 61), (6, 45), (6, 77), (-14, 61), (26, 61))]
save('flow', arrows + cones + [cmd('appearance.assign', bodies=[f'Body{i}' for i in range(1, 11)], color='#1f7fd1')])
save('body_cut', [cmd('solid.remove', bodies=['Hood'])])
save('body_exploded', [cmd('solid.move', bodies=['Hood'], translate=[0, 0, 170]),
                       cmd('solid.move', bodies=['Nose', 'CameraReserve'], translate=[90, 0, 230]),
                       cmd('solid.move', bodies=['Pan'], translate=[0, 0, -150]),
                       cmd('solid.move', bodies=['FanReserve'], translate=[0, 90, 120])])
g = json.load(open(B + 'body_group_bf.json'))['commands']
def group(name, form, extra=(), lidar_dz=0, drop=()):
    c = []
    for x in g:
        p = dict(x['params'])
        if p.get('name') in drop: continue
        if p.get('name') == 'BodyForm': p['path'] = B + form
        if p.get('name') == 'Lidar': p['matrix'] = [1, 0, 0, -5.0 + (90 if lidar_dz else 0), 0, 1, 0, 0, 0, 0, 1, 21.29 + lidar_dz]
        c.append(dict(command=x['command'], params=p))
    save(name, c + list(extra))
group('group_cool', 'body_cool.sc', [cmd('component.insert_design', path=B + 'flow.sc', name='Flow')])
group('group_exploded', 'body_exploded_form.sc', lidar_dz=330)
