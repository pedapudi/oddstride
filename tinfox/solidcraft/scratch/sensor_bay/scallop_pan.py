"""Replay the pan and upper-route service cuts with the four old glands omitted."""
import json
from pathlib import Path

from studio import HERE, ROOT, h2, read, run


DEST = HERE / 'scallops'
UPPER = ROOT / 'build/chassis_d_upper_release'
PART = ROOT / 'parts/chassis_d_pan.json'


def keep_main(operations, prefix, result):
    script=DEST/f'pan_split_{prefix}.json'
    script.write_text(json.dumps(dict(commands=[*operations,h2.cmd('inspect.measure')])))
    run(f'pan_split_{prefix}','run',script,'--quiet','--results','--json-out',result)
    bodies=json.loads(result.read_text())[-1]['bodies']
    matching=sorted((b for b in bodies if b['name'].startswith(prefix)),
                    key=lambda b:-b['volume_mm3'])
    assert matching and matching[0]['volume_mm3']>1.e5,prefix
    if len(matching)>1:
        operations.append(h2.cmd('solid.remove',bodies=[b['name'] for b in matching[1:]]))
    return matching[0]['name']


def create():
    data = json.loads(PART.read_text())
    params = json.loads((ROOT / 'params.json').read_text())
    operations = [h2.cmd('parameters.add', name=k, expression=v)
                  for k, v in params.items() if not k.startswith('_')]
    operations.extend(read(ROOT / data['meta']['base_recipe']))
    parts = data['commands']
    for ix in range(0, 16, 4):
        assert parts[ix]['params']['name'].startswith('CombGlandOpening')
        assert parts[ix+3]['params']['name'].startswith('CombGlandOpening')
    renames={}
    for op in parts[16:]:
        if op['command']=='component.insert_design':
            op['params']['path'] = str(ROOT / op['params']['path'])
        if op['command']=='solid.remove':
            prefix=op['params']['bodies'][0].split(' (')[0]
            renames[prefix]=keep_main(operations,prefix,DEST/f'pan_split_{prefix}_result.json')
            continue
        if op['command']=='body.rename':
            prefix=op['params']['body'].split(' (')[0]
            op['params']['body']=renames[prefix]
        operations.append(op)
    tail = [op for op in read(UPPER / 'straight_service_pan.json')
            if op['command'] not in ('file.export','inspect.measure','selection.delete')]
    operations.extend(tail)
    final=keep_main(operations,'MotionMachinedPan',DEST/'pan_split_tools_result.json')
    operations.append(h2.cmd('file.export', path=str(DEST/'PanClosed.step'), bodies=[final]))
    recipe = DEST/'pan_closed.json'
    recipe.write_text(json.dumps(dict(commands=operations),indent=1)+'\n')
    run('scallop_pan_closed','run',recipe,'--quiet','--save',DEST/'pan_closed.sc')


if __name__ == '__main__':
    create()
