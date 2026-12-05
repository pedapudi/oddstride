#!/usr/bin/env python3
"""Try the concurrently corrected board contracts without changing their source folders."""
import subprocess, time
from common import *


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--board',choices=['pdn','logic'],action='append')
    selected=parser.parse_args().board or ['pdn','logic']
    previous=ROOT/'out/trial-results.json'
    results=[r for r in json.loads(previous.read_text()) if r['board'] not in selected] if previous.exists() else []
    for name in selected:
        src=ROOT.parent/name;stages=[]
        missing=[f'{k}.csv' for k in HEADERS if not (src/f'{k}.csv').exists()]
        if not (src/'placement_notes.md').exists(): missing.append('placement_notes.md')
        result=dict(board=name,missing=missing,stages=stages)
        for script,options in [('gen.py',[]),('place.py',[]),('route.py',['--seconds','180','--attempts','2']),('check.py',[])]:
            began=time.monotonic()
            cmd=[str(sys.executable),str(ROOT/script),str(src)]+options
            proc=subprocess.run(cmd,capture_output=True,text=True)
            text=(proc.stdout+proc.stderr).replace(str(ROOT.parent)+'/', '../').replace(str(ROOT)+'/', '')
            output(ROOT/'out'/name/f'trial-{Path(script).stem}.log').write_text(text)
            stages.append(dict(stage=script,exit_code=proc.returncode,seconds=round(time.monotonic()-began,3)))
            if proc.returncode:
                print(f'{name}: {script} failed; see out/{name}/trial-{Path(script).stem}.log')
                break
        result['ok']=len(stages)==4 and all(s['exit_code']==0 for s in stages)
        results.append(result)
    dump(ROOT/'out/trial-results.json',results)
    return 0 if all(r['ok'] for r in results if r['board'] in selected) else 1

if __name__=='__main__':sys.exit(main())
